**1. Title and purpose header**

````markdown
# CLAUDE.md: tf-newcomer-docs skill

## Purpose
Build a reusable, customer-agnostic Claude skill named `tf-newcomer-docs` that generates documentation for readers new to a module or workflow:
1. Terraform modules (e.g. EC2 module, ROSA module)
2. Terraform workflows that span systems (e.g. AWS Secrets Engine with TFC + Vault OAuth/JWT auth)

The output is a GitHub README plus markdown files, with Mermaid and draw.io diagrams. The doc and its diagrams work as one artifact so a newcomer understands the flow.
````

**2. Target layout**

````markdown
## Target layout
```
tf-newcomer-docs/
  .claude-plugin/        (plugin.json and marketplace.json: installs the repo as a one-skill plugin)
  LICENSE                (MPL-2.0)
  .gitattributes         (export-ignore: what `git archive` leaves out of the claude.ai zip)
  docs/images/           (example figures exported for the repo README; not part of the skill)
  SKILL.md               (frontmatter name: tf-newcomer-docs)
  templates/
    module.md
    workflow.md
  diagrams/
    style-tokens.md
    mermaid-patterns.md
    drawio-patterns.md
  STYLE_PREFERENCES.md
  interview-questions.md
  checklist.md
  CONTEXT.example.md     (optional domain/client info; skill never assumes it exists)
  README.md              (what the skill is and how to install it)
  TESTING.md             (test subjects, runs and findings)
  scripts/
    check_diagrams.py    (stdlib-only validator for .drawio files and Mermaid blocks)
    module_inventory.py  (module inventory through terraform-docs)
    workflow_inventory.py (workflow inventory across roots and repos)
  examples/
    module-io.drawio     (worked module figure, small)
    module-io-large.drawio (worked module figure: grouped inputs, +N more, several resources)
    tfc-vault-aws.drawio (worked figure; also the checker's known-good fixture)
    tfc-vault-aws.md     (matching step list + Mermaid sequence)
    overview-setup-run.drawio (overview: setup row by owner + badged run row)
    hub-two-applies.drawio (workflow figure: a hub with many connectors, rows in step order)
    hub-two-applies.md   (matching step list + Mermaid sequence, with manual steps)
  tests/
    test_module_inventory.py (regression test for scripts/module_inventory.py)
    fixture-module/      (small module the test reads, with an injecting .terraform-docs.yml and an example)
    fixture-module-sibling/ (a sibling module the fixture's example calls)
    test_workflow_inventory.py (regression test for scripts/workflow_inventory.py)
    fixture-workflow/    (two small repos the test reads)
    test_check_diagrams.py (label rules the examples don't exercise)
    test_evals.py        (the eval harness, with fake runs and no model calls)
    test_windows_output.py (each script survives a non-UTF-8 stdout, as on Windows)
  evals/                 (not installed with the skill; see evals/README.md)
    trigger-evals.json   (prompts that should and shouldn't invoke the skill)
    competitors.json     (rival skills shown beside it in trigger evals)
    task-evals.json      (6 tasks: fixture, request, expected facts, checks)
    eval-config.json     (GEPA objective, invariants a candidate must keep, tools a run may use)
    fixtures/            (small Terraform subjects the tasks run on; secrets are placeholders)
    evals_lib.py         (trigger harness, task runner, judge, GEPA evaluators)
    checks.py            (deterministic checks on what a run wrote)
    run_evals.py         (lint, trigger, task, estimate, optimize, apply)
```

Diagram style: HVD palette (from the hvd-diagram skill) is the default. `diagrams/style-tokens.md` is the single source of truth; the checker reads its hex values. Keep `python3 scripts/check_diagrams.py examples diagrams` at 0 errors, 0 warnings, and every `tests/test_*.py` passing. After changing SKILL.md, run `python3 evals/run_evals.py lint`: it fails if a rule the evals protect (an invariant in `evals/eval-config.json`) was dropped.

Releasing: bump `version` in `.claude-plugin/plugin.json` on every change users should get, or plugin installs keep the old copy. Run `claude plugin validate .` before pushing. SKILL.md frontmatter stays within the keys a claude.ai upload accepts (`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`), and `description` stays under 1,024 characters. Scripts are called as `"${CLAUDE_SKILL_DIR}"/scripts/...`, never by a relative path. A new file or folder that only serves development gets an `export-ignore` line in `.gitattributes`.

Naming rules:
- Folder name and the `name:` field in SKILL.md must match exactly: `tf-newcomer-docs`.
- Lowercase with hyphens only.
- If you add sibling skills later, keep the `tf-` prefix (e.g. `tf-diagram-style`).
````

**3. SKILL.md frontmatter starter**

This is the part that decides when the skill triggers, so it's worth getting right early.

````markdown
---
name: tf-newcomer-docs
description: Generates first-time-user documentation and diagrams for Terraform modules and cross-system Terraform workflows (e.g. TFC + Vault + AWS). Use when asked to write onboarding docs, a README, a quickstart, or architecture/sequence diagrams for someone new to a module or workflow. Reads the repo, interviews the author, and produces markdown with Mermaid and draw.io diagrams.
---
````
