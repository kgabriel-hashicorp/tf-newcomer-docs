#!/usr/bin/env python3
"""Check tf-newcomer-docs output: .drawio files and Mermaid blocks in markdown.

Usage:
  check_diagrams.py <path> [<path> ...] [--tokens FILE ...]
  check_diagrams.py --decompress FILE.drawio

Paths may be files or directories (searched recursively for *.drawio, *.drawio.svg and *.md).
ERROR lines must be fixed; WARN lines must be fixed or justified in the delivery note.
Exit code is 1 if any ERROR was reported. Standard library only; uses `mmdc` if installed.
"""
import argparse
import base64
import html
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TOKENS_FILE = SKILL_DIR / "diagrams" / "style-tokens.md"

# Budgets mirror diagrams/style-tokens.md ("Budgets").
MAX_DIAGRAM_BYTES = 20 * 1024 * 1024  # largest file read, and largest diagram inflated
MAX_LABEL_WORDS, MAX_LABEL_CHARS = 3, 24
MAX_CONTAINER_WORDS, MAX_CONTAINER_CHARS = 4, 32
MAX_LIST_LINES, MAX_LIST_LINE_CHARS = 12, 40
DRAWIO_MAX_COMPONENTS, DRAWIO_MAX_EDGES, DRAWIO_MAX_BOUNDARIES, DRAWIO_MAX_BADGES = 12, 14, 3, 10
MIN_BADGE_GAP = 40  # px between badge centres
# Module figure (has tfnd=list boxes): <= 4 input groups + 6 resources + 8 outputs, no boundaries, no badges.
MODULE_MAX_COMPONENTS, MODULE_MAX_EDGES = 18, 14
FLOW_MAX_NODES = 9
SEQ_MAX_PARTICIPANTS, SEQ_MAX_MESSAGES, SEQ_MAX_BLOCKS = 5, 12, 1

COLOR_KEYS = ("fillColor", "strokeColor", "fontColor", "labelBackgroundColor", "gradientColor")
COLOR_WORDS = {"none", "default", "inherit", "transparent", ""}
HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")


def parse_xml(text):
    """Parse diagram XML from a file the skill didn't write. Entity declarations are refused:
    a diagram never needs them, and they are how XML bombs and external-file reads work."""
    if "<!ENTITY" in text:
        raise ET.ParseError("entity declarations are not allowed in a diagram")
    return ET.fromstring(text)


def read_text(path):
    if path.stat().st_size > MAX_DIAGRAM_BYTES:
        raise ValueError(f"file is larger than {MAX_DIAGRAM_BYTES // (1024 * 1024)} MB")
    return path.read_text(encoding="utf-8")


class Report:
    def __init__(self):
        self.errors = 0
        self.warnings = 0

    def error(self, where, msg):
        self.errors += 1
        print(f"ERROR {where}: {msg}")

    def warn(self, where, msg):
        self.warnings += 1
        print(f"WARN  {where}: {msg}")


def load_palette(extra):
    files = [TOKENS_FILE, *extra]
    palette = set()
    for f in files:
        palette |= {h.upper() for h in HEX.findall(Path(f).read_text(encoding="utf-8"))}
    return palette


def parse_style(style):
    out = {}
    for part in (style or "").split(";"):
        if not part:
            continue
        k, _, v = part.partition("=")
        out[k] = v if _ else True
    return out


def plain(value):
    return html.unescape(re.sub(r"<[^>]+>", " ", value or "")).strip()


def list_lines(value):
    """Lines of a module-figure list box: split on <br> (or newlines), then strip tags."""
    parts = re.split(r"<br\s*/?>|\n", value or "", flags=re.I)
    return [html.unescape(re.sub(r"<[^>]+>", "", p)).strip() for p in parts if p.strip()]


def check_list(r, where, value):
    lines = list_lines(value)
    if len(lines) > MAX_LIST_LINES:
        r.warn(where, f"list box has {len(lines)} lines (budget {MAX_LIST_LINES}); split the group")
    for ln in lines:
        if len(ln) > MAX_LIST_LINE_CHARS:
            r.warn(where, f'list line "{ln}" is over {MAX_LIST_LINE_CHARS} chars')


