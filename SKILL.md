---
name: tf-newcomer-docs
description: Generates first-time-user documentation and diagrams for Terraform modules and cross-system Terraform workflows (e.g. TFC + Vault + AWS). Use when asked to write onboarding docs, a README, a quickstart, or architecture/sequence diagrams for someone who has never used Terraform. Reads the repo, interviews the author, and produces markdown with Mermaid and draw.io diagrams.
---

# tf-newcomer-docs

Writes a GitHub README (plus extra markdown pages when needed) that takes a reader who has never run Terraform from zero to a working result. The prose and the diagrams are **one artifact**: they share a single numbered step list, the same component names, and the same step numbers. A reader can follow the doc without the diagram, or follow the diagram and find each step explained by number in the doc.

The reader is a **newcomer**: someone new to Terraform, to this module, or to the systems in the workflow. Write every sentence for them.

## Files

| Path | Read it when |
|---|---|
| `templates/module.md` | The subject is one Terraform module |
| `templates/workflow.md` | The subject spans systems (TFC/TFE, Vault, a cloud, a VCS) |
| `interview-questions.md` | Step 3, before asking the author anything |
| `diagrams/style-tokens.md` | Before drawing anything. Holds the palette, type, geometry and budgets |
| `diagrams/mermaid-patterns.md` | Before writing a Mermaid block |
| `diagrams/drawio-patterns.md` | Before writing a `.drawio` file |
| `checklist.md` | Step 7, before delivering |
| `STYLE_PREFERENCES.md` | Every run. The house rules for voice and layout |
| `scripts/check_diagrams.py` | Step 7. Validates `.drawio` files and Mermaid blocks |
| `examples/tfc-vault-aws.*` | Before laying out a workflow figure. Shows a step list, Mermaid sequence and draw.io badges that agree |

Optional client context: if the target repo or the working directory has a `CONTEXT.md` (same shape as `CONTEXT.example.md`), read it and let it override names, audience and links. If there is none, carry on without one.

## Steps

### 1. Classify

Decide whether the subject is a **module** (one `module` source with variables and outputs) or a **workflow** (several systems trust each other in order to get something done, e.g. TFC authenticates to Vault with a workload identity token, and Vault issues AWS credentials). If it is both, as with a module whose whole job is wiring up a workflow, use the workflow template and put the module's inputs and outputs in its Reference section.

Done when you can say in one sentence what the reader will have at the end, e.g. "an EC2 instance running in your AWS account" or "a TFC workspace that gets short-lived AWS credentials from Vault on every run". That sentence is the **story**. It becomes the doc's opening line.

### 2. Read the repo

Build an **inventory** from the code itself, not from an existing README. A README may be stale.

- Module: `required_providers` and their version constraints, `required_version`, every variable (name, type, default, `sensitive`, `validation`), every output, the resources and data sources and what they create, `examples/`, and the tests.
- Workflow: also list every auth method, role, policy, secrets engine, mount path, workspace, variable set and environment variable the workflow depends on, along with the file that defines each one.

Record where each fact came from (`file:line`). Every fact the doc states must trace back to the repo, to the author, or to developer.hashicorp.com. If you can't find a source, the fact goes on the open-questions list instead.

Done when every variable, output and cross-system dependency is in the inventory with a source, or is on the open-questions list.

### 3. Interview the author

Open `interview-questions.md`. Ask only what the repo didn't answer and what would change the doc if you guessed wrong. Put all the questions in **one message**, each with a suggested default. If the author says "use your judgement", take the defaults and list them in the delivery note.

Done when every open question has an answer or a default the author accepted.

### 4. Write the step list

Before writing any prose or diagrams, write the **step list**: the ordered actions or events that make up the story, each one line, in the repo's own names. This list is the single source of truth. The doc's numbered steps, the Mermaid `autonumber` sequence and the draw.io badges are all generated from it.

- A module's steps are what the reader does (authenticate, write `main.tf`, `init`, `plan`, `apply`, check the result, `destroy`).
- A workflow's steps are what the systems do (TFC run starts, TFC signs a workload identity token, Vault validates it, ...), followed by what the reader does to set it up.
- If there are more than about 10 steps, split into an overview plus one detail diagram per phase.

Done when every step names a component that is in the inventory, and no component in the inventory is needed but missing from the steps.

### 5. Write the doc

Fill the template from step 1. Follow `STYLE_PREFERENCES.md`. Define every Terraform term the first time it appears, using the glossary in the template. Every command block must be one the reader can copy and paste. Show the expected output or a sign of success after each command that changes something.

### 6. Draw the diagrams

Read `diagrams/style-tokens.md` first, then the pattern file for each format.

- **Mermaid**, inline in the markdown. GitHub renders it. A module gets a flowchart of what it creates. A workflow gets a `sequenceDiagram` with `autonumber` whose numbers match the step list, plus a small flowchart of the trust relationships when that helps.
- **draw.io**, in `docs/diagrams/<stem>.drawio`. This is the editable architecture view, with numbered badges that match the step list. Export it to `<stem>.drawio.svg` when the `drawio` CLI is available, and embed that SVG in the README. If the CLI isn't available, link to the `.drawio` file and say in the delivery note that the export was skipped.

Every label in both diagrams uses the exact names from the doc. Nothing appears in a diagram that the doc doesn't name.

### 7. Check

Run:

```shell
python3 <skill-dir>/scripts/check_diagrams.py <output-dir>
```

Fix every `ERROR`, and fix or justify every `WARN`. Then work through `checklist.md` item by item. Done when the script exits 0 and every checklist item passes. Report any item you couldn't verify as unverified, not as passed.

### 8. Deliver

Reply with:
- the paths of every file written
- the step-to-badge mapping in one line
- a **fidelity ledger**: what was merged, simplified or left out of the diagrams, and why
- the defaults you chose that the author didn't confirm
- facts you couldn't source, if any are left

If the author later edits the `.drawio` file by hand, that file becomes the source of truth. Ask before regenerating over it.
