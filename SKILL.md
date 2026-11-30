---
name: tf-newcomer-docs
description: Generates first-time-user documentation and diagrams for Terraform modules and cross-system Terraform workflows (e.g. TFC + Vault + AWS). Use when asked to write onboarding docs, a README, a quickstart, or architecture/sequence diagrams for someone new to a module or workflow. Reads the repo, interviews the author, and produces markdown with Mermaid and draw.io diagrams.
---

# tf-newcomer-docs

Writes a GitHub README (plus extra markdown pages when needed) for a reader meeting a module or workflow for the first time. The prose and the diagrams are **one artifact**: they use the same names, and in workflows the same step numbers, so a reader can move between them without translating.

The reader is a **newcomer**. By default that means someone who knows Terraform basics but is new to this module or to the systems in the workflow. Those READMEs are short and scannable. When the interview says the reader has never run Terraform, add the getting-started material the template marks as optional.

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
| `examples/module-io.drawio` | Before laying out a module figure |
| `examples/tfc-vault-aws.*` | Before laying out a workflow figure. Shows a step list, Mermaid sequence and draw.io badges that agree |

Optional client context: if the target repo or the working directory has a `CONTEXT.md` (same shape as `CONTEXT.example.md`), read it and let it override names, audience and links. If there is none, carry on without one.

## Steps

### 1. Classify

Decide whether the subject is a **module** (one `module` source with variables and outputs) or a **workflow** (several systems trust each other in order to get something done, e.g. TFC authenticates to Vault with a workload identity token, and Vault issues AWS credentials). If it is both, as with a module whose whole job is wiring up a workflow, use the workflow template and put the module's inputs and outputs in its Reference section.

Then look for existing docs at the output location: a `README.md`, a `docs/` page or a `diagrams/` folder. Note whether each is committed (`git status`). Existing docs are input, not something to overwrite silently. Step 3 asks the author what to do with them.

Done when you can say in one sentence what the reader will have at the end, e.g. "a KV v2 secrets engine mounted in your Vault namespace" or "a TFC workspace that gets short-lived AWS credentials from Vault on every run". That sentence is the **story**. It becomes the doc's opening line.

### 2. Read the repo

Build an **inventory** from the code itself, not from an existing README. A README may be stale.

- Module: `required_providers` and their version constraints, `required_version`, every variable (name, type, default, `sensitive`, `validation`), every output, the resources and data sources and what they create, example callers (`examples/`, `_examples/`, or any `module` block whose `source` points here), and the tests. Note whether the module has a `provider` block.
- **Unused inputs**: for each variable, search for `var.<name>` in the module, ignoring references inside the variable's own block (its `validation` refers to itself). A variable that no resource, local or output references is unused. List it, because callers will expect it to work.
- **Exposed secrets**: scan the module and its callers for credentials (`hvs.`, `s.`, `AKIA`, `token =`, `password =`, `secret_key` defaults) and for committed `terraform.tfstate` or `.tfvars` files. Warn the author in step 3, naming the file but not the value. Never copy a value into the doc.
- Workflow: also list every auth method, role, policy, secrets engine, mount path, workspace, variable set and environment variable the workflow depends on, along with the file that defines each one.

Record where each fact came from (`file:line`). Every fact the doc states must trace back to the repo, to the author, or to developer.hashicorp.com. If you can't find a source, the fact goes on the open-questions list instead.

Done when every variable (used or unused), output and cross-system dependency is in the inventory with a source, or is on the open-questions list.

### 3. Interview the author

Open `interview-questions.md`. Ask only what the repo didn't answer and what would change the doc if you guessed wrong. Put all the questions in **one message**, each with a suggested default. Put any exposed-secret warning first. If the author says "use your judgement", take the defaults and list them in the delivery note.

Done when every open question has an answer or a default the author accepted.

### 4. Write the step list

Before writing any prose or diagrams, write the **step list**: the ordered actions or events that make up the story, each one line, in the repo's own names. This list is the single source of truth. The doc's numbered steps, the Mermaid `autonumber` sequence and the draw.io badges are all generated from it.

- A workflow's steps are what the systems do (TFC run starts, TFC signs a workload identity token, Vault validates it, ...), followed by what the reader does to set it up.
- A module has a step list only if the reader is new to Terraform and gets a quickstart (authenticate, write `main.tf`, `init`, `plan`, `apply`, check the result). Otherwise skip this step for modules.
- If there are more than about 10 steps, split into an overview plus one detail diagram per phase.

Done when every step names a component that is in the inventory, and no component in the inventory is needed but missing from the steps.

### 5. Write the doc

Fill the template from step 1. Follow `STYLE_PREFERENCES.md`. Keep the template's section order and leave out conditional sections that don't apply: a short, accurate README beats a long one. Define each concept the first time it appears, in plain words. Every code block must work when pasted. Give authentication one generic sentence, unless the author asked for detail. If the subject holds data (a mount, a bucket, a database), say what removing it deletes.

When existing docs are being merged, keep their structure and the wording the author chose, and change only what the inventory proves wrong or missing.

### 6. Draw the diagrams

Read `diagrams/style-tokens.md` first, then the pattern file for each format.

- **Module**: one draw.io **inputs → resources → outputs** figure (`drawio-patterns.md`, "Module figure"), in `diagrams/` next to the README. It has no badges. Add a Mermaid flowchart only if the author asks for one.
- **Workflow**: a Mermaid `sequenceDiagram` with `autonumber` whose numbers match the step list, plus a draw.io architecture figure in `docs/diagrams/<stem>.drawio`, with numbered badges that match the step list. Add a small Mermaid trust flowchart when it helps.

Write and check each figure as `<stem>.drawio`. Then, when the `drawio` CLI is available (`drawio`, or `/Applications/draw.io.app/Contents/MacOS/draw.io`), export it to `<stem>.drawio.svg` with `--embed-diagram`, embed the SVG in the doc and delete the `.drawio`. The SVG carries the full diagram, so it is both the image GitHub shows and the file people edit in draw.io, and keeping one file means the two can't drift apart. If the CLI isn't available, keep the `.drawio`, link to it, and say in the delivery note that the export was skipped.

Every label in every diagram uses the exact names from the doc. Nothing appears in a diagram that the doc doesn't name.

### 7. Check

1. Run the diagram checker:

   ```shell
   python3 <skill-dir>/scripts/check_diagrams.py <output-dir>
   ```

   Fix every `ERROR`, and fix or justify every `WARN`.
2. If `terraform` is installed, check every HCL block in the doc. Copy each block into an empty folder, add a `terraform`/`required_providers` block if it has none, and point any relative `source` at the module. Then run `terraform init -backend=false`, `terraform validate` and `terraform fmt -check`. Each must pass. Delete the folder afterwards.
3. Work through `checklist.md` item by item.

Done when the checker exits 0, every HCL block validates (or Terraform isn't installed and you say so), and every checklist item passes. Report any item you couldn't verify as unverified, not as passed.

### 8. Deliver

Reply with:
- the paths of every file written
- for workflows, the step-to-badge mapping in one line
- a **fidelity ledger**: what was merged, simplified or left out of the diagrams, and why
- the defaults you chose that the author didn't confirm
- facts you couldn't source, if any are left
- any exposed secrets you found, again

If the author later edits the `.drawio` file by hand, that file becomes the source of truth. Ask before regenerating over it.