def check_label(r, where, label, max_words, max_chars, question_ok=False):
    """question_ok: a flowchart decision node ({...}) may end in '?'."""
    if not label:
        return
    words = label.split()
    if len(words) > max_words or len(label) > max_chars:
        r.warn(where, f'label "{label}" is over {max_words} words / {max_chars} chars')
    if re.search(r"[.!]$" if question_ok else r"[.!?]$", label) or "\n" in label:
        r.warn(where, f'label "{label}" reads like a sentence')


# ---------------------------------------------------------------- draw.io

def decode_diagram(diagram):
    """Return the mxGraphModel element of a <diagram>, decompressing if needed."""
    model = diagram.find("mxGraphModel")
    if model is not None:
        return model, False
    text = (diagram.text or "").strip()
    if not text:
        return None, False
    # A compressed diagram is untrusted input: stop at MAX_DIAGRAM_BYTES instead of inflating a bomb.
    d = zlib.decompressobj(-15)
    raw = d.decompress(base64.b64decode(text), MAX_DIAGRAM_BYTES)
    if d.unconsumed_tail:
        raise ValueError(f"compressed diagram inflates to more than {MAX_DIAGRAM_BYTES // (1024 * 1024)} MB")
    return parse_xml(urllib.parse.unquote(raw.decode("utf-8"))), True


def check_drawio(r, path, palette):
    where = str(path)
    try:
        root = parse_xml(read_text(path))
        if path.name.endswith(".drawio.svg"):
            content = root.get("content")
            if not content:
                r.error(where, "SVG has no embedded diagram; export with --embed-diagram so it stays editable")
                return None
            root = parse_xml(content)
    except ET.ParseError as e:
        r.error(where, f"not well-formed XML: {e}")
        return None
    except (ValueError, OSError) as e:
        r.error(where, f"cannot read: {e}")
        return None
    diagrams = root.findall("diagram") if root.tag == "mxfile" else []
    if not diagrams:
        r.error(where, "no <mxfile><diagram> found")
        return None
    max_badge = None
    for d in diagrams:
        dwhere = f"{where} [{d.get('name') or d.get('id')}]"
        try:
            model, compressed = decode_diagram(d)
        except Exception as e:  # noqa: BLE001 - report any decode failure
            r.error(dwhere, f"cannot decode compressed diagram: {e}")
            continue
        if model is None:
            r.error(dwhere, "diagram has no mxGraphModel")
            continue
        if compressed:
            r.warn(dwhere, "diagram is compressed; write plain XML so it diffs and edits cleanly")
        b = check_model(r, dwhere, model, palette)
        if b is not None:
            max_badge = max(max_badge or 0, b)
    return max_badge


