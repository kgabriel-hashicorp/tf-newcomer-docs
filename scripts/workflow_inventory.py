#!/usr/bin/env python3
"""Inventory a workflow spread across Terraform roots and repos, for tf-newcomer-docs (SKILL.md step 2).

Usage:
  workflow_inventory.py <path> [<path> ...] [--include-examples]

Each path is a repo or a folder in one. The script finds every Terraform root under each path
(a folder with a `cloud`/`backend` block or a `provider` block), and prints:
  - per root: its git remote and path in the repo (and a browse URL for GitHub/GitLab remotes),
    its HCP Terraform workspace (`cloud { workspaces }`), its Vault provider namespaces,
    its module calls, and the Vault, HCP Terraform and AWS IAM objects it defines, by file:line
  - DUPLICATE: the same object (mount, role, policy, namespace, IAM role/user, variable set)
    defined in more than one place. Each apply would overwrite the other's settings
  - NO DEFINITION: a role whose mount isn't defined in any of the paths given. It's either in
    a repo you didn't pass, or missing. Mounts that modules use aren't checked
  - ROOT CREDENTIALS set by Terraform: a mount whose resource or module call passes a static credential
    (access_key, secret_key, password, ...). If anyone also rotates it (`rotate-root`), the next apply
    writes the old value back. Input names only, never values
  - unresolved values (locals, expressions) to check by hand
  - exposed-secret candidates and state/tfvars files, by file and line, never the value

Folders that are only modules (no provider, cloud or backend block) are listed but not inventoried,
because their names come from variables. Folders named examples, _examples, test, tests or
fixtures are skipped unless --include-examples is set.

Values: a quoted literal is used as is. `var.x` resolves to the variable's literal default in the
same root, shown as `value (default)`. Anything else prints as `?<expression>`. A Vault namespace is
the provider's namespace joined with the resource's own `namespace`. `<unset>` means neither is set,
so the namespace comes from VAULT_NAMESPACE or the login token at run time.
"""
import argparse
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from module_inventory import CRED_NAME, HEREDOC, HIDDEN, MAX_FILE_BYTES, SECRET_PATTERNS, Redactor, block_end, redact  # noqa: E402

SKIP_DIRS = {".terraform", ".git", "node_modules"}
EXAMPLE_DIRS = {"examples", "_examples", "test", "tests", "fixtures"}
TOP = re.compile(r'^(resource|data|module|provider|variable|locals|terraform|output|check|removed|import|moved)\b([^{\n]*)\{', re.M)
BROWSE_HOSTS = ("github", "gitlab")
UNSET = "<unset>"
MAX_LINE = 4000  # longer lines are generated data, not attributes; skipping them keeps parsing linear
CRED_INPUTS = ("access_key", "secret_key", "password", "bindpass", "credentials", "client_secret",
               "private_key", "secret_id", "token")


def git(top, *args):
    try:
        # The repo is someone else's: don't let its config start programs (fsmonitor), prompt, or take locks.
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0", "GIT_PAGER": "cat"}
        return subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(top), *args],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10, env=env).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def browse_url(remote, branch, path):
    """https://host/org/repo/tree/<branch>/<path> for an ssh or https remote, or '' when it can't tell."""
    m = re.match(r"^(?:git@|ssh://git@)([^:/]+)[:/](.+?)(?:\.git)?/?$", remote) or \
        re.match(r"^https?://(?:[^@/]+@)?([^/]+)/(.+?)(?:\.git)?/?$", remote)
    if not m or not branch or not any(h in m.group(1).lower() for h in BROWSE_HOSTS):
        return ""
    return f"https://{m.group(1)}/{m.group(2)}/tree/{branch}" + (f"/{path}" if path and path != "." else "")


