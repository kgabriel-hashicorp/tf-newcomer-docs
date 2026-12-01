#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["gepa[full] @ git+https://github.com/gepa-ai/gepa@8f287de942f41a6d1e0e7e5b2d576247c4bedee9"]
# ///
"""Run the tf-newcomer-docs evals, and optimise the skill against them with GEPA (optimize_anything).

Everything except `optimize` is standard library, so `python3 evals/run_evals.py <command>` works
without uv. `optimize` needs GEPA: run it as `uv run --script evals/run_evals.py optimize ...`.
All model calls go through the `claude` CLI on your Claude Code login, so no API key is needed.

Commands:
  lint                              check the eval files and the current SKILL.md (no model calls)
  trigger [--runs 3]                score the description on trigger-evals.json; writes results/trigger-baseline.json
  task [--only ID ...] [--no-judge] run task evals on the current SKILL.md body; writes results/task-baseline.json
  estimate [--target trigger|body]  show what `optimize` would run and its budget; runs nothing
  optimize --target ... --yes       GEPA: propose and score candidates; writes results/gepa-<target>-best.json
  apply [--target ...] [--dry-run]  show the diff of the best candidate, then write it into SKILL.md

Targets:
  trigger  the candidate is the frontmatter `description`. Score 1 per prompt when the skill is
           invoked, or left alone, as trigger-evals.json expects. Generalization mode (train + val).
  body     the candidate is the SKILL.md body, scored on task-evals.json by evals_lib.evaluate_task.
           Multi-task mode: with 6 tasks there is no separate validation set.

Budget: max_evals defaults to 20 x the selection set (GEPA's 15 to 20 proposals rule), with
stop_at_score 1.0, a cap on reflection spend and a wall-clock stop. A body eval is one full run of
the skill, about 3 to 8 minutes and $1 to $2 (API-equivalent) each, so `optimize --target body`
is long, and the reflection cap doesn't cover the runs: read `estimate` first.

Environment: TFND_EVAL_MODEL (the model that runs the skill and the trigger checks; default the
CLI's own), TFND_REFLECTION_MODEL (reflection and judge).
"""

from __future__ import annotations

import argparse
import difflib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks  # noqa: E402
import evals_lib as e  # noqa: E402

EVALS_PER_SELECTION_EXAMPLE = 20
DEFAULT_MAX_COST = {"trigger": 10.0, "body": 25.0}
DEFAULT_TIMEOUT_MIN = {"trigger": 60, "body": 480}


def lint() -> int:
    problems = []
    problems += [f"SKILL.md description: {p}" for p in e.description_problems(e.description())]
    problems += [f"SKILL.md body: {p}" for p in e.invariant_problems(e.body(), "body")]
    problems += [f"packaging: {p}" for p in e.packaging_problems()]
    triggers = e.load_json("trigger-evals.json")
    yes = sum(t["should_trigger"] for t in triggers)
    if min(yes, len(triggers) - yes) < 8:
        problems.append(f"trigger-evals.json: {yes} should trigger and {len(triggers) - yes} should not; keep at least 8 of each")
    if len({t["query"] for t in triggers}) != len(triggers):
        problems.append("trigger-evals.json: duplicate queries")
    tasks = e.load_json("task-evals.json")
    if len({t["id"] for t in tasks}) != len(tasks):
        problems.append("task-evals.json: duplicate ids")
    for t in tasks:
        where = f"task-evals.json {t.get('id')}"
        if not (e.FIXTURES / t["fixture"]).is_dir():
            problems.append(f"{where}: fixture {t['fixture']} not found")
            continue
        for c in t.get("checks", []):
            name = c["name"] if isinstance(c, dict) else c
            if name not in checks.CHECKS:
                problems.append(f"{where}: unknown check {name}")
        text = "\n".join(f.read_text(errors="replace") for f in (e.FIXTURES / t["fixture"]).rglob("*") if f.is_file())
        for placeholder in t.get("canaries", {}):
            if placeholder not in text:
                problems.append(f"{where}: canary {placeholder} is not in the fixture")
        if "{subject}" not in t["prompt"]:
            problems.append(f"{where}: the prompt doesn't say where the subject is ({{subject}})")
        if not t.get("expected"):
            problems.append(f"{where}: no expected facts for the judge")
    names = [c["name"] for c in e.load_json("competitors.json")]
    if e.SKILL_NAME in names:
        problems.append("competitors.json lists the skill itself")
    for p in problems:
        print("ERROR", p)
    print(f"lint: {len(problems)} problem(s); {len(triggers)} trigger evals, {len(tasks)} task evals, {len(names)} competitors")
    return 1 if problems else 0