def check_model(r, where, model, palette):
    if model.get("background", "").upper() not in palette | {"#FFFFFF"}:
        r.warn(where, "set mxGraphModel background to the bg token so the exported SVG reads on dark themes")
    cells = model.findall("./root/mxCell")
    if any(c.get("id") is None for c in cells):
        r.error(where, f"{sum(c.get('id') is None for c in cells)} cell(s) have no id")
    ids = [c.get("id") for c in cells if c.get("id") is not None]
    seen, dupes = set(), set()
    for i in ids:
        (dupes if i in seen else seen).add(i)
    for i in sorted(dupes):
        r.error(where, f"duplicate cell id {i!r}")
    if "0" not in seen or "1" not in seen:
        r.error(where, 'missing required cells id="0" and id="1" parent="0"')
    by_id = {c.get("id"): c for c in cells}
    children = {}
    for c in cells:
        p = c.get("parent")
        if c.get("id") != "0":
            if p not in by_id:
                r.error(where, f"cell {c.get('id')!r} has unknown parent {p!r}")
            children.setdefault(p, []).append(c)

    components = edges = boundaries = 0
    is_module = any(parse_style(c.get("style")).get("tfnd") == "list" for c in cells)
    badges = []
    for c in cells:
        cid = c.get("id")
        if cid in ("0", "1"):
            continue
        st = parse_style(c.get("style"))
        cw = f"{where} cell {cid!r}"
        label = plain(c.get("value"))

        ff = st.get("fontFamily")
        if isinstance(ff, str) and "," not in ff:
            r.warn(cw, f"fontFamily={ff} has no fallback; use the list in style-tokens.md so GitHub doesn't show a serif font")
        for k in COLOR_KEYS:
            v = st.get(k)
            if isinstance(v, str) and v.lower() not in COLOR_WORDS and v.upper() not in palette:
                r.warn(cw, f"{k}={v} is not a token in style-tokens.md")

        if c.get("edge") == "1":
            edges += 1
            for end in ("source", "target"):
                t = c.get(end)
                if t is None:
                    r.warn(cw, f"edge has no {end}; it will not follow its component when moved")
                elif t not in by_id:
                    r.error(cw, f"edge {end} {t!r} does not exist")
            check_label(r, cw, label, MAX_LABEL_WORDS, MAX_LABEL_CHARS)
            continue

        if c.get("vertex") != "1":
            continue
        if c.find("mxGeometry") is None:
            r.error(cw, "vertex has no mxGeometry")
        if "ellipse" in st and re.fullmatch(r"[0-9]+", label):
            badges.append((int(label), cid))
            continue
        if st.get("tfnd") == "list":
            components += 1
            check_list(r, cw, c.get("value"))
            continue
        if "text" in st or "line" in st:
            check_label(r, cw, label, MAX_CONTAINER_WORDS, MAX_CONTAINER_CHARS)
            continue
        is_container = st.get("container") == "1" or any(
            ch.get("vertex") == "1" and not ("ellipse" in parse_style(ch.get("style")))
            for ch in children.get(cid, [])
        )
        if is_container:
            if st.get("dashed") == "1":
                boundaries += 1
            check_label(r, cw, label, MAX_CONTAINER_WORDS, MAX_CONTAINER_CHARS)
        else:
            components += 1
            check_label(r, cw, label, MAX_LABEL_WORDS, MAX_LABEL_CHARS)

    kind = "module figure" if is_module else "workflow figure"
    max_c = MODULE_MAX_COMPONENTS if is_module else DRAWIO_MAX_COMPONENTS
    max_e = MODULE_MAX_EDGES if is_module else DRAWIO_MAX_EDGES
    if components > max_c:
        r.warn(where, f"{components} components ({kind} budget {max_c}); split into overview + detail")
    if edges > max_e:
        r.warn(where, f"{edges} connectors ({kind} budget {max_e})")
    if boundaries > (0 if is_module else DRAWIO_MAX_BOUNDARIES):
        r.warn(where, f"{boundaries} dashed boundaries ({kind} budget {0 if is_module else DRAWIO_MAX_BOUNDARIES})")
    if is_module and badges:
        r.warn(where, "module figures have no step badges; badges belong to workflow figures")

    if not badges:
        return None
    nums = sorted(n for n, _ in badges)
    expected = list(range(1, nums[-1] + 1))
    missing = sorted(set(expected) - set(nums))
    extra = sorted({n for n in nums if nums.count(n) > 1})
    if missing:
        r.error(where, f"badge numbers have gaps: missing {missing}")
    if extra:
        r.warn(where, f"badge numbers repeated: {extra} (fine only if one step is drawn twice)")
    if nums[-1] > DRAWIO_MAX_BADGES:
        r.warn(where, f"{nums[-1]} steps (budget {DRAWIO_MAX_BADGES}); split the figure")

    def centre(cid):
        x = y = 0.0
        g = by_id[cid].find("mxGeometry")
        w = float(g.get("width", 0)) if g is not None else 0
        h = float(g.get("height", 0)) if g is not None else 0
        while cid not in ("0", "1", None) and cid in by_id:
            g = by_id[cid].find("mxGeometry")
            if g is not None:
                x += float(g.get("x", 0))
                y += float(g.get("y", 0))
            cid = by_id[cid].get("parent")
        return x + w / 2, y + h / 2

    pos = [(n, centre(cid)) for n, cid in badges]
    for i, (n1, (x1, y1)) in enumerate(pos):
        for n2, (x2, y2) in pos[i + 1:]:
            d = ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5
            if d < MIN_BADGE_GAP:
                r.warn(where, f"badges {n1} and {n2} are {d:.0f} px apart (keep at least {MIN_BADGE_GAP} px); the reader can't tell which connector each belongs to")
    return nums[-1]


# ---------------------------------------------------------------- Mermaid

