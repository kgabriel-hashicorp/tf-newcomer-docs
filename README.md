# tf-newcomer-docs

A Claude skill that writes first-time-user documentation for Terraform modules and for Terraform workflows that span systems (for example, HCP Terraform + Vault JWT auth + the AWS secrets engine). It produces a GitHub README or a markdown page plus Mermaid and draw.io diagrams that share one numbered step list, so the prose and the figures stay in step.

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
| Read the repo | Lists every variable, output, provider and resource, and notes which file each fact came from | Nothing |
| Interview | Sends one message with only the questions the code can't answer, each with a suggested answer: who the reader is, laptop CLI or HCP Terraform, how to tell it worked, where to put the doc | Answer them, or reply "defaults are fine" |
| Write | Writes the doc, the Mermaid diagrams inside it and a `.drawio` figure, then runs `scripts/check_diagrams.py` and `checklist.md` | Nothing |
| Deliver | Lists the files written, what the diagrams simplify or leave out, the defaults it picked, and any facts it couldn't confirm | Review |

Give more context up front to shorten the interview, for example: "Write a README for this module. The reader knows AWS but not Terraform, and will use the CLI." For details that stay the same across runs (audience, team names, links, style changes), copy `CONTEXT.example.md` to `CONTEXT.md` in the target repo.

### What you get

- **For a module:** `README.md`, with a Mermaid diagram of what the module creates, prerequisites you can check, a quickstart, inputs and outputs tables, clean-up and troubleshooting.
- **For a workflow:** `docs/<workflow>.md`, with a Mermaid sequence diagram and a draw.io architecture figure in `docs/diagrams/`, both numbered to match the doc's steps.
- **A `.drawio.svg`** that GitHub can display, when the draw.io desktop app is installed. Without it you get the editable `.drawio` file, and the delivery note says the export was skipped.

If you edit a `.drawio` file by hand, that file becomes the source of truth. The skill asks before regenerating it.

## What's inside

| Path | Purpose |
|---|---|
| `SKILL.md` | The workflow Claude follows |
| `templates/` | Module and workflow doc skeletons |
| `diagrams/` | Style tokens (HVD palette), Mermaid and draw.io patterns |
| `interview-questions.md` | What to ask the author, with defaults |
| `checklist.md` | Pre-delivery checks |
| `scripts/check_diagrams.py` | Validator for `.drawio` files and Mermaid blocks (Python 3, stdlib only) |
| `examples/` | A worked TFC → Vault → AWS figure and its matching step list |

## Optional tools

- `mmdc` (`npm i -g @mermaid-js/mermaid-cli`) lets the checker validate Mermaid syntax.
- The draw.io desktop app's CLI exports `.drawio` files to `.drawio.svg` so they render on GitHub.

## Credits

The diagram style, palette and badge conventions follow the `hvd-diagram` skill's HVD figure style. Diagram budgets, Mermaid quirks and the fidelity ledger draw on [diagram-design](https://github.com/cathrynlavery/diagram-design). The layout and spacing rules draw on [OpenDiagram](https://github.com/Itz-Agasta/OpenDiagram).