def trigger(runs: int, workers: int) -> int:
    desc = e.description()
    res = e.score_triggers(desc, e.load_json("trigger-evals.json"), runs, workers)
    for r in res:
        print(f"{'ok ' if r['correct'] else 'BAD'} want={'T' if r['should_trigger'] else 'F'} rate={r['rate']:.2f}  {r['query'][:100]}")
    acc = sum(r["correct"] for r in res) / len(res)
    print(f"\naccuracy {acc:.0%} ({sum(r['correct'] for r in res)}/{len(res)}), {runs} run(s) per prompt, description {len(desc)} chars, {len(e.competitors())} competitors")
    write("trigger-baseline.json", {"description": desc, "accuracy": acc, "runs": runs, "results": res})
    return 0


def task(only: list[str], judge: bool, workers: int, keep: bool) -> int:
    tasks = [t for t in e.load_json("task-evals.json") if not only or t["id"] in only]
    if not tasks:
        raise SystemExit(f"no task matches {only}")
    lm = e.ClaudeCLI() if judge else None
    body = e.body()

    def one(t):
        start = time.time()
        keep_dir = e.RESULTS / "runs" / t["id"] if keep else None
        try:
            score, info = e.evaluate_task(body, t, lm, keep=keep_dir)
        except e.ModelUnavailable as err:
            return {"id": t["id"], "score": None, "seconds": round(time.time() - start), "unavailable": str(err)}
        return {"score": score, "seconds": round(time.time() - start), **info}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(one, tasks))
    down = [r for r in results if r["score"] is None]
    for r in down:
        print(f" --   {r['id']:22} NOT SCORED: the model was unavailable: {r['unavailable'][:160]}")
    results = [r for r in results if r["score"] is not None]
    if not results:
        print("\nno task was scored; nothing written")
        return 1
    for r in results:
        parts = r.get("scores", {})
        print(f"{r['score']:.2f}  {r['id']:22} checks {parts.get('checks', 0):.2f}  judge {parts.get('judge', float('nan')):.2f}  {r['seconds']}s  ${r.get('run_cost_usd') or 0:.2f}")
        for f in r.get("failed_checks", []):
            print(f"        FAIL {f[:200]}")
        if r.get("run_error"):
            print(f"        RUN ERROR {str(r['run_error'])[:200]}")
    mean = sum(r["score"] for r in results) / len(results)
    print(f"\nmean {mean:.2f} over {len(results)} task(s)")
    name = "task-baseline.json" if not only else "task-" + "-".join(sorted(t["id"] for t in tasks))[:80] + ".json"
    write(name, {"mean": mean, "judge": judge, "results": results, "not_scored": [{"id": r["id"], "why": r["unavailable"]} for r in down]})
    return 1 if down else 0


def write(name: str, data) -> None:
    e.RESULTS.mkdir(parents=True, exist_ok=True)
    (e.RESULTS / name).write_text(json.dumps(data, indent=1))
    print(f"wrote {e.RESULTS / name}")


def plan(target: str, max_evals: int | None) -> dict:
    if target == "trigger":
        train, val = e.split_triggers(e.load_json("trigger-evals.json"))
        seed = e.description()
    else:
        train, val, seed = e.load_json("task-evals.json"), None, e.body()
    selection = val if val is not None else train
    return {"target": target, "mode": "generalization" if val is not None else "multi-task", "train": train, "val": val, "seed": seed,
            "selection_size": len(selection), "max_evals": max_evals or EVALS_PER_SELECTION_EXAMPLE * len(selection)}


def describe(p: dict, max_cost: float, timeout_min: int) -> str:
    unit = "isolated claude -p trigger checks" if p["target"] == "trigger" else "full runs of the skill, each followed by one judge call"
    return "\n".join([
        f"target       {p['target']}  (mode: {p['mode']})",
        f"examples     train {len(p['train'])}, val {len(p['val']) if p['val'] is not None else '-'}",
        f"budget       max_evals {p['max_evals']} = {EVALS_PER_SELECTION_EXAMPLE} x {p['selection_size']} ({unit})",
        f"             about {p['max_evals'] // max(p['selection_size'], 1)} proposals, stop at score 1.0",
        f"stops        reflection spend ${max_cost:.2f} (API-equivalent on a subscription), wall clock {timeout_min} min",
        f"seed         {len(p['seed'])} characters",
        *([f"runs         about 3-8 min and $1-2 (API-equivalent) each in the baseline: roughly {p['max_evals'] * 5 // 2 // 60} h with 2 workers",
           f"             and ${p['max_evals']}-{2 * p['max_evals']} of runs, which the reflection cap above does NOT limit"] if p["target"] == "body" else []),
    ])  # fmt: skip


