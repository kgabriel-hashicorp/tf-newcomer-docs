<!--
Template: Terraform module README.
Default reader: knows Terraform basics, new to this module. The README is short and scannable,
with sections ordered so a reader can stop as soon as they have what they need.
Replace every {{placeholder}}. Delete sections marked (if ...) when the condition doesn't hold.
Tables use terraform-docs column order so they diff cleanly against generated docs.
-->

# {{module-name}}

{{One or two sentences: what the module creates, with a link to the product docs for the thing it creates. Define the core concept in plain words, e.g. "KV v2 stores static secrets, such as passwords and API keys, and keeps a history of versions for each one."}}

{{(if there is a gotcha a caller must know before using it, e.g. inputs that do nothing yet) One short paragraph naming it, linking to its section below.}}

## How it fits together

![{{module-name}} inputs, resources and outputs](diagrams/{{module-name}}.drawio.svg)

{{One to three sentences walking the figure: which inputs shape which resource, what the outputs are for. If the reader must authenticate to the provider first, say so here in one generic sentence, e.g. "Terraform first authenticates to Vault, then creates the mount."}}

To change the diagram, open [`diagrams/{{module-name}}.drawio.svg`](diagrams/{{module-name}}.drawio.svg) in [draw.io](https://app.diagrams.net) or the VS Code Draw.io Integration extension.

<!-- If the SVG export was skipped, swap the image for a link to diagrams/{{module-name}}.drawio. -->

## What it creates

| Resource | Count | Purpose |
| --- | --- | --- |
| `{{resource_type}}` | `{{1, or the count/for_each expression in words}}` | {{one line}} |

## Usage

```hcl
module "{{local_name}}" {
  source = "{{source string the repo's own callers use}}"

  {{only the inputs a first caller sets, with realistic values from the example caller; replace any real account ID, org name, subnet or VPC ID with a <placeholder>}}
}
```

{{What the caller gets and how to use it next, e.g. where the secrets live and one CLI command that uses the result.}}

{{(if the module has no provider block) One sentence on authentication, kept generic: "The calling configuration's `vault` provider must already be authenticated, for example through environment variables locally or the workspace's Vault role in HCP Terraform." Never show credentials.}}

A full example lives in [`{{path to example caller}}`]({{relative link}}).

<!-- (if any) One ### subsection per gotcha: merged defaults, inputs that interact, destructive changes. -->
### {{Gotcha title}}

{{Two or three sentences: what happens and what to do instead.}}

<!-- (if any variable is declared but referenced by no resource, local or output) -->
## Inputs that have no effect yet

`variables.tf` declares {{N}} inputs that no resource uses:

| Input | What you might expect | What happens |
| --- | --- | --- |
| `{{name}}` | {{what its name or description suggests}} | Nothing{{, plus any side effect such as a validation rule that still runs}} |

{{What to use meanwhile, with links.}}

<!-- (if the resource holds data: a mount, a bucket, a database) -->
## Removing it

Removing the module or running `terraform destroy` deletes the {{resource}} **and all data in it**{{, including data written outside Terraform}}.

## Requirements

| Name | Version |
| --- | --- |
| terraform | {{required_version}} |
| {{provider}} | {{version constraint}} |

## Inputs

| Name | Description | Type | Default | Required |
| --- | --- | --- | --- | --- |
| {{name}} | {{one line; "Not used yet" for unused inputs, linking to that section}} | `{{type}}` | `{{default}}` | {{yes/no}} |

## Outputs

| Name | Description |
| --- | --- |
| {{name}} | {{one line; note if sensitive}} |

<!--
(if the reader has never run Terraform; interview question 1)
Add a "Getting started" section after Usage:
- a two-minute primer on init / plan / apply / destroy, and the words module, provider, input variable, output, state
- a numbered quickstart: authenticate (generic), write main.tf, init, plan, apply, check the result,
  each command followed by its expected output
- Troubleshooting: three to five entries quoting exact error text
-->