MERMAID_BLOCK = re.compile(r"^([ \t]*)(```+|~~~+)mermaid[ \t]*\n(.*?)^[ \t]*\2[ \t]*$", re.S | re.M)
SEQ_MSG = re.compile(r"^\s*([\w .-]*?\w)\s*(-->>|->>|--\)|-\)|--x|-x|-->|->)\s*[+-]?([\w .-]*?\w)\s*:\s*(.*)$")
SEQ_PARTICIPANT = re.compile(r"^\s*(participant|actor)\s+(.+?)(?:\s+as\s+(.*))?$")
SEQ_BLOCK = re.compile(r"^\s*(alt|opt|loop|par|critical|break)\b")
FLOW_NODE = re.compile(r'\b([A-Za-z][\w-]*)\s*(\(\[|\[\[|\[\(|\(\(|\[|\(|\{\{|\{|>)\s*"?([^"\]\)\}]*)"?\s*(?:\]\)|\]\]|\)\]|\)\)|\]|\)|\}\}|\})')
FLOW_EDGE_LABEL = re.compile(r'--\s*"([^"]+)"\s*-->|-\.\s*"([^"]+)"\s*\.->|\|([^|]+)\|')
FLOW_COMPACT = re.compile(r'[\w\]\)\}]\s?--[A-Za-z][^>\n]*-->')


def check_mermaid(r, where, src):
    lines = [ln for ln in src.splitlines() if ln.strip() and not ln.strip().startswith("%%")]
    if not lines:
        r.error(where, "empty mermaid block")
        return None
    head = lines[0].split()[0]
    if head == "sequenceDiagram":
        return check_sequence(r, where, lines[1:])
    if head in ("flowchart", "graph"):
        check_flowchart(r, where, src, lines)
    return None


def check_sequence(r, where, lines):
    participants, messages, blocks, depth, max_depth = set(), 0, 0, 0, 0
    for ln in lines:
        s = ln.strip()
        m = SEQ_PARTICIPANT.match(s)
        if m:
            participants.add(m.group(2).strip())
            check_label(r, where, (m.group(3) or m.group(2)).strip(), MAX_LABEL_WORDS, MAX_LABEL_CHARS)
            continue
        if SEQ_BLOCK.match(s):
            blocks += 1
            depth += 1
            max_depth = max(max_depth, depth)
            continue
        if s == "end":
            depth = max(0, depth - 1)
            continue
        m = SEQ_MSG.match(s)
        if m:
            messages += 1
            participants.update((m.group(1).strip(), m.group(3).strip()))  # undeclared participants count too
            check_label(r, where, m.group(4).strip(), MAX_LABEL_WORDS, MAX_LABEL_CHARS)
    if not any(ln.split()[:1] == ["autonumber"] for ln in lines):
        r.warn(where, "sequenceDiagram without autonumber; numbers must match the doc's step list")
    if len(participants) > SEQ_MAX_PARTICIPANTS:
        r.warn(where, f"{len(participants)} participants (budget {SEQ_MAX_PARTICIPANTS})")
    if messages > SEQ_MAX_MESSAGES:
        r.warn(where, f"{messages} messages (budget {SEQ_MAX_MESSAGES}); split happy path and detail")
    if blocks > SEQ_MAX_BLOCKS or max_depth > 1:
        r.warn(where, f"{blocks} alt/opt/loop blocks, nesting depth {max_depth} (budget 1, no nesting)")
    return messages


def check_flowchart(r, where, src, lines):
    if any(k in src for k in ("%%{init", "%%{ init")):
        r.warn(where, "custom %%{init}%% theme breaks GitHub dark mode; use only the tfc classDef")
    for m in re.finditer(r"classDef\s+(\w+)\s+([^\n]+)", src):
        if m.group(1) != "tfc":
            r.warn(where, f"classDef {m.group(1)}: only the 'tfc' class is allowed")
    nodes = {}
    for ln in lines[1:]:
        s = ln.strip()
        if s.startswith(("classDef", "class ", "style ", "linkStyle", "click ")):
            continue
        if s.startswith("subgraph"):
            m = re.match(r'subgraph\s+[\w-]+\s*\["?([^"\]]*)"?\]', s)
            if m:
                check_label(r, where, m.group(1), MAX_CONTAINER_WORDS, MAX_CONTAINER_CHARS)
            continue
        for m in FLOW_NODE.finditer(s):
            nodes[m.group(1)] = (m.group(3).strip(), m.group(2) == "{")
        for m in FLOW_EDGE_LABEL.finditer(s):
            check_label(r, where, next(g for g in m.groups() if g).strip(), MAX_LABEL_WORDS, MAX_LABEL_CHARS)
        if FLOW_COMPACT.search(s):
            r.warn(where, f"compact link label in {s!r}; use the spaced form a -- \"label\" --> b")
        if "<br" in s:
            r.warn(where, "line break in a label; shorten it instead")
    for nid, (label, decision) in nodes.items():
        check_label(r, where, label, MAX_LABEL_WORDS, MAX_LABEL_CHARS, question_ok=decision)
    if len(nodes) > FLOW_MAX_NODES:
        r.warn(where, f"{len(nodes)} nodes (budget {FLOW_MAX_NODES}); split the flowchart")


