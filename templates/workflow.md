<!--
Template: cross-system Terraform workflow, first-time-user doc.
Example subject: an HCP Terraform workspace authenticates to Vault with a workload identity token (JWT),
and Vault's AWS secrets engine issues short-lived AWS credentials for each run.
The numbered list in "How it works" IS the step list (SKILL.md step 4). The Mermaid autonumber
and the draw.io badges must match it number for number.
-->

# {{Workflow name, e.g. "Short-lived AWS credentials for HCP Terraform runs, from Vault"}}

{{Story sentence, e.g. "Every run in your workspace gets AWS credentials that Vault creates on demand and revokes when the run ends. No long-lived AWS keys are stored in HCP Terraform."}}

## Who does what

| System | Role in this workflow | Owned by |
|---|---|---|
| {{HCP Terraform}} | {{Runs plan and apply. Proves its identity to Vault}} | {{team}} |
| {{Vault}} | {{Checks that identity. Issues AWS credentials}} | {{team}} |
| {{AWS}} | {{Where the infrastructure is created}} | {{team}} |

## How it works

![{{Figure title}}](diagrams/{{stem}}.drawio.svg)

<!-- If the SVG export was skipped, swap the image for: [Open the architecture diagram in draw.io](diagrams/{{stem}}.drawio) -->

```mermaid
{{sequenceDiagram with autonumber. See diagrams/mermaid-patterns.md, "Workflow: who talks to whom".}}
```

1. **{{Step 1 title}}.** {{One or two sentences: what happens and why it matters to the reader.}}
2. **{{Step 2 title}}.** {{...}}
3. {{...}}

<!-- Define the terms the reader meets in the steps above, and only those. -->
### Terms used above

| Term | Meaning here |
|---|---|
| {{Workload identity token}} | {{A signed JWT that HCP Terraform creates for each run phase. It names the org, project, workspace and phase.}} |
| {{JWT auth method}} | {{The part of Vault that checks the token and maps it to a role.}} |
| {{Secrets engine}} | {{The part of Vault that creates credentials for another system, here AWS.}} |

<!-- Only when the pieces are created by more than one repo or root. This is the source map from SKILL.md step 2. Link other repos with the full URLs from the inventory's `url:` lines. Keep the "Applied by" column only when the author named the owners; otherwise drop it rather than guess. -->
## Where each piece lives

| Piece | Repo and folder | HCP Terraform workspace | Applied by |
|---|---|---|---|
| {{JWT auth method `jwt-tfc`}} | {{[vault-config](https://github.com/<org>/<repo>) `admin/namespaces`}} | {{`vault-admin-namespaces`}} | {{Vault admins}} |

Set up in this order: {{AWS IAM user and roles, then the AWS secrets engine and its roles, then the JWT auth method, then the variable sets}}.

## Set it up

<!-- Split into one-time admin setup and per-workspace setup when different people do each. -->

### One-time setup ({{who}})

1. **{{Action}}.**

   ```hcl
   {{Terraform that configures it, taken from the repo}}
   ```

   {{What this creates and how to check it.}}

### Per-workspace setup ({{who}})

1. **{{Set the workspace variables}}.**

   | Variable | Category | Value | Why |
   |---|---|---|---|
   | `{{NAME}}` | {{env/terraform}} | `{{value or <placeholder>}}` | {{one line}} |

## Try it

1. {{Trigger a run.}}
2. {{Where to look for proof it worked: the run log line, the Vault audit entry, the credentials' expiry time.}}

## Clean up

{{How to remove the workspace config, the Vault roles and mounts, and the AWS IAM user or role, in reverse order of setup.}}

## Troubleshooting

<!-- Three to five entries. Workflows fail at the trust boundaries, so cover one per boundary. -->

**`{{exact error text}}`**
{{Which step it fails at (use the step number).}} {{Cause.}} {{Fix.}}

## Reference

<!-- Include inputs and outputs here if a module drives the workflow. -->

## Learn more

- {{developer.hashicorp.com page for each system's piece of the workflow}}
