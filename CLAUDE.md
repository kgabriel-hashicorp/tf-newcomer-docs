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
```

Diagram style: HVD palette (from the hvd-diagram skill) is the default. `diagrams/style-tokens.md` is the single source of truth; the checker reads its hex values. Keep `python3 scripts/check_diagrams.py examples diagrams` at 0 errors, 0 warnings, and every `tests/test_*.py` passing.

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
