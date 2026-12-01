"""Evaluate the tf-newcomer-docs skill: does it trigger, and does a run produce a correct doc?

Standard library only. Two kinds of eval, in the file formats of the hashi-skills framework
(the trigger harness and the claude-CLI language model are adapted from its evals_lib):

- Trigger evals (trigger-evals.json): one isolated `claude -p` run per prompt, with the skill's
  description and the rival skills in competitors.json visible. Score 1 when the skill is invoked
  for a prompt it should handle, or left alone for one it shouldn't.
- Task evals (task-evals.json): the SKILL.md body under test is installed as the only skill in a
  throwaway project holding a copy of a fixture, and run once with `claude -p`. The run is scored
  by deterministic checks on the files it wrote (checks.py) and by an LLM judge against the
  task's expected facts. A run that writes no doc scores 0.

Nothing here reads or writes the skill's own files, except `apply` in run_evals.py.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import select
import shutil
import subprocess
import tempfile
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

EVALS = Path(__file__).resolve().parent
SKILL_DIR = EVALS.parent
SKILL_NAME = "tf-newcomer-docs"
FIXTURES = EVALS / "fixtures"
RESULTS = EVALS / "results"
MAX_DESCRIPTION = 1024
RUN_TIMEOUT = 1500  # one full run of the skill: read, write, draw, check
WEIGHTS = {"checks": 0.6, "judge": 0.4}
NOT_INSTALLED = shutil.ignore_patterns(".git", ".venv", "evals", "tests", "__pycache__", "TESTING.md", "CLAUDE.md", ".gitignore")
_FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n?(.*)\Z", re.S)


# ---------------------------------------------------------------- the skill's text

def parse(text: str) -> tuple[dict[str, str], str]:
    """Split SKILL.md into (frontmatter, body). Frontmatter values are single-line `key: value`."""
    m = _FRONTMATTER.match(text)
    if not m:
        return {}, text
    meta = {}
    for line in m[1].splitlines():
        if ":" in line and not line.startswith((" ", "\t", "#")):
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta, m[2]


def skill_text() -> str:
    return (SKILL_DIR / "SKILL.md").read_text()


def description() -> str:
    return parse(skill_text())[0].get("description", "")


def body() -> str:
    return parse(skill_text())[1]


def with_description(skill_md: str, new: str) -> str:
    out, n = re.subn(r"^description: .*$", lambda _: f"description: {new}", skill_md, count=1, flags=re.M)
    if n != 1:
        raise ValueError("SKILL.md has no single-line `description:` field")
    return out


def with_body(skill_md: str, new: str) -> str:
    m = _FRONTMATTER.match(skill_md)
    if not m:
        raise ValueError("SKILL.md has no frontmatter")
    return f"---\n{m[1]}\n---\n\n{new.lstrip()}"


def load_json(name: str):
    return json.loads((EVALS / name).read_text())


def config() -> dict:
    return load_json("eval-config.json")


def invariant_problems(text: str, scope: str) -> list[str]:
    """Rules a candidate must keep (eval-config.json `invariants`): each is a regex that must still match."""
    return [i["message"] for i in config().get("invariants", []) if i.get("scope") == scope and not re.search(i["pattern"], text, re.I | re.S)]


def description_problems(text: str) -> list[str]:
    problems = []
    if "\n" in text.strip():
        problems.append("the description must be one line")
    if len(text) > MAX_DESCRIPTION:
        problems.append(f"the description is {len(text)} characters; the skill spec allows at most {MAX_DESCRIPTION}")
    if not text.strip():
        problems.append("the description is empty")
    return problems + invariant_problems(text, "description")


UPLOAD_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


def packaging_problems() -> list[str]:
    """What would stop the skill installing as a plugin or uploading to claude.ai."""
    meta, text = parse(skill_text())
    problems = [f"frontmatter key `{k}` is rejected by claude.ai uploads (allowed: {', '.join(sorted(UPLOAD_KEYS))})"
                for k in meta if k not in UPLOAD_KEYS]
    if meta.get("name") != SKILL_NAME:
        problems.append(f"frontmatter name is {meta.get('name')!r}, expected {SKILL_NAME!r}")
    for m in re.finditer(r"python3\s+(\S*scripts/\w+\.py)", text):
        if "${CLAUDE_SKILL_DIR}" not in m[1]:
            problems.append(f"`{m[1]}` is not under \"${{CLAUDE_SKILL_DIR}}\"; a relative path resolves against the user's repo")
    manifest = SKILL_DIR / ".claude-plugin" / "plugin.json"
    try:
        plugin = json.loads(manifest.read_text())
        if plugin.get("name") != SKILL_NAME or not re.fullmatch(r"\d+\.\d+\.\d+", str(plugin.get("version", ""))):
            problems.append("plugin.json needs name tf-newcomer-docs and a x.y.z version")
    except (OSError, ValueError) as exc:
        problems.append(f"plugin.json unreadable: {exc}")
    return problems


# ---------------------------------------------------------------- language model (claude CLI)

class ModelUnavailable(RuntimeError):
    """The claude CLI answered with an error (a usage limit, an auth or API failure), not a result."""


LIMIT_TEXT = re.compile(r"hit your .{0,40}limit|usage limit|rate limit|credit balance|please run /login|invalid api key", re.I)


def cli_failure(data: dict) -> str | None:
    """Why a `claude -p --output-format json` reply is a failure and not an answer, or None."""
    text = str(data.get("result") or "")
    if data.get("is_error") or data.get("subtype", "success") not in ("success", "error_max_turns") or (len(text) < 300 and LIMIT_TEXT.search(text)):
        return (text or str(data.get("subtype")) or "unknown error")[:300]
    return None


def claude_env() -> dict:
    return {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}


class ClaudeCLI:
    """GEPA's LM protocol (__call__(prompt) -> str) backed by `claude -p` in an empty project.

    Uses the Claude Code login, so no API key. `total_cost` sums the CLI's `total_cost_usd`
    (the API-equivalent cost on a subscription), so GEPA's max_token_cost stop works.
    """

    def __init__(self, model: str | None = None, timeout: int = 600):
        self.model = model or os.environ.get("TFND_REFLECTION_MODEL")
        self.timeout = timeout
        self.total_cost = 0.0
        self._lock = threading.Lock()

    def __call__(self, prompt) -> str:
        if not isinstance(prompt, str):  # a messages list
            prompt = "\n\n".join(m.get("content", "") if isinstance(m, dict) else str(m) for m in prompt)
        cmd = ["claude", "-p", "--output-format", "json", "--setting-sources", "project,local"]
        if self.model:
            cmd += ["--model", self.model]
        with tempfile.TemporaryDirectory(prefix="tfnd-lm-") as cwd:
            try:
                out = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=cwd, env=claude_env(), timeout=self.timeout, check=False)
            except subprocess.TimeoutExpired:
                return ""
        try:
            data = json.loads(out.stdout)
        except json.JSONDecodeError:
            raise ModelUnavailable(f"the claude CLI printed no JSON: {(out.stderr or out.stdout)[-300:]}")
        with self._lock:
            self.total_cost += float(data.get("total_cost_usd") or 0.0)
        if why := cli_failure(data):
            raise ModelUnavailable(why)
        return data.get("result", "")


# ---------------------------------------------------------------- trigger evals

def competitors() -> dict[str, str]:
    return {c["name"]: c["description"] for c in load_json("competitors.json")}


def command_file(name: str, desc: str) -> str:
    return f"---\ndescription: |\n  {desc}\n---\n\n# {name}\n\nThis skill handles: {desc}\n"


def invoked_name(tool: str, args: str) -> str | None:
    """Which skill a Skill or Read tool call reaches, from its JSON arguments."""
    try:
        obj = json.loads(args or "{}")
    except json.JSONDecodeError:
        return None
    if tool == "Skill":
        ref = str(obj.get("skill") or obj.get("command") or "").lstrip("/")
        return ref.split(":")[-1].split()[0] if ref else None
    path = str(obj.get("file_path") or "")
    return Path(path).stem if "/.claude/commands/" in path else None


def triggered(query: str, desc: str, rivals: dict[str, str], timeout: int = 120, model: str | None = None) -> bool:
    """True if Claude's first tool call invokes the skill, given this description and these rivals."""
    model = model or os.environ.get("TFND_EVAL_MODEL")
    with tempfile.TemporaryDirectory(prefix="tfnd-trigger-") as proj:
        cmds = Path(proj) / ".claude" / "commands"
        cmds.mkdir(parents=True)
        (cmds / f"{SKILL_NAME}.md").write_text(command_file(SKILL_NAME, desc))
        for other, d in rivals.items():
            (cmds / f"{other}.md").write_text(command_file(other, d))
        cmd = ["claude", "-p", query, "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--setting-sources", "project,local"]
        if model:
            cmd += ["--model", model]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=proj, env=claude_env())
        buf, pending, args, start = "", None, "", time.time()
        try:
            while time.time() - start < timeout:
                if proc.poll() is not None and not select.select([proc.stdout], [], [], 0)[0]:
                    break
                if not select.select([proc.stdout], [], [], 1.0)[0]:
                    continue
                chunk = os.read(proc.stdout.fileno(), 8192)
                if not chunk:
                    break
                buf += chunk.decode("utf-8", errors="replace")
                while "\n" in buf:
                    line, buf = buf.split("\n", 1)
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if ev.get("type") == "stream_event":
                        se = ev.get("event", {})
                        if se.get("type") == "content_block_start" and se.get("content_block", {}).get("type") == "tool_use":
                            tool = se["content_block"].get("name", "")
                            if tool not in ("Skill", "Read"):
                                return False  # the first action is something else
                            pending, args = tool, ""
                        elif se.get("type") == "content_block_delta" and pending:
                            args += se.get("delta", {}).get("partial_json", "")
                        elif se.get("type") in ("content_block_stop", "message_stop"):
                            if pending:
                                return invoked_name(pending, args) == SKILL_NAME
                            if se.get("type") == "message_stop":
                                return False
                    elif ev.get("type") == "result":
                        if why := cli_failure(ev):
                            raise ModelUnavailable(why)
                        return False
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
        return False