def render_with_mmdc(r, where, src, mmdc):
    with tempfile.TemporaryDirectory() as tmp:
        inp, out = Path(tmp) / "d.mmd", Path(tmp) / "d.svg"
        inp.write_text(src, encoding="utf-8")
        try:
            p = subprocess.run([mmdc, "-q", "-i", str(inp), "-o", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        except subprocess.TimeoutExpired:
            r.error(where, "mmdc timed out after 120 seconds")
            return
        if p.returncode != 0:
            msg = (p.stderr or p.stdout).strip().splitlines()
            r.error(where, "mmdc failed: " + (msg[0] if msg else f"exit {p.returncode}"))


def check_markdown(r, path, mmdc, drawio_badges):
    try:
        text = read_text(path)
    except (ValueError, OSError) as e:
        r.error(str(path), f"cannot read: {e}")
        return
    seq_counts = []
    for i, m in enumerate(MERMAID_BLOCK.finditer(text), 1):
        line = text[: m.start()].count("\n") + 1
        where = f"{path}:{line} mermaid#{i}"
        # A fence nested in a list item is indented: drop that indent from every line.
        src = "\n".join(ln[len(m.group(1)):] if ln.startswith(m.group(1)) else ln for ln in m.group(3).splitlines()) + "\n"
        n = check_mermaid(r, where, src)
        if n is not None:
            seq_counts.append((where, n))
        if mmdc:
            render_with_mmdc(r, where, src, mmdc)
    # Cross-check: a sequence's message count should match the badges of the figure the doc embeds.
    linked = re.findall(r"\(([^)\s]+?\.drawio)(?:\.svg)?\)", text)
    for ref in linked:
        target = (path.parent / ref).resolve()
        badges = drawio_badges.get(target)
        if badges is None:
            continue
        for where, n in seq_counts:
            if n != badges:
                r.warn(where, f"sequence has {n} numbered messages but {ref} has {badges} badges")


def utf8_output():
    """Windows pipes default to the ANSI code page, which can't print every character a repo
    holds. Write UTF-8 and replace what still can't be encoded, rather than crash."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--tokens", nargs="*", default=[], help="extra files whose hex colours are allowed")
    ap.add_argument("--decompress", metavar="FILE", help="print a compressed .drawio as plain XML and exit")
    a = ap.parse_args()
    utf8_output()

    if a.decompress:
        root = parse_xml(read_text(Path(a.decompress)))
        for d in root.findall("diagram"):
            model, compressed = decode_diagram(d)
            if compressed:
                d.text = None
                d.append(model)
        print(ET.tostring(root, encoding="unicode"))
        return 0
    if not a.paths:
        ap.error("give at least one path")

    r = Report()
    palette = load_palette(a.tokens)
    files = []
    for p in map(Path, a.paths):
        if p.is_dir():
            files += sorted(p.rglob("*.drawio")) + sorted(p.rglob("*.drawio.svg")) + sorted(p.rglob("*.md"))
        elif p.exists():
            files.append(p)
            if not (p.suffix in (".drawio", ".md") or p.name.endswith(".drawio.svg")):
                r.warn(str(p), "not checked: only .drawio, .drawio.svg and .md files are")
        else:
            r.error(str(p), "path does not exist")

    drawio_badges = {}
    for f in files:
        if f.suffix == ".drawio" or f.name.endswith(".drawio.svg"):
            key = f.resolve().with_suffix("") if f.suffix == ".svg" else f.resolve()
            b = check_drawio(r, f, palette)
            drawio_badges[key] = drawio_badges.get(key) or b
    mmdc = shutil.which("mmdc")
    for f in files:
        if f.suffix == ".md":
            check_markdown(r, f, mmdc, drawio_badges)

    print(f"check_diagrams: {r.errors} error(s), {r.warnings} warning(s); "
          f"mermaid syntax {'checked with mmdc' if mmdc else 'NOT checked (mmdc not installed)'}")
    return 1 if r.errors else 0


if __name__ == "__main__":
    sys.exit(main())
