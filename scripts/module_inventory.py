#!/usr/bin/env python3
"""Inventory a Terraform module for tf-newcomer-docs (SKILL.md step 2).

Usage:
  module_inventory.py <module-dir> [--repo-root DIR] [--groups FILE.json] [--shown N] [--tables]

Parsing comes from `terraform-docs json` (required: `brew install terraform-docs`). This script
adds only the checks terraform-docs doesn't do:
  - counts of variables, outputs, resources and data sources (from terraform-docs): use these
    numbers, never estimates
  - each variable's sensitive/validation flags, and UNUSED variables (no `var.<name>` outside
    the variable's own block)
  - count/for_each on each resource, for the "What it creates" table
  - signs that the module is a copy of a public module (provider_meta user agent, upstream names)
  - example callers: each relative `source` resolved. `ok` points at the module, `other` at another
    module that exists (a sibling the example also calls), `BROKEN` at a folder that is missing or
    has no .tf files. Callers elsewhere under --repo-root are listed too
  - exposed-secret candidates and state/tfvars files, by file and line, never the value

--groups FILE.json  Assign every variable to one figure input group. Each value is either a list of
                    variable names, or {"shown": N, "vars": [...]} when the figure lists the first N.
                    Checks each variable is in exactly one group and prints each box's "+N more".
--shown N           Default number of names a box lists before "+N more" (default 6).
--tables            Print Inputs and Outputs tables from terraform-docs data, in terraform-docs
                    column order with short types (`map(object)`, not the full object type).

Block bodies are found by the `terraform fmt` convention: a top-level block ends at the first
line that is exactly `}`.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SECRET_PATTERNS = [
    (re.compile(r"\bhvs\.[A-Za-z0-9_-]{20,}"), "Vault token"),
    (re.compile(r"\bhvb\.[A-Za-z0-9_-]{20,}"), "Vault batch token"),
    (re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"), "AWS access key ID"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key"),
    # Literals that mix letters and digits, with no path or URL characters, in a default or a
    # credential-named attribute. Paths (/aws/service/...) and URLs are skipped.
    (re.compile(r'^\s*default\s*=\s*"(?=[^"]*[0-9])(?=[^"]*[A-Za-z])[A-Za-z0-9+_=.-]{24,}"', re.M),
     "long literal default (check it isn't a credential)"),
    (re.compile(r'^\s*[a-z_]*(password|secret|token|secret_key|access_key)\s*=\s*"(?=[^"]*[0-9])(?=[^"]*[A-Za-z])[^"\s$]{8,}"', re.M | re.I),
     "credential-like literal"),
    # A non-empty literal default on a variable named for a credential (db_password, api_token).
    # Names that only contain such a word (tls_secret_name, http_tokens) are settings, not secrets.
    (re.compile(r'^variable\s+"(?:[^"]*_)?(?:password|passwd|secret|token|api_key|access_key|secret_key|private_key)(?:_pem)?"\s*\{(?:(?!^\})[\s\S])*?^\s*default\s*=\s*"[^"$\s]{4,}"', re.M | re.I),
     "literal default on a credential-named variable"),
]
# Values that are credentials wherever they appear. Anything matching is replaced before it is
# printed, so a secret in a default, an expression or a git remote can't reach the report or the doc.
REDACT = re.compile(
    r"\bhv[sb]\.[A-Za-z0-9_-]{20,}"                       # Vault tokens
    r"|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"                     # AWS access key IDs
    r"|\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}"
    r"|\bglpat-[A-Za-z0-9_-]{20,}|\bxox[abprs]-[A-Za-z0-9-]{10,}"
    r"|\b[A-Za-z0-9]{14}\.atlasv1\.[A-Za-z0-9]{60,}"      # HCP Terraform tokens
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)"
    r"|(?<=://)[^@/\s:]+:[^@/\s]+(?=@)")                  # user:password in a URL
CRED_NAME = re.compile(r"(?:^|_)(?:password|passwd|secret|token|api_key|access_key|secret_key|private_key)(?:_pem)?$", re.I)
HIDDEN = "<hidden>"
MAX_FILE_BYTES = 5 * 1024 * 1024


def redact(text):
    return REDACT.sub(HIDDEN, text)


class Redactor:
    """Wraps a stream so every line written goes through redact()."""

    def __init__(self, stream):
        self.stream = stream

    def write(self, text):
        return self.stream.write(redact(text))

    def __getattr__(self, name):
        return getattr(self.stream, name)


UPSTREAM_HINTS = [
    (re.compile(r'provider_meta\s+"[^"]+"\s*\{[^}]*user_agent[^}]*"([^"]+)"', re.S), "provider_meta user agent"),
    (re.compile(r"terraform-aws-modules|terraform-google-modules|Azure/terraform-azurerm|cloudposse"), "upstream name"),
    (re.compile(r"^(?:#|//)\s*Copyright\s+(?:\(c\)\s*)?(.+?)\s*$", re.M | re.I), "copyright header in a .tf file"),
]


def read(p):
    """A file's text, or "" when it can't be read, isn't UTF-8, or is too large to be hand-written code."""
    try:
        if Path(p).stat().st_size > MAX_FILE_BYTES:
            return ""
        return Path(p).read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return ""