def optimize(target: str, max_evals: int | None, max_cost: float, timeout_min: int) -> dict:
    from gepa.optimize_anything import OptimizeAnythingConfig, optimize_anything
    from gepa.utils import TimeoutStopCondition

    p = plan(target, max_evals)
    print(describe(p, max_cost, timeout_min), file=sys.stderr)
    cfg = e.config()
    lm = e.ClaudeCLI()
    # A ModelUnavailable raised by an evaluator stops the run (raise_on_exception=True below): a usage
    # limit mid-run would otherwise score every remaining candidate 0 and pick the wrong best.
    if target == "trigger":
        rivals = e.competitors()
        evaluator = lambda c, ex: e.evaluate_trigger(c, ex, rivals)  # noqa: E731
        objective, background, minibatch, workers = cfg["objective"], cfg["background"], 4, 6
    else:
        evaluator = lambda c, ex: e.evaluate_task(c, ex, lm)  # noqa: E731
        objective, background, minibatch, workers = cfg["body_objective"], cfg["body_background"], 2, 2
    rules = "; ".join(i["message"] for i in cfg["invariants"] if i["scope"] == ("description" if target == "trigger" else "body"))
    result = optimize_anything(
        p["seed"],
        evaluator=evaluator,
        dataset=p["train"],
        valset=p["val"],
        objective=objective,
        background=f"{background} Hard rules, checked before every run (a candidate that breaks one scores 0): {rules}.",
        config=OptimizeAnythingConfig(
            engine="gepa",
            name=f"{e.SKILL_NAME}-{target}",
            max_evals=p["max_evals"],
            max_token_cost=max_cost,
            stop_at_score=1.0,
            max_concurrency=workers,
            run_dir=str(e.RESULTS / f"gepa-{target}-run"),
            output_dir=str(e.RESULTS / f"gepa-{target}-out"),
            engine_config={
                "reflection": {"reflection_lm": lm, "reflection_minibatch_size": minibatch},
                "engine": {"seed": 0, "max_workers": workers, "raise_on_exception": True},
                "stop_callbacks": [TimeoutStopCondition(timeout_min * 60)],
            },
        ),
    )
    best = result.best_candidate if isinstance(result.best_candidate, str) else json.dumps(result.best_candidate)
    summary = {"target": target, "seed": p["seed"], "best": best, "best_score": getattr(result, "best_score", None),
               "candidates": len(getattr(result, "candidates", []) or []), "changed": best != p["seed"],
               "reflection_cost_usd": lm.total_cost}
    write(f"gepa-{target}-best.json", summary)
    if summary["candidates"] <= 2:
        print("WARNING: the run proposed almost nothing. The budget was too low, or the seed already scores 1.0 on the training set.", file=sys.stderr)
    return {k: v for k, v in summary.items() if k not in ("seed", "best")}


def apply(target: str, dry_run: bool) -> None:
    path = e.RESULTS / f"gepa-{target}-best.json"
    if not path.exists():
        raise SystemExit(f"no GEPA result at {path}; run `optimize --target {target} --yes` first")
    best = json.loads(path.read_text())["best"]
    old = e.skill_text()
    if target == "trigger":
        if problems := e.description_problems(best):
            raise SystemExit("refusing to apply: " + "; ".join(problems))
        new = e.with_description(old, best)
    else:
        if problems := e.invariant_problems(best, "body"):
            raise SystemExit("refusing to apply: " + "; ".join(problems))
        new = e.with_body(old, best)
    if new == old:
        print("no change: the best candidate is the current SKILL.md")
        return
    sys.stdout.writelines(difflib.unified_diff(old.splitlines(True), new.splitlines(True), "SKILL.md (current)", "SKILL.md (GEPA best)"))
    if not dry_run:
        (e.SKILL_DIR / "SKILL.md").write_text(new)
        print(f"\nwrote {e.SKILL_DIR / 'SKILL.md'}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("lint")
    s = sub.add_parser("trigger")
    s.add_argument("--runs", type=int, default=3)
    s.add_argument("--workers", type=int, default=6)
    s = sub.add_parser("task")
    s.add_argument("--only", nargs="*", default=[], help="task ids to run (default: all)")
    s.add_argument("--no-judge", action="store_true", help="deterministic checks only")
    s.add_argument("--workers", type=int, default=2)
    s.add_argument("--keep", action="store_true", help="keep each run's project under results/runs/<id>")
    for name in ("estimate", "optimize", "apply"):
        s = sub.add_parser(name)
        s.add_argument("--target", choices=("trigger", "body"), default="trigger")
        if name != "apply":
            s.add_argument("--max-evals", type=int)
            s.add_argument("--max-cost", type=float)
            s.add_argument("--timeout-min", type=int)
        if name == "optimize":
            s.add_argument("--yes", action="store_true", help="confirm the budget `estimate` shows")
        if name == "apply":
            s.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "lint":
        return lint()
    if a.cmd == "trigger":
        return trigger(a.runs, a.workers)
    if a.cmd == "task":
        return task(a.only, not a.no_judge, a.workers, a.keep)
    if a.cmd == "apply":
        apply(a.target, a.dry_run)
        return 0
    cost = a.max_cost or DEFAULT_MAX_COST[a.target]
    timeout = a.timeout_min or DEFAULT_TIMEOUT_MIN[a.target]
    if a.cmd == "estimate" or not a.yes:
        print(describe(plan(a.target, a.max_evals), cost, timeout))
        if a.cmd == "optimize":
            raise SystemExit("\nnot started: confirm this budget, then re-run with --yes")
        return 0
    print(json.dumps(optimize(a.target, a.max_evals, cost, timeout), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
