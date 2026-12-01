# tf-newcomer-docs

A Claude skill that writes documentation for readers new to a Terraform module or to a Terraform workflow that spans systems (for example, HCP Terraform + Vault JWT auth + the AWS secrets engine). It produces a GitHub README or a markdown page with draw.io figures (and Mermaid sequence diagrams for workflows) that use the same names and step numbers as the prose.

## Install

Link this folder into your skills directory once:

```shell
ln -s "$PWD" ~/.claude/skills/tf-newcomer-docs
```

## Usage

Start Claude Code in the Terraform repo you want documented and ask in plain words. Claude picks the skill up on its own, so there's no slash command. For example:

- "Write a newcomer README for this module."
- "Document how our TFC workspaces get AWS creds from Vault, with diagrams."

What happens next:

| Step | What the skill does | Your part |
|---|---|---|
| Read the repo | Lists every variable, output, provider and resource, and notes which file each fact came from. Flags unused inputs, any credentials or state files in the repo, and existing docs | Nothing |
| Interview | Sends one message with only the questions the code can't answer, each with a suggested answer: who the reader is, how Terraform authenticates, what to do with existing docs, how to tell it worked, where to put the doc | Answer them, or reply "defaults are fine" |
| Write | Writes the doc and its figures, then validates every HCL block with Terraform and runs `scripts/check_diagrams.py` and `checklist.md` | Nothing |
| Deliver | Lists the files written, what the diagrams simplify or leave out, the defaults it picked, and any facts it couldn't confirm | Review |

Give more context up front to shorten the interview, for example: "Write a README for this module. The reader has never used Terraform." For details that stay the same across runs (audience, team names, links, style changes), copy `CONTEXT.example.md` to `CONTEXT.md` in the target repo.

### What you get

- **For a module:** a short `README.md` covering what it does and its gotchas, then a draw.io inputs → resources → outputs figure, What it creates, Usage, inputs with no effect yet (if any), and Requirements, Inputs and Outputs tables. If the reader has never run Terraform, it also gets a Terraform primer, a step-by-step quickstart and troubleshooting.
- **For a workflow:** `docs/<workflow>.md`, with a Mermaid sequence diagram and a draw.io architecture figure in `docs/diagrams/`, both numbered to match the doc's steps. When the workflow is built by several repos, name them all in the request ("…from `vault-config/admin`, `vault-config/na/secrets-engines` and `aws-creds`"). The doc then shows where each piece lives and the setup order, and the figure shows who sets up what.
- **Figures as `.drawio.svg`:** one file that GitHub displays and that reopens in draw.io for editing. This needs the draw.io desktop app. Without it you get a `.drawio` file and a link, and the delivery note says the export was skipped.

If you edit a figure by hand, that file becomes the source of truth. The skill asks before regenerating it.

## What's inside

| Path | Purpose |
|---|---|
| `SKILL.md` | The workflow Claude follows |
| `templates/` | Module and workflow doc skeletons |
| `diagrams/` | Style tokens (HVD palette), Mermaid and draw.io patterns |
| `interview-questions.md` | What to ask the author, with defaults |
| `checklist.md` | Pre-delivery checks |
| `scripts/module_inventory.py` | Module inventory: reads the module with `terraform-docs`, then adds unused inputs, example callers, secret candidates, short-type reference tables and figure group counts |
| `scripts/workflow_inventory.py` | Workflow inventory across roots and repos: what each root creates and its repo URL, plus duplicates, names nothing defines, and root credentials Terraform sets |
| `scripts/check_diagrams.py` | Validator for `.drawio` and `.drawio.svg` files and Mermaid blocks (Python 3, stdlib only) |
| `examples/` | Two worked module figures (small and large), a TFC → Vault → AWS figure with its matching step list, a two-apply workflow where one component talks to many systems and people do steps by hand, and an overview figure that adds who sets each piece up |
| `STYLE_PREFERENCES.md` | House rules for voice, structure, code blocks, tables and diagrams. A project's own copy overrides it |
| `CONTEXT.example.md` | The shape of an optional `CONTEXT.md` with client names, audience, links and style overrides |
| `tests/` | Regression tests for both inventory scripts and the checker's label rules (`python3 tests/test_module_inventory.py`, `python3 tests/test_workflow_inventory.py`, `python3 tests/test_check_diagrams.py`) |

## Required tools

- Python 3.9 or later. The scripts use only the standard library.
- [terraform-docs](https://terraform-docs.io) (`brew install terraform-docs`). `scripts/module_inventory.py` reads modules through it.
- Terraform, to validate the HCL in generated docs.

## Optional tools

- `mmdc` (`npm i -g @mermaid-js/mermaid-cli`) lets the checker validate Mermaid syntax.
- draw.io desktop (`brew install --cask drawio`) gives the skill the `drawio` command, which exports figures to editable `.drawio.svg` files that GitHub displays. Without it, docs link to the `.drawio` file instead of showing the figure.

## Credits

The diagram style, palette and badge conventions follow the `hvd-diagram` skill's HVD figure style. Diagram budgets, Mermaid quirks and the fidelity ledger draw on [diagram-design](https://github.com/cathrynlavery/diagram-design). The layout and spacing rules draw on [OpenDiagram](https://github.com/Itz-Agasta/OpenDiagram).
