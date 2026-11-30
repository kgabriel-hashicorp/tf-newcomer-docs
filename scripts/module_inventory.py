#!/usr/bin/env python3
"""Inventory a Terraform module for tf-newcomer-docs (SKILL.md step 2).

Usage:
  module_inventory.py <module-dir> [--repo-root DIR] [--groups FILE.json] [--tables]

Prints, from the code itself:
  - requirements (required_version, required_providers), and whether the module has a provider block
  - counts of variables, outputs, resources and data sources: use these numbers, never estimates
  - every variable with its short type, default, sensitive/validation flags and whether it is UNUSED
  - resources and data sources, with count/for_each
  - signs that the module is a copy of a public module (provider_meta user agent, upstream names)
  - example callers: each relative `source` resolved; BROKEN when a file in the module's own
    examples does not resolve to the module; callers elsewhere under --repo-root
  - exposed-secret candidates and state/tfvars files, by file and line, never the value

--groups FILE.json  Assign every variable to one figure input group. Each value is either a list of
                    variable names, or {"shown": N, "vars": [...]} when the figure lists the first N.
                    A plain list uses --shown. Checks each variable is in exactly one group and
                    prints the "+N more" count for each box.
--shown N           Default number of names a box lists before "+N more" (default 6).
--tables            Print Inputs and Outputs tables (terraform-docs column order, short types).

Standard library only. Parses HCL with a brace matcher, which handles the module layouts this
skill meets; it is not a full HCL parser.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

SECRET_PATTERNS = [
    (re.compile(r"\bhvs\.[A-Za-z0-9_-]{20,}"), "Vault token"),
    (re.compile(r"\bhvb\.[A-Za-z0-9_-]{20,}"), "Vault batch token"),
    (re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"), "AWS access key ID"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key"),
    # Literals that mix letters and digits, contain no path or URL characters, and sit in a
    # default or a credential-named attribute. Paths (/aws/service/...) and URLs are skipped.
    (re.compile(r'^\s*default\s*=\s*"(?=[^"]*[0-9])(?=[^"]*[A-Za-z])[A-Za-z0-9+_=.-]{24,}"', re.M),
     "long literal default (check it isn't a credential)"),
    (re.compile(r'^\s*[a-z_]*(password|secret|token|secret_key|access_key)\s*=\s*"(?=[^"]*[0-9])(?=[^"]*[A-Za-z])[A-Za-z0-9+_=./-]{8,}"', re.M | re.I),
     "credential-like literal"),
]
UPSTREAM_HINTS = [
    (re.compile(r'provider_meta\s+"[^"]+"\s*\{[^}]*user_agent[^}]*"([^"]+)"', re.S), "provider_meta user agent"),
    (re.compile(r"terraform-aws-modules|terraform-google-modules|Azure/terraform-azurerm|cloudposse"), "upstream name"),
]


def read(p):
    try:
        return Path(p).read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return ""


def match_brace(t, i):
    """Index just past the '}' matching the '{' at t[i-1]. Skips strings, comments and heredocs."""
    depth, n = 1, len(t)
    while i < n and depth:
        c = t[i]
        if c == '"':
            i += 1
            while i < n and t[i] != '"':
                i += 2 if t[i] == "\\" else 1
        elif c == "#" or t.startswith("//", i):
            i = t.find("\n", i)
            i = n if i < 0 else i
        elif t.startswith("/*", i):
            i = t.find("*/", i)
            i = n if i < 0 else i + 1
        elif t.startswith("<<", i):
            m = re.match(r"<<-?([A-Z_]+)\n", t[i:])
            if m:
                end = re.search(r"^\s*%s\s*$" % m.group(1), t[i + m.end():], re.M)
                i = i + m.end() + (end.end() if end else len(t))
                continue
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        i += 1
    return i


def blocks(text, kind, labels=1):
    """[(label(s), body)] for top-level blocks like `variable "x" {` or `resource "t" "n" {`."""
    pat = r'^%s%s\s*\{' % (kind, r'\s+"([^"]+)"' * labels)
    out = []
    for m in re.finditer(pat, text, re.M):
        end = match_brace(text, m.end())
        out.append((m.groups() if labels > 1 else m.group(1), text[m.start():end]))
    return out


def top_attr(body, key):
    m = re.search(r"^\s{2}%s\s*=\s*(.*)$" % key, body, re.M)
    if not m:
        return None
    v = m.group(1).strip()
    sm = re.match(r'"((?:[^"\\]|\\.)*)"', v)
    return sm.group(1) if sm else v


def short_type(body):
    t = top_attr(body, "type") or "any"
    for pre, name in (("map(object", "map(object)"), ("list(object", "list(object)"),
                      ("set(object", "set(object)"), ("object(", "object"), ("tuple(", "tuple")):
        if t.startswith(pre):
            return name
    return t


def short_default(body):
    m = re.search(r"^\s{2}default\s*=\s*(.*)$", body, re.M)
    if not m:
        return None
    d = m.group(1).strip()
    if d in ("{", "["):
        return "`{...}` (see `variables.tf`)" if d == "{" else "`[...]` (see `variables.tf`)"
    return f"`{d}`"


def description(body):
    d = top_attr(body, "description")
    if d and d.startswith("<<"):
        m = re.search(r"<<-?([A-Z_]+)\n(.*?)^\s*\1\s*$", body, re.M | re.S)
        d = " ".join(m.group(2).split()) if m else ""
    return (d or "").replace("|", "\\|")


def tf_files(d):
    return sorted(p for p in Path(d).glob("*.tf"))


def inventory(mod):
    files = {p: read(p) for p in tf_files(mod)}
    allt = "\n".join(files.values())
    vars_, outs, res, data = [], [], [], []
    for p, t in files.items():
        vars_ += [(n, b, p) for n, b in blocks(t, "variable")]
        outs += [(n, b, p) for n, b in blocks(t, "output")]
        res += [(n, b, p) for n, b in blocks(t, "resource", 2)]
        data += [(n, b, p) for n, b in blocks(t, "data", 2)]
    return files, allt, vars_, outs, res, data


def used(name, own_body, allt):
    rest = allt.replace(own_body, "", 1)
    return re.search(r"\bvar\.%s\b" % re.escape(name), rest) is not None


def find_tf(root, skip):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", ".terraform", "node_modules")]
        for f in filenames:
            p = Path(dirpath) / f
            if f.endswith(".tf") and not str(p).startswith(skip):
                yield p


def callers(mod, repo_root):
    """(file, line, source, resolved, ok) for module blocks with relative sources."""
    mod = mod.resolve()
    own = [mod / d for d in ("examples", "_examples", "example", "tests") if (mod / d).is_dir()]
    scan = set(own)
    if repo_root:
        scan.add(Path(repo_root).resolve())
    seen, out = set(), []
    for root in scan:
        for p in find_tf(root, str(mod) + os.sep + ".terraform"):
            if p in seen or p.parent == mod:
                continue
            seen.add(p)
            t = read(p)
            for m in re.finditer(r'^module\s+"[^"]+"\s*\{', t, re.M):
                body = t[m.start():match_brace(t, m.end())]
                src = top_attr(body, "source")
                if not src or not src.startswith((".", "/")):
                    continue
                target = (p.parent / src).resolve()
                in_own = any(str(p).startswith(str(o) + os.sep) for o in own)
                points_here = target == mod or str(target).startswith(str(mod) + os.sep)
                if in_own or points_here:
                    line = t[: m.start()].count("\n") + 1
                    out.append((p, line, src, target, points_here))
    return out


def secrets(paths):
    hits = []
    for p in paths:
        t = read(p)
        for rx, kind in SECRET_PATTERNS:
            for m in rx.finditer(t):
                hits.append((p, t[: m.start()].count("\n") + 1, kind))
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("module")
    ap.add_argument("--repo-root", help="search here for callers too (default: git top level, if any)")
    ap.add_argument("--groups", help="JSON file mapping figure input groups to variable names")
    ap.add_argument("--shown", type=int, default=6)
    ap.add_argument("--tables", action="store_true")
    a = ap.parse_args()
    mod = Path(a.module).resolve()
    if not tf_files(mod):
        sys.exit(f"no .tf files in {mod}")
    repo_root = a.repo_root
    if repo_root is None:
        d = mod
        while d != d.parent and not (d / ".git").exists():
            d = d.parent
        repo_root = str(d) if (d / ".git").exists() else None

    files, allt, vars_, outs, res, data = inventory(mod)

    if a.tables:
        print("## Inputs\n\n| Name | Description | Type | Default | Required |\n| --- | --- | --- | --- | --- |")
        for n, b, _ in vars_:
            d = short_default(b)
            print(f"| {n} | {description(b)} | `{short_type(b)}` | {d or 'n/a'} | {'no' if d else 'yes'} |")
        print("\n## Outputs\n\n| Name | Description |\n| --- | --- |")
        for n, b, _ in outs:
            sens = " Sensitive." if re.search(r"^\s{2}sensitive\s*=\s*true", b, re.M) else ""
            print(f"| {n} | {description(b)}{sens} |")
        return 0

    rv = re.search(r'required_version\s*=\s*"([^"]+)"', allt)
    print("== Requirements")
    print(f"terraform {rv.group(1) if rv else '(not set)'}")
    for m in re.finditer(r'^\s+([a-z0-9_-]+)\s*=\s*\{\s*\n\s*source\s*=\s*"([^"]+)"\s*\n\s*version\s*=\s*"([^"]+)"', allt, re.M):
        print(f"{m.group(1)} ({m.group(2)}) {m.group(3)}")
    print(f"provider block in module: {'yes' if re.search(r'^provider\\s+\"', allt, re.M) else 'no'}")

    unused = [n for n, b, _ in vars_ if not used(n, b, allt)]
    print("\n== Counts (use these numbers)")
    print(f"variables {len(vars_)} | outputs {len(outs)} | resources {len(res)} | data sources {len(data)} | unused variables {len(unused)}")

    print("\n== Variables")
    for n, b, p in vars_:
        flags = ("S" if re.search(r"^\s{2}sensitive\s*=\s*true", b, re.M) else "-") + ("V" if "validation" in b else "-")
        d = short_default(b)
        print(f"{n:40} {flags} {short_type(b):14} {('default ' + d) if d else 'REQUIRED':34} {'UNUSED' if n in unused else ''}")

    print("\n== Resources and data sources")
    for kind, items in (("resource", res), ("data", data)):
        for (t, n), b, p in items:
            cf = re.search(r"^\s{2}(count|for_each)\s*=\s*(.+)$", b, re.M)
            print(f"{kind:8} {t}.{n:24} {cf.group(1) + ': ' + cf.group(2)[:70] if cf else 'always'}")

    print("\n== Outputs")
    print(", ".join(n for n, _, _ in outs))

    print("\n== Copied from a public module?")
    hints = [(kind, m.group(1) if m.groups() else m.group(0)) for rx, kind in UPSTREAM_HINTS for m in rx.finditer(allt)]
    if hints:
        for kind, val in dict.fromkeys(hints):
            print(f"likely: {kind}: {val}  -> ask the author whether it is modified, and which upstream version")
    else:
        print("no signs found")

    print("\n== Example callers")
    cs = callers(mod, repo_root)
    if not cs:
        print("none found (searched the module's examples" + (f" and {repo_root})" if repo_root else ")"))
    for p, line, src, target, ok in cs:
        print(f"{'ok    ' if ok else 'BROKEN'} {p}:{line} source = \"{src}\" -> {target}")
    if any(not ok for *_, ok in cs):
        print("BROKEN callers can't run. Report them to the author and don't link them from the doc.")

    print("\n== Exposed secrets (values never printed)")
    caller_dirs = {p.parent for p, *_ in cs}
    scan = list(files) + [q for d in caller_dirs for q in d.glob("*.tf")]
    hits = secrets(dict.fromkeys(scan))
    state = [q for d in {mod, *caller_dirs} for pat in ("*.tfstate", "*.tfstate.backup", "*.tfvars", "*.tfvars.json")
             for q in d.glob(pat)]
    for p, line, kind in hits:
        print(f"CHECK  {p}:{line} {kind}")
    for q in state:
        print(f"STATE  {q} (state and tfvars files often hold secrets; check whether it's committed)")
    if not hits and not state:
        print("none found")

    if a.groups:
        raw = json.loads(Path(a.groups).read_text())
        g = {k: (v["vars"] if isinstance(v, dict) else v) for k, v in raw.items()}
        shown = {k: (v.get("shown", a.shown) if isinstance(v, dict) else a.shown) for k, v in raw.items()}
        names = [n for n, _, _ in vars_]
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
    sys.exit(main())