def terraform_docs(mod):
    # The module's own .terraform-docs.yml is never read: terraform-docs gets a neutral config
    # instead. That config is the module author's, and it can make terraform-docs rewrite the
    # README (output.file with mode: inject), hide sections, recurse into submodules, read other
    # files into the header, or call a formatter plugin. None of that belongs in a read-only inventory.
    exe = shutil.which("terraform-docs")
    if not exe:
        sys.exit("terraform-docs is required: brew install terraform-docs (or see https://terraform-docs.io)")
    with tempfile.TemporaryDirectory() as tmp:
        cfg = Path(tmp) / "neutral-terraform-docs.yml"
        cfg.write_text('formatter: "json"\n')
        try:
            p = subprocess.run([exe, "json", "--sort=false", "--show", "all", "--config", str(cfg), str(mod)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        except subprocess.TimeoutExpired:
            sys.exit("terraform-docs timed out after 120 seconds")
    if p.returncode != 0:
        sys.exit(f"terraform-docs failed: {redact(p.stderr.strip())}")
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        sys.exit("terraform-docs printed something other than JSON: " + redact(p.stdout[:200]))


HEREDOC = re.compile(r"<<-?\s*([A-Za-z_]\w*)\s*$")


def block_end(text, pos):
    """Offset just past a top-level block's closing brace. pos is just after its opening '{'.

    The block ends on its own line when that line closes it (`provider "x" {}`), or else at the
    first line that is exactly '}'. A '}' at column 0 inside a heredoc doesn't count.
    """
    eol = text.find("\n", pos)
    if eol == -1:
        return len(text)
    first = text[pos:eol]
    if first.rstrip().endswith("}") and first.count("}") > first.count("{"):
        return eol
    heredoc, i = None, eol + 1
    h = HEREDOC.search(first)
    if h:
        heredoc = h.group(1)
    while i < len(text):
        j = text.find("\n", i)
        j = len(text) if j == -1 else j
        line = text[i:j]
        if heredoc:
            if line.strip() == heredoc:
                heredoc = None
        elif line.rstrip() == "}":
            return j
        else:
            h = HEREDOC.search(line)
            if h:
                heredoc = h.group(1)
        i = j + 1
    return len(text)


def block(text, header_re):
    """The top-level block whose header matches (header_re ends at its opening '{')."""
    m = re.search(header_re, text, re.M)
    if not m:
        return ""
    return text[m.start(): block_end(text, m.end())]


def all_blocks(text, kind):
    for m in re.finditer(r'^%s\s+"[^"]+"[^{\n]*\{' % kind, text, re.M):
        yield m.start(), text[m.start(): block_end(text, m.end())]


def short_type(t):
    t = " ".join((t or "any").split())
    for pre, name in (("map(object", "map(object)"), ("list(object", "list(object)"),
                      ("set(object", "set(object)"), ("object(", "object"), ("tuple(", "tuple")):
        if t.startswith(pre):
            return name
    return t


def fmt_default(inp, hide=False):
    """hide: the variable is sensitive or named for a credential, so its default is never shown."""
    if inp["required"]:
        return "n/a"
    d = inp["default"]
    if d is None:
        return "`null`"
    if hide and d not in ("", [], {}):
        return "(hidden: sensitive)"
    if isinstance(d, bool):
        return f"`{str(d).lower()}`"
    if isinstance(d, str):
        if "\n" in d or len(d) > 60:
            return "(long string: see the variable)"
        return '`"%s"`' % d.replace("|", "\\|")
    if isinstance(d, (dict, list)):
        if not d:
            return "`{}`" if isinstance(d, dict) else "`[]`"
        return "`{...}` (see the variable)" if isinstance(d, dict) else "`[...]` (see the variable)"
    return f"`{d}`"


def one_line(s):
    return " ".join((s or "").split()).replace("|", "\\|")


def find_tf(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", ".terraform", "node_modules")]
        for f in filenames:
            if f.endswith(".tf"):
                yield Path(dirpath) / f


def callers(mod, repo_root):
    """(file, line, source, resolved, status) for module blocks with relative sources."""
    own = [mod / d for d in ("examples", "_examples", "example", "tests") if (mod / d).is_dir()]
    roots = set(own) | ({Path(repo_root).resolve()} if repo_root else set())
    seen, out = set(), []
    for root in roots:
        for p in find_tf(root):
            if p in seen or p.parent == mod:
                continue
            seen.add(p)
            t = read(p)
            for start, b in all_blocks(t, "module"):
                sm = re.search(r'^\s*source\s*=\s*"([^"]+)"', b, re.M)
                if not sm or not sm.group(1).startswith((".", "/")):
                    continue
                target = (p.parent / sm.group(1)).resolve()
                in_own = any(str(p).startswith(str(o) + os.sep) for o in own)
                points_here = target == mod or str(target).startswith(str(mod) + os.sep)
                if in_own or points_here:
                    status = "ok" if points_here else "other" if target.is_dir() and any(target.glob("*.tf")) else "BROKEN"
                    out.append((p, t[:start].count("\n") + 1, sm.group(1), target, status))
    return out


def utf8_output():
    """Windows pipes default to the ANSI code page, which can't print every character a repo
    holds. Write UTF-8 and replace what still can't be encoded, rather than crash."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("module")
    ap.add_argument("--repo-root", help="search here for callers too (default: git top level, if any)")
    ap.add_argument("--groups", help="JSON file mapping figure input groups to variable names")
    ap.add_argument("--shown", type=int, default=6)
    ap.add_argument("--tables", action="store_true")
    a = ap.parse_args()
    utf8_output()
    if a.tables and a.groups:
        ap.error("use --tables or --groups, not both")
    if a.groups and not Path(a.groups).is_file():
        sys.exit(f"groups file not found: {a.groups}")
    mod = Path(a.module).resolve()
    tf = sorted(mod.glob("*.tf"))
    if not tf:
        sys.exit(f"no .tf files in {mod}" + (" (.tf.json files aren't read)" if any(mod.glob("*.tf.json")) else ""))
    docs = terraform_docs(mod)
    files = {p: read(p) for p in tf}
    allt = "\n".join(files.values())
    inputs, outputs = docs["inputs"], docs["outputs"]
    managed = [r for r in docs["resources"] if r["mode"] == "managed"]
    data = [r for r in docs["resources"] if r["mode"] == "data"]

    def var_block(n):
        return block(allt, r'^variable\s+"%s"\s*\{' % re.escape(n))

    def out_block(n):
        return block(allt, r'^output\s+"%s"\s*\{' % re.escape(n))

    def sensitive(b):
        return re.search(r"^\s{2}sensitive\s*=\s*true", b, re.M) is not None

    def hide(i):
        return sensitive(var_block(i["name"])) or CRED_NAME.search(i["name"]) is not None

    unused = []
    for i in inputs:
        b = var_block(i["name"])
        if not re.search(r"\bvar\.%s\b" % re.escape(i["name"]), allt.replace(b, "", 1)):
            unused.append(i["name"])

    if a.tables:
        print("## Inputs\n\n| Name | Description | Type | Default | Required |\n| --- | --- | --- | --- | --- |")
        for i in inputs:
            notes = (" Sensitive." if sensitive(var_block(i["name"])) else "") + (" Not used yet." if i["name"] in unused else "")
            print(f"| {i['name']} | {one_line(i['description'])}{notes} | `{short_type(i['type'])}` | {fmt_default(i, hide(i))} | {'yes' if i['required'] else 'no'} |")
        print("\n## Outputs\n\n| Name | Description |\n| --- | --- |")
        for o in outputs:
            sens = " Sensitive." if sensitive(out_block(o["name"])) else ""
            print(f"| {o['name']} | {one_line(o['description'])}{sens} |")
        return 0

    repo_root = a.repo_root
    if repo_root is None:
        d = mod
        while d != d.parent and not (d / ".git").exists():
            d = d.parent
        repo_root = str(d) if (d / ".git").exists() else None

    print("== Requirements (terraform-docs)")
    for r in docs["requirements"]:
        print(f"{r['name']} {r.get('version') or '(any)'}")
    has_provider = re.search(r'^provider\s+"', allt, re.M) is not None
    print("provider block in module: " + ("yes" if has_provider else "no"))

    print("\n== Counts (use these numbers)")
    print(f"variables {len(inputs)} | outputs {len(outputs)} | resources {len(managed)} | data sources {len(data)} | unused variables {len(unused)}")

    print("\n== Variables (flags: S sensitive, V validation)")
    for i in inputs:
        b = var_block(i["name"])
        flags = ("S" if sensitive(b) else "-") + ("V" if re.search(r"^\s*validation\s*\{", b, re.M) else "-")
        print(f"{i['name']:40} {flags} {short_type(i['type']):14} {('default ' + fmt_default(i, hide(i))) if not i['required'] else 'REQUIRED':34} {'UNUSED' if i['name'] in unused else ''}")

    print("\n== Resources and data sources")
    for r in managed + data:
        kind = "resource" if r["mode"] == "managed" else "data"
        # terraform-docs splits "tfe_variable_set" into provider "tfe" and type "variable_set"
        rtype = r["type"] if r["type"].startswith(r["provider"] + "_") else r["provider"] + "_" + r["type"]
        b = block(allt, r'^%s\s+"%s"\s+"%s"\s*\{' % (kind, re.escape(rtype), re.escape(r["name"])))
        if not b:
            print(f"{kind:8} {rtype + '.' + r['name']:52} NOT FOUND in the .tf files: check by hand")
            continue
        cf = re.search(r"^\s{2}(count|for_each)\s*=\s*(.+)$", b, re.M)
        print(f"{kind:8} {rtype + '.' + r['name']:52} {cf.group(1) + ': ' + cf.group(2)[:70] if cf else 'always'}")

    print("\n== Outputs")
    print(", ".join(o["name"] + (" (sensitive)" if sensitive(out_block(o["name"])) else "") for o in outputs))

    print("\n== Copied from a public module?")
    hints = [(kind, m.group(1) if m.groups() else m.group(0)) for rx, kind in UPSTREAM_HINTS for m in rx.finditer(allt)]
    for kind, val in dict.fromkeys(hints):
        print(f"likely: {kind}: {val}  -> ask the author whether it is modified, and which upstream version")
    for name in ("LICENSE", "LICENSE.txt", "LICENSE.md", "NOTICE"):
        if (mod / name).is_file():
            hints.append(("file", name))
            print(f"likely: the module ships its own {name} file  -> ask the author where it was copied from, and which version")
    if not hints:
        print("no signs found")

    local = [m for m in docs.get("modules") or [] if str(m.get("source", "")).startswith((".", "/"))]
    if local:
        print("\n== Local modules it calls (run this script on each: what they create isn't counted above)")
        for m in local:
            print(f"module.{m['name']}  source = \"{m['source']}\" -> {(mod / m['source']).resolve()}")

    print("\n== Example callers")
    cs = callers(mod, repo_root)
    if not cs:
        print("none found (searched the module's examples" + (f" and {repo_root})" if repo_root else ")"))
    for p, line, src, target, ok in cs:
        print(f"{ok:6} {p}:{line} source = \"{src}\" -> {target}")
    if any(ok == "BROKEN" for *_, ok in cs):
        print("BROKEN callers can't run. Report them to the author and don't link them from the doc.")

    print("\n== Exposed secrets (values never printed)")
    caller_dirs = {p.parent for p, *_ in cs}
    scan = dict.fromkeys(list(files) + list(find_tf(mod)) + [q for d in caller_dirs for q in d.glob("*.tf")])
    hits = []
    for p in scan:
        t = read(p)
        for rx, kind in SECRET_PATTERNS:
            hits += [(p, t[: m.start()].count("\n") + 1, kind) for m in rx.finditer(t)]
    pats = ("*.tfstate", "*.tfstate.backup", "*.tfvars", "*.tfvars.json")
    state = sorted({q for pat in pats for q in mod.rglob(pat) if ".terraform" not in q.parts}
                   | {q for d in caller_dirs for pat in pats for q in d.glob(pat)})
    for p, line, kind in hits:
        print(f"CHECK  {p}:{line} {kind}")
    for q in state:
        print(f"STATE  {q} (state and tfvars files often hold secrets; check whether it's committed)")
    if not hits and not state:
        print("none found")

    if a.groups:
        raw = json.loads(Path(a.groups).read_text(encoding="utf-8"))
        g = {k: (v["vars"] if isinstance(v, dict) else v) for k, v in raw.items()}
        shown = {k: (v.get("shown", a.shown) if isinstance(v, dict) else a.shown) for k, v in raw.items()}
        names = [i["name"] for i in inputs]
        placed = [n for v in g.values() for n in v]
        missing = [n for n in names if n not in placed]
        dupes = sorted({n for n in placed if placed.count(n) > 1})
        unknown = [n for n in placed if n not in names]
        print("\n== Figure groups")
        for k, v in g.items():
            s = min(shown[k], len(v))
            more = len(v) - s
            print(f"{k}: {len(v)} variables. List: {', '.join(v[:s])}" + (f", then '+ {more} more'" if more else ""))
        for label, lst in (("not in any group", missing), ("in more than one group", dupes), ("not a variable", unknown)):
            if lst:
                print(f"ERROR {label}: {', '.join(lst)}")
        if missing or dupes or unknown:
            return 1
    return 0


if __name__ == "__main__":
    sys.stdout = Redactor(sys.stdout)
    sys.exit(main())
