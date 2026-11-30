# Pre-delivery checklist

Run `scripts/check_diagrams.py` first, then go through every item below. An item passes only if you checked it in this run. Report anything you couldn't check as **unverified**.

## Truth

- [ ] Every fact (version constraint, variable, default, role name, mount path, environment variable) traces back to a repo file, an author answer or developer.hashicorp.com.
- [ ] Every variable and output in the code appears in the Inputs and Outputs tables, and no table lists one the code doesn't have.
- [ ] No credentials, account IDs, org slugs or tokens appear. Every placeholder looks like `<this>`.

## Newcomer path

- [ ] The first line is the story sentence: what the reader will have at the end.
- [ ] Each prerequisite comes with a command that checks it and the expected result.
- [ ] Every Terraform term is defined where it first appears (module, provider, plan, apply, state, workspace, variable set...).
- [ ] Every command block runs as written, apart from placeholders that are explained right after it.
- [ ] Every command that changes something is followed by its expected output or a success signal.
- [ ] Clean up undoes everything the doc had the reader create.
- [ ] Troubleshooting quotes exact error text. In a workflow doc, there is at least one entry per trust boundary.

## Doc and diagram are one artifact

- [ ] The doc's numbered steps, the Mermaid `autonumber` messages and the draw.io badges agree number for number.
- [ ] Every component label in both diagrams uses the exact name the doc uses. Nothing appears in a diagram that the doc doesn't name.
- [ ] Each diagram sits directly above the steps it illustrates.
- [ ] The README embeds the exported `.drawio.svg`. If the export was skipped, it links the `.drawio` file and the delivery note says so.

## Diagram quality

- [ ] Purple is used only for HCP Terraform or Terraform Enterprise features.
- [ ] Each diagram is within its budget in `diagrams/style-tokens.md`, or was split. Every cut is in the fidelity ledger.
- [ ] Labels are one to three words, verbs appear only on connectors, and there are no sentences.
- [ ] No connector runs through a component or a label. Check by opening the file in draw.io or viewing the exported SVG. If you couldn't render it, mark this item unverified.
- [ ] Flow reads in one direction (left to right by default), and nothing touches the canvas edge.
- [ ] Remove test: no node, connector or label could be removed without the reader losing something.

## Delivery note

- [ ] Lists the files written, the step-to-badge mapping, the fidelity ledger, unconfirmed defaults, and unsourced facts.