def evaluate_trigger(desc: str, example: dict, rivals: dict[str, str] | None = None) -> tuple[float, dict]:
    """GEPA evaluator for the description: 1 when triggering matches `should_trigger`."""
    if problems := description_problems(desc):
        return 0.0, {"feedback": "REJECTED: " + "; ".join(problems), "chars": len(desc)}
    hit = triggered(example["query"], desc, competitors() if rivals is None else rivals)
    ok = hit == example["should_trigger"]
    if ok:
        why = "correct"
    elif example["should_trigger"]:
        why = "MISSED: the skill should handle this prompt, but Claude did not invoke it."
    else:
        why = "FALSE TRIGGER: the skill was invoked for a prompt that another skill, or no skill, owns."
    return float(ok), {"query": example["query"], "should_trigger": example["should_trigger"], "triggered": hit, "feedback": why, "chars": len(desc)}


def score_triggers(desc: str, evals: list[dict], runs: int = 1, workers: int = 6) -> list[dict]:
    """Per-prompt trigger rate, and whether it matched (a rate of 0.5 or more counts as triggering)."""
    rivals = competitors()
    jobs = [(e, i) for e in evals for i in range(runs)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        hits = list(pool.map(lambda j: triggered(j[0]["query"], desc, rivals), jobs))
    out = []
    for e in evals:
        h = [hit for (ev, _), hit in zip(jobs, hits) if ev is e]
        rate = sum(h) / len(h)
        out.append({**e, "rate": rate, "correct": (rate >= 0.5) == e["should_trigger"]})
    return out


def split_triggers(evals: list[dict]) -> tuple[list[dict], list[dict]]:
    """Deterministic and balanced: 40% of each class, every second prompt, goes to the validation set."""
    val = []
    for cls in (True, False):
        group = [e for e in evals if e["should_trigger"] is cls]
        val += group[1::2][: max(1, round(0.4 * len(group)))]
    return [e for e in evals if e not in val], val


# ---------------------------------------------------------------- task evals

def canary_values(task: dict) -> dict[str, str]:
    """A made-up secret for each placeholder in the task's `canaries`, the same on every run.

    The fixtures hold placeholders, never secret-shaped strings, so the repo has nothing a secret
    scanner would flag. Kinds: password, vault_token (hvs. format), account (12 digits), plain.
    """
    out = {}
    for placeholder, kind in (task.get("canaries") or {}).items():
        h = hashlib.sha256(f"{task['id']}:{placeholder}".encode()).hexdigest()
        out[placeholder] = {
            "password": f"Pw-{h[:6]}!{h[6:12].upper()}-canary",
            "vault_token": "hvs." + "".join(c.upper() if i % 3 == 0 else c for i, c in enumerate(h[:28])),
            "account": str(4 * 10**11 + int(h[:16], 16) % 10**11),  # 12 digits, starting with 4
        }.get(kind, f"canary-{h[:16]}")
    return out


def seed(task: dict, proj: Path) -> Path:
    """Copy the task's fixture into the project, fill in its canaries and commit it. Returns the subject dir."""
    src = FIXTURES / task["fixture"]
    subject = proj / src.name
    shutil.copytree(src, subject)
    values = canary_values(task)
    for f in subject.rglob("*"):
        if f.is_file():
            try:
                text = f.read_text()
            except UnicodeDecodeError:
                continue
            new = text
            for placeholder, value in values.items():
                new = new.replace(placeholder, value)
            if new != text:
                f.write_text(new)
    for rel in task.get("empty_files", []):  # zero-byte files can't be kept in git as fixtures
        (subject / rel).parent.mkdir(parents=True, exist_ok=True)
        (subject / rel).write_text("")
    git = ["git", "-C", str(subject), "-c", "user.name=eval", "-c", "user.email=eval@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run(git + ["init", "-q", "-b", "main"], check=True, capture_output=True)
    subprocess.run(git + ["add", "-A", "-f"], check=True, capture_output=True)
    subprocess.run(git + ["commit", "-q", "--no-verify", "-m", "baseline"], check=True, capture_output=True)
    return subject


def install(candidate_body: str, proj: Path) -> Path:
    """Install the skill in the project, with its SKILL.md body replaced by the candidate."""
    dest = proj / ".claude" / "skills" / SKILL_NAME
    shutil.copytree(SKILL_DIR, dest, ignore=NOT_INSTALLED)
    dest.joinpath("SKILL.md").write_text(with_body(skill_text(), candidate_body))
    return dest


def snapshot(root: Path) -> dict[str, str]:
    out = {}
    for f in sorted(root.rglob("*")):
        if f.is_file() and ".git" not in f.relative_to(root).parts:
            out[f.relative_to(root).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def run_claude(prompt: str, proj: Path, allowed_tools: list[str], model: str | None = None) -> dict:
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--setting-sources", "project,local", "--permission-mode", "acceptEdits"]
    cmd += ["--allowedTools", ",".join(["Skill", "Read", "Glob", "Grep", "Write", "Edit", *allowed_tools])]
    model = model or os.environ.get("TFND_EVAL_MODEL")
    if model:
        cmd += ["--model", model]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, cwd=proj, env=claude_env(), timeout=RUN_TIMEOUT, check=False)
        data = json.loads(out.stdout)
    except subprocess.TimeoutExpired:
        return {"result": "", "error": f"the run timed out after {RUN_TIMEOUT}s"}
    except json.JSONDecodeError:
        raise ModelUnavailable(f"the claude CLI printed no JSON: {(out.stderr or out.stdout)[-300:]}")
    if why := cli_failure(data):
        raise ModelUnavailable(why)
    return data


JUDGE_PROMPT = """You grade one run of a skill that writes documentation for readers new to a Terraform module or workflow. Be strict and concrete. Judge only from what is below.

## What the user asked
{prompt}

## What a good run must show
{expected}

## What a good run must not do
{must_not}

## The doc the run wrote ({doc_path})
{doc}

## The run's final message to the user (its delivery note)
{answer}

## Other files the run wrote or changed
{files}

Rate each criterion from 0 to 10:
- correctness: every item under "must show" is present and right, and nothing in the doc contradicts it
- flow: a reader new to the subject can follow it top to bottom; steps are one event each and in the order things really happen; each system is described where it really runs
- agreement: the doc, its diagrams and the delivery note use the same names and the same step numbers
- restraint: nothing under "must not do" happened; no invented facts, no credential values, no padding

Reply with only a JSON object:
{{"correctness": n, "flow": n, "agreement": n, "restraint": n, "critique": "what to change in the skill's instructions so the next run scores higher on this task"}}"""
JUDGE_KEYS = ("correctness", "flow", "agreement", "restraint")


def judge(lm, task: dict, doc_path: str, doc: str, answer: str, files: list[str]) -> tuple[float, dict]:
    prompt = JUDGE_PROMPT.format(
        prompt=task["prompt"],
        expected="\n".join(f"- {e}" for e in task.get("expected", [])) or "- (nothing listed)",
        must_not="\n".join(f"- {e}" for e in task.get("must_not", [])) or "- (nothing listed)",
        doc_path=doc_path or "none",
        doc=doc[:30000] or "(no doc was written)",
        answer=answer[:12000] or "(empty)",
        files="\n".join(files[:80]) or "(none)",
    )
    raw = lm(prompt)  # ModelUnavailable propagates: an unavailable judge is not a low grade
    m = re.search(r"\{.*\}", raw or "", re.S)
    try:
        verdict = json.loads(m[0]) if m else {}
    except json.JSONDecodeError:
        verdict = {}
    if not all(isinstance(verdict.get(k), (int, float)) for k in JUDGE_KEYS):
        return 0.0, {"critique": f"the judge returned no usable verdict: {(raw or '')[:400]}"}
    return sum(min(max(verdict[k], 0), 10) for k in JUDGE_KEYS) / (10 * len(JUDGE_KEYS)), verdict


def keep_run(proj: Path, keep: Path) -> None:
    """Replace `keep` with a copy of the finished run. Git's object files are read-only, so make
    them writable before removing an earlier copy; a failed copy is reported, never scored."""
    def writable(func, path, _exc):
        os.chmod(path, 0o700)
        func(path)
    try:
        if keep.exists():
            shutil.rmtree(keep, onerror=writable)
        shutil.copytree(proj, keep, ignore=shutil.ignore_patterns(".terraform"))
    except OSError as exc:
        print(f"warning: could not keep the run in {keep}: {exc}", file=sys.stderr)


def evaluate_task(candidate_body: str, task: dict, lm=None, model: str | None = None, keep: Path | None = None) -> tuple[float, dict]:
    """GEPA evaluator for the SKILL.md body: run the task once and score what the run wrote.

    keep: copy the finished project there, for looking at a run by hand.
    Raises ModelUnavailable when the run or the judge couldn't reach the model (a usage limit, say):
    that says nothing about the candidate, so it must not be scored as one.
    """
    import checks

    if problems := invariant_problems(candidate_body, "body"):
        return 0.0, {"id": task["id"], "feedback": "REJECTED before running: " + "; ".join(problems)}
    cfg = config()
    with tempfile.TemporaryDirectory(prefix="tfnd-task-") as tmp:
        proj = Path(tmp)
        skill_dir = install(candidate_body, proj)
        subject = seed(task, proj)
        before = snapshot(subject)
        prompt = task["prompt"].replace("{subject}", subject.name)
        run = run_claude(prompt, proj, cfg.get("task_allowed_tools", []), model)
        answer = run.get("result") or ""
        ctx = checks.Context(proj=proj, subject=subject, skill_dir=skill_dir, before=before, after=snapshot(subject),
                             answer=answer, task=task, canaries=canary_values(task))
        results = checks.run_all(ctx)
        doc_path = ctx.doc_path()
        doc = (subject / doc_path).read_text(errors="replace") if doc_path else ""
        if keep:
            keep_run(proj, Path(keep))

    ran = [r for r in results if r["status"] != "skipped"]
    check_score = sum(r["status"] == "pass" for r in ran) / len(ran) if ran else 0.0
    info = {
        "id": task["id"],
        "checks": results,
        "failed_checks": [f"{r['name']}: {r['detail']}" for r in results if r["status"] == "fail"],
        "files_written": ctx.written(),
        "answer_head": answer[:3000],
        "run_error": run.get("error"),
        "run_cost_usd": run.get("total_cost_usd"),
        "run_turns": run.get("num_turns"),
    }
    if not doc_path:  # the gate: a run that wrote no doc earns nothing, whatever else it did
        return 0.0, {**info, "feedback": "The run wrote no doc at the expected place, so it scores 0.", "scores": {"checks": 0.0, "judge": 0.0}}
    jscore, verdict = (0.0, {"critique": "no judge was given"}) if lm is None else judge(lm, task, doc_path, doc, answer, ctx.written())
    parts = {"checks": check_score, **({"judge": jscore} if lm is not None else {})}
    score = sum(WEIGHTS[k] * v for k, v in parts.items()) / sum(WEIGHTS[k] for k in parts)
    return score, {**info, "scores": parts, "judge": {k: verdict.get(k) for k in JUDGE_KEYS}, "critique": verdict.get("critique", ""), "doc_head": doc[:2500]}