def repo_info(d):
    """(remote, branch, path in repo, browse url) for folder d, or None when it's not in a git repo."""
    top = git(d, "rev-parse", "--show-toplevel")
    if not top:
        return None
    remote = git(top, "remote", "get-url", "origin")
    head = git(top, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    branch = head.split("/", 1)[1] if "/" in head else git(top, "branch", "--show-current")
    path = Path(d).resolve().relative_to(Path(top).resolve()).as_posix()
    # Never print credentials embedded in a remote (https://user:token@host/...).
    return re.sub(r"://[^@/\s]+@", "://", remote), branch, path, browse_url(remote, branch, path)


def read(p):
    """A file's text, or "" when it can't be read, isn't UTF-8, or is too large to be hand-written code."""
    try:
        if p.stat().st_size > MAX_FILE_BYTES:
            return ""
        return p.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return ""


def blocks(text):
    """Yield (kind, labels, body, line) for each top-level block, one-line blocks included.

    A block ends at the first line that is exactly '}', ignoring heredocs (see block_end).
    """
    pos = 0
    while True:
        m = TOP.search(text, pos)
        if not m:
            return
        end = block_end(text, m.end())
        body = text[m.end():end].rstrip()
        body = body[:-1] if body.endswith("}") else body
        yield m.group(1), re.findall(r'"([^"]+)"', m.group(2)), body, text.count("\n", 0, m.start()) + 1
        pos = max(end, m.end())


def strip_comment(value):
    """Drop a trailing # or // comment that is outside any quoted string."""
    in_str, i = False, 0
    while i < len(value):
        c = value[i]
        if in_str:
            if c == "\\":
                i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "#" or value.startswith("//", i):
            return value[:i].rstrip()
        i += 1
    return value.rstrip()


def attrs(body):
    """Attributes at the block's own level (depth 1), whatever their indentation. Skips heredocs and nested blocks."""
    out, depth, heredoc = {}, 0, None
    for line in body.splitlines():
        if heredoc:
            if line.strip() == heredoc:
                heredoc = None
            continue
        if depth == 0 and len(line) <= MAX_LINE:
            m = re.match(r"\s*([A-Za-z_][\w-]*)\s*=(?!=)(.*)", line)
            if m and m.group(2).strip() and m.group(1) not in out:
                out[m.group(1)] = strip_comment(m.group(2).strip())
        h = HEREDOC.search(line)
        if h:
            heredoc = h.group(1)
            continue
        depth += line.count("{") - line.count("}")
        depth = max(depth, 0)
    return out


def nested(body, name):
    """Body of the first nested block called name, matched by braces."""
    m = re.search(r"^\s*%s\s*\{" % name, body, re.M)
    if not m:
        return ""
    depth, i = 1, m.end()
    while i < len(body) and depth:
        depth += {"{": 1, "}": -1}.get(body[i], 0)
        i += 1
    return body[m.end(): i - 1]


class Root:
    def __init__(self, path, label, files):
        self.path, self.label = path, label
        self.blocks = []  # (kind, labels, body, file, line)
        for f in files:
            for kind, labels, body, line in blocks(read(f)):
                self.blocks.append((kind, labels, body, f, line))
        self.defaults = {}  # variable -> its default expression; variables with no default are left out
        self.resources = {}  # (type, name) -> attributes, for references to a resource in this root
        for kind, labels, body, _, _ in self.blocks:
            if kind == "variable" and labels and "default" in attrs(body):
                self.defaults[labels[0]] = attrs(body)["default"]
            elif kind == "resource" and len(labels) == 2:
                self.resources[tuple(labels)] = attrs(body)

    def is_root(self):
        if any(k == "provider" for k, *_ in self.blocks):
            return True
        return any(k == "terraform" and re.search(r"^\s*(cloud|backend)\b", b, re.M) for k, _, b, _, _ in self.blocks)

    def value(self, expr, depth=0):
        """(value, note). value is a string, None for null/unset, or '?<expr>' when unresolved."""
        if expr is None:
            return None, ""
        e = expr.strip().rstrip(",")
        m = re.fullmatch(r'"([^"$]*)"', e)
        if m:
            return m.group(1), ""
        if e == "null":
            return None, ""
        m = re.fullmatch(r"var\.(\w+)", e)
        if m and m.group(1) in self.defaults:
            v, _ = self.value(self.defaults[m.group(1)])
            if v is None or not v.startswith("?"):
                return v, " (default)"
        # A reference to a name-like attribute of a resource in this root: vault_mount.kv.path.
        m = re.fullmatch(r"(\w+)\.(\w+)\.(path|name|backend|role_name)", e)
        if m and (m.group(1), m.group(2)) in self.resources and depth < 5:
            rtype, a = m.group(1), self.resources[(m.group(1), m.group(2))]
            key = m.group(3) if m.group(3) in a else "backend" if m.group(3) == "path" and "backend" in a else None
            if key:
                v, _ = self.value(a[key], depth + 1)
            elif m.group(3) == "path" and re.fullmatch(r"vault_\w+_(auth|secret)_backend", rtype):
                v = re.sub(r"^vault_|_(auth|secret)_backend$", "", rtype)  # unset: the provider's default mount
            else:
                v = "?"
            if v is None or not v.startswith("?"):
                return v, f" (from {m.group(1)}.{m.group(2)})"
        lits = set(re.findall(r'"([^"$]*)"', e))
        short = e if len(e) <= 40 else e[:37] + "..."
        if len(lits) == 1:
            return "~" + lits.pop(), f" (guessed from {short})"
        return "?" + short, ""


def likely(v):
    """A guessed value (~x) counts as x when comparing."""
    return v[1:] if isinstance(v, str) and v.startswith("~") else v


def join_ns(*parts):
    vals = [p for p in parts if p is not None]
    if any(p.startswith("?") for p in vals):
        return "?" + "/".join(p.lstrip("?") for p in vals)
    guess = any(p.startswith("~") for p in vals)
    vals = [likely(p).strip("/") for p in vals if likely(p).strip("/")]
    return ("~" if guess else "") + "/".join(vals) if vals else UNSET


def find_roots(base, include_examples):
    dirs = defaultdict(list)
    for f in sorted(base.rglob("*.tf")):
        rel = f.relative_to(base).parts[:-1]
        if any(p in SKIP_DIRS for p in rel):
            continue
        if not include_examples and any(p in EXAMPLE_DIRS for p in rel):
            continue
        dirs[f.parent].append(f)
    return dirs


def inventory(root):
    """Return (workspace, provider_ns, modules, objects, refs, unresolved, creds). Objects: (kind, key, ns, detail, file, line)."""
    provider_ns, ws = {}, None
    for kind, labels, body, f, line in root.blocks:
        if kind == "provider" and labels and labels[0] == "vault":
            a = attrs(body)
            alias = root.value(a.get("alias"))[0] or ""
            provider_ns[alias] = root.value(a.get("namespace"))[0]
        if kind == "terraform":
            cloud = nested(body, "cloud")
            if cloud:
                a, w = attrs(cloud), attrs(nested(cloud, "workspaces"))
                ws = " / ".join(x for x in (root.value(a.get("organization"))[0], root.value(w.get("project"))[0],
                                            root.value(w.get("name"))[0] or root.value(w.get("tags"))[0]) if x)
            remote = re.search(r'^\s*backend\s+"remote"\s*\{', body, re.M)
            if remote and not ws:
                rb = nested(body[remote.start():], r'backend\s+"remote"')
                a, w = attrs(rb), attrs(nested(rb, "workspaces"))
                ws = " / ".join(x for x in (root.value(a.get("organization"))[0],
                                            root.value(w.get("name"))[0] or root.value(w.get("prefix"))[0]) if x)
                ws = ws and ws + " (remote backend)"

    objects, refs, modules, unresolved, creds = [], [], [], [], []

    def ns_of(a, body):
        alias = ""
        m = re.search(r"\bvault\.(\w+)", a.get("provider", "")) or re.search(r"\bvault\s*=\s*vault\.(\w+)", body)
        if m:
            alias = m.group(1)
        pns = provider_ns.get(alias)
        return join_ns(pns, root.value(a.get("namespace"))[0])

    def val(a, key, default=None):
        v, note = root.value(a.get(key)) if key in a else (default, " (provider default)" if default else "")
        return v, note

    for kind, labels, body, f, line in root.blocks:
        a = attrs(body)
        where = (f, line)
        if kind == "module" and labels:
            src, _ = root.value(a.get("source"))
            ver, _ = root.value(a.get("version"))
            ids = {k: root.value(a[k])[0] for k in ("namespace", "path", "jwt_auth_path", "backend", "role_name",
                                                     "tfc_project_name", "tfc_variable_set_name", "tfc_variable_set_label") if k in a}
            ns = ns_of(a, body)
            modules.append((labels[0], src, ver, ns, ids, where))
            mount = ids.get("jwt_auth_path") or ids.get("path")
            if mount:
                objects.append(("mount", mount, ns, f"via module {labels[0]}", *where))
            set_creds = [k for k in CRED_INPUTS if k in a]
            if set_creds:
                creds.append((mount or "?", ns, f"module {labels[0]}", set_creds, *where))
            if ids.get("role_name"):
                objects.append(("role", f"{mount or '?'}/{ids['role_name']}", ns, f"via module {labels[0]}", *where))
            continue
        if kind != "resource" or len(labels) < 2:
            continue
        rtype, rname = labels
        if rtype.startswith("vault_"):
            ns = ns_of(a, body)
            if rtype == "vault_mount" or rtype.endswith("_secret_backend") or rtype.endswith("_auth_backend"):
                # The mount path is `path`, or `backend` on the secret backends that name it so.
                # Unset, the provider uses the mount type: jwt, github, aws, nomad, terraform, ...
                default = (root.value(a.get("type"))[0] or "jwt") if rtype == "vault_jwt_auth_backend" else \
                    root.value(a.get("type"))[0] if rtype in ("vault_auth_backend", "vault_mount") else \
                    "terraform" if rtype == "vault_terraform_cloud_secret_backend" else \
                    re.sub(r"^vault_|_(auth|secret)_backend$", "", rtype)
                path, note = val(a, "path" if "path" in a or "backend" not in a else "backend", default)
                objects.append(("mount", path, ns, f"{rtype}.{rname}{note}", *where))
                set_creds = [k for k in CRED_INPUTS if k in a]
                if set_creds:
                    creds.append((path, ns, f"{rtype}.{rname}", set_creds, *where))
            elif rtype.endswith("_role") and ("backend" in a or re.fullmatch(r"vault_\w+_(auth|secret)_backend_role", rtype)):
                implied = re.sub(r"^vault_|_(auth|secret)_backend_role$", "", rtype)
                backend, n1 = root.value(a["backend"]) if "backend" in a else (implied, " (provider default mount)")
                name, n2 = root.value(a.get("name") or a.get("role_name"))
                extra = ""
                if "credential_type" in a:
                    extra = f", {root.value(a['credential_type'])[0]}"
                for ttl in ("default_sts_ttl", "token_ttl"):
                    if ttl in a:
                        extra += f", {ttl} {a[ttl]}"
                objects.append(("role", f"{backend}/{name}", ns, f"{rtype}.{rname}{n1 or n2}{extra}", *where))
                refs.append(("mount", backend, ns, f"{rtype}.{rname}", *where))
            elif rtype == "vault_policy":
                objects.append(("policy", root.value(a.get("name"))[0], ns, f"{rtype}.{rname}", *where))
            elif rtype == "vault_namespace":
                objects.append(("namespace", join_ns(ns if ns != UNSET else None, root.value(a.get("path"))[0]), ns, f"{rtype}.{rname}", *where))
        elif rtype in ("aws_iam_role", "aws_iam_user"):
            name = root.value(a.get("name"))[0]
            if name is None and "name_prefix" in a:  # AWS adds a random suffix, so the name isn't known
                name = "?name_prefix " + str(root.value(a["name_prefix"])[0]).lstrip("?")
            objects.append((rtype[4:], name, "", f"{rtype}.{rname}", *where))
        elif rtype == "tfe_variable_set":
            objects.append(("variable set", root.value(a.get("name"))[0], "", f"{rtype}.{rname}", *where))
        elif rtype == "tfe_variable":
            key, _ = root.value(a.get("key"))
            if key and key.startswith("TFC_"):
                v, _ = root.value(a.get("value"))
                # Never show a value marked sensitive, or one whose key says it is a credential.
                secret = root.value(a.get("sensitive"))[0] == "true" or a.get("sensitive", "").strip() == "true" \
                    or re.search(r"TOKEN|SECRET|PASSWORD|PRIVATE_KEY|ACCESS_KEY", key)
                objects.append(("env var", key, "", f"= {HIDDEN if secret else v}", *where))
    for o in objects:
        for part in (o[1], o[2]):
            if isinstance(part, str) and "?" in part:
                unresolved.append(o)
                break
    return ws, provider_ns, modules, objects, refs, unresolved, creds


def same_ns(a, b):
    a, b = likely(a), likely(b)
    return a == b or UNSET in (a, b) or a.startswith("?") or b.startswith("?")


def utf8_output():
    """Windows pipes default to the ANSI code page, which can't print every character a repo
    holds. Write UTF-8 and replace what still can't be encoded, rather than crash."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--include-examples", action="store_true")
    a = ap.parse_args()
    utf8_output()

    roots, modules_only, secrets, seen_dirs, seen_files = [], [], [], set(), set()
    for p in map(Path, a.paths):
        base = p.resolve()
        if not base.is_dir():
            sys.exit(f"not a folder: {p}")
        for d, files in find_roots(base, a.include_examples).items():
            if d in seen_dirs:  # paths given overlap: read each folder once
                continue
            seen_dirs.add(d)
            top = next((q for q in [d, *d.parents] if (q / ".git").exists()), base.parent)
            label = d.relative_to(top.parent).as_posix()
            r = Root(d, label, files)
            (roots if r.is_root() else modules_only).append(r)
        for f in sorted(base.rglob("*")):
            rel = f.relative_to(base).parts
            if any(x in SKIP_DIRS for x in rel) or not f.is_file() or f in seen_files:
                continue
            seen_files.add(f)
            if f.suffix in (".tfstate", ".tfvars") or f.name.endswith((".tfstate.backup", ".tfvars.json")):
                secrets.append((f, 0, f"{'.tfvars.json' if f.name.endswith('.tfvars.json') else f.suffix} file (may hold secrets; shouldn't be committed)"))
            elif f.suffix == ".tf":
                text = read(f)
                for rx, kind in SECRET_PATTERNS:
                    for m in rx.finditer(text):
                        secrets.append((f, text.count("\n", 0, m.start()) + 1, kind))

    if not roots:
        print("No Terraform roots found: a root is a folder with a provider, cloud or backend block."
              + (f" Module folders seen: {', '.join(m.label for m in modules_only)}" if modules_only else ""), file=sys.stderr)
        return 1
    all_objects, all_refs, all_unresolved, all_creds = [], [], [], []
    print(f"== Roots ({len(roots)})")
    for r in roots:
        ws, pns, mods, objs, refs, unres, creds = inventory(r)
        print(f"\n-- {r.label}")
        info = repo_info(r.path)
        if info:
            remote, branch, path, url = info
            print(f"   repo: {remote or 'no origin remote'}  branch: {branch or '?'}  path: {path}")
            if url:
                print(f"   url: {url}")
        else:
            print("   repo: not in a git repo")
        print(f"   workspace: {ws or 'none (no cloud block)'}")
        if pns:
            print("   vault provider namespace: " + ", ".join(f"{k or 'default'}={v if v is not None else UNSET}" for k, v in pns.items()))
        for name, src, ver, ns, ids, (f, line) in mods:
            print(f"   module {name}: {src}{' ' + ver if ver else ''}  ns={ns}  " + " ".join(f"{k}={v}" for k, v in ids.items()) + f"  [{f.name}:{line}]")
        for kind, key, ns, detail, f, line in objs:
            print(f"   {kind:12} {key}{'  ns=' + ns if ns else ''}  {detail}  [{f.name}:{line}]")
        all_objects += [(r, o) for o in objs]
        all_refs += [(r, x) for x in refs]
        all_unresolved += [(r, u) for u in unres]
        all_creds += [(r, c) for c in creds]

    if modules_only:
        print(f"\n== Module folders, not inventoried ({len(modules_only)}): " + ", ".join(m.label for m in modules_only))

    print("\n== DUPLICATE (defined in more than one place)")
    groups = defaultdict(list)
    for r, o in all_objects:
        # A name that isn't a literal (None, or ?expression) can't be compared, so it's never a duplicate.
        if o[0] != "env var" and isinstance(o[1], str) and "?" not in o[1]:
            groups[(o[0], likely(o[1]))].append((r, o))
    dupes = 0
    for (kind, key), items in sorted(groups.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        clash = [(r, o) for i, (r, o) in enumerate(items) for r2, o2 in items[:i] + items[i + 1:] if same_ns(o[2], o2[2])]
        if len({id(o) for _, o in clash}) > 1:
            dupes += 1
            exact = len({likely(o[2]) for _, o in items}) == 1 and not any(
                str(o[2]).startswith(("?", "~")) or o[2] == UNSET or str(o[1]).startswith("~") for _, o in items)
            print(f"{'DUPLICATE' if exact else 'POSSIBLE DUPLICATE'}: {kind} {key}")
            for r, o in items:
                print(f"   {r.label}: ns={o[2] or '-'}  {o[3]}  [{o[4].name}:{o[5]}]")
    if not dupes:
        print("none found")

    print("\n== NO DEFINITION in the paths given (in another repo, or missing)")
    mounts = [(likely(o[1]), o[2]) for _, o in all_objects if o[0] == "mount"]
    missing = 0
    for r, (kind, key, ns, detail, f, line) in all_refs:
        if key and not key.startswith("?") and not any(m == likely(key) and same_ns(mns, ns) for m, mns in mounts):
            missing += 1
            print(f"{kind} {key} (ns={ns}) used by {detail} in {r.label} [{f.name}:{line}]")
    if not missing:
        print("none found")

    print("\n== ROOT CREDENTIALS set by Terraform (rotating them outside Terraform breaks the next apply)")
    for r, (mount, ns, by, keys, f, line) in all_creds:
        print(f"mount {mount} (ns={ns}) by {by} in {r.label}: sets {', '.join(keys)}  [{f.name}:{line}]")
    if not all_creds:
        print("none found")

    print("\n== Unresolved values (check by hand)")
    for r, (kind, key, ns, detail, f, line) in all_unresolved:
        print(f"{r.label}: {kind} {key} ns={ns}  {detail}  [{f.name}:{line}]")
    if not all_unresolved:
        print("none")

    print("\n== Exposed secrets (values never printed)")
    for f, line, kind in secrets:
        print(f"{f}{':' + str(line) if line else ''}  {kind}")
    if not secrets:
        print("none found")
    return 0


if __name__ == "__main__":
    sys.stdout = Redactor(sys.stdout)
    sys.exit(main())
