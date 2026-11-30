<!--
Worked excerpt: the "How it works" section of a workflow doc, showing how the step list, the
Mermaid sequence and the draw.io badges line up. Illustrative only: mount paths, role names and
the credential type come from the target repo, not from here.
-->

## How it works

![HCP Terraform runs get AWS credentials from Vault](tfc-vault-aws.drawio.svg)

```mermaid
sequenceDiagram
  autonumber
  participant TFC as Workspace run
  participant V as Vault
  participant AWS
  TFC->>TFC: Sign identity token
  TFC->>V: JWT login
  V-->>TFC: Vault token
  TFC->>V: Read creds
  V->>AWS: Create creds
  V-->>TFC: AWS keys
  TFC->>AWS: plan / apply
```

1. **The run signs an identity token.** When a plan or apply starts, HCP Terraform creates a workload identity token: a signed JWT naming your organization, project, workspace and run phase.
2. **The run logs in to Vault.** It sends the token to Vault's JWT auth method.
3. **Vault returns a Vault token.** Vault checks the token's signature and claims against the role, then returns a Vault token carrying that role's policies.
4. **The run asks for AWS credentials.** It reads from the AWS secrets engine using the Vault token.
5. **Vault creates the credentials in AWS.** The secrets engine uses its own AWS access to create credentials that expire.
6. **Vault returns the AWS keys.** HCP Terraform passes them to the AWS provider for this run only.
7. **Terraform plans or applies.** The AWS provider uses the short-lived keys. When the lease expires, Vault revokes them.
