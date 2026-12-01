# Pre-delivery checklist

Run `scripts/check_diagrams.py` first, then go through every item below. An item passes only if you checked it in this run. Report anything you couldn't check as **unverified**.

## Truth

- [ ] Every fact (version constraint, variable, default, role name, mount path, environment variable) traces back to a repo file, an author answer or developer.hashicorp.com.
- [ ] Every variable and output in the code appears in the Inputs and Outputs tables, and no table lists one the code doesn't have.
- [ ] No credentials, account IDs, org slugs or tokens appear. Every placeholder looks like `<this>`.
- [ ] Any exposed secrets found in the repo were reported to the author by file name, never by value.
- [ ] Every unused input (declared, but referenced by no resource, local or output) is labelled as having no effect.
- [ ] Every CLI command and flag in the doc exists in the tool version the doc states. For example, `vault kv put -mount=` needs Vault 1.11 or later.
- [ ] Every number in the doc (inputs, outputs, resources, "+N more") matches `module_inventory.py` output or another command, not an estimate.
- [ ] The doc reads module outputs as `module.<name>.<output>`, and never tells readers that `terraform output` shows a module's outputs.
- [ ] The doc doesn't link any example caller that `module_inventory.py` reported as `BROKEN`, and the author has been told about each one.
- [ ] Every HCL block passed `terraform init -backend=false`, `validate` and `fmt -check`, or the delivery note says Terraform wasn't available.
- [ ] If the module has `precondition`, `postcondition` or `check` blocks, every block that calls it also passed a mocked `terraform test` plan.
- [ ] Workflow across several roots or repos: every piece is in the source map with its repo, root and workspace, and `workflow_inventory.py` ran over every location.
- [ ] Every `DUPLICATE`, `POSSIBLE DUPLICATE` and `NO DEFINITION` was reported to the author. Nothing was called missing without a search of the whole repo, quoted in the report.
- [ ] Links to other repos are full URLs taken from the inventory's `url:` lines, not relative paths or URLs guessed from folder names.
- [ ] Every mount under `ROOT CREDENTIALS set by Terraform` was raised in the credential-lifetime question.
- [ ] If a root has a `cloud` block or `remote` backend, the doc says where Terraform runs, and every local file and private endpoint the flow needs is reachable there.
- [ ] Workflow: each system's behaviour (who logs in, token claims, defaults, renewal) matches its developer.hashicorp.com page, and the doc doesn't claim more than the page says.

## Reader path

- [ ] The first line is the story sentence: what the reader will have at the end.
- [ ] The template's section order is kept, and every conditional section that doesn't apply has been removed.
- [ ] Each concept is defined in plain words where it first appears.
- [ ] Every command block runs as written, apart from placeholders that are explained right after it.
- [ ] Authentication gets one generic sentence (or the detail the author asked for), with no credentials.
- [ ] If the subject holds data, the doc says what removing it deletes.
- [ ] Existing docs were handled the way the author chose (overwrite, merge or alongside). Nothing uncommitted was overwritten without asking. In a merge, the checker ran only on the files the skill wrote or changed, and warnings in the author's own blocks are listed in the delivery note as kept.
- [ ] For readers new to Terraform only: prerequisites come with commands that check them, each changing command is followed by its expected output, and Troubleshooting quotes exact error text. In a workflow doc, Troubleshooting has at least one entry per trust boundary.

## Doc and diagram are one artifact

- [ ] Workflow: the doc's numbered steps, the Mermaid `autonumber` messages and the draw.io badges agree number for number.
- [ ] Module: the figure's input groups, resources and outputs match the Inputs, What it creates and Outputs tables.
- [ ] Every component label in both diagrams uses the exact name the doc uses. Nothing appears in a diagram that the doc doesn't name.
- [ ] Each diagram sits directly above the text that walks through it.
- [ ] Every draw.io figure is embedded as an exported `.drawio.svg`. If the export was skipped, the doc links the `.drawio` file and the delivery note says so.

## Diagram quality

- [ ] Purple is used only for HCP Terraform or Terraform Enterprise features.
- [ ] Each diagram is within its budget in `diagrams/style-tokens.md`, or was split. Every cut is in the fidelity ledger.
- [ ] Labels are one to three words, verbs appear only on connectors, and there are no sentences. Module-figure list boxes are the only place lists are allowed.
- [ ] No two connectors cross, and badge centres are at least 40 px apart.
- [ ] No connector runs through a component or a label. Check by opening the file in draw.io or viewing the exported SVG. If you couldn't render it, mark this item unverified.
- [ ] Flow reads in one direction (left to right by default), and nothing touches the canvas edge.
- [ ] Remove test: no node, connector or label could be removed without the reader losing something.

## Delivery note

- [ ] Lists the files written, the step-to-badge mapping (workflows), the fidelity ledger, unconfirmed defaults, unsourced facts, and any exposed secrets.
