<!--
Template: Terraform module, first-time-user README.
Replace every {{placeholder}}. Delete any section whose comment says it is optional and that doesn't apply.
Keep the section order: the reader goes top to bottom exactly once.
-->

# {{Module name}}

{{Story sentence: what the reader will have at the end, e.g. "This module creates an EC2 instance in your AWS account, reachable over SSH from your IP address."}}

```mermaid
{{Flowchart of what the module creates. See diagrams/mermaid-patterns.md, "Module: what gets created".}}
```

## What you need

| Requirement | Check it with | Expected |
|---|---|---|
| Terraform {{constraint from required_version}} | `terraform version` | `Terraform v{{x.y}}` or later |
| {{Provider}} credentials | `{{e.g. aws sts get-caller-identity}}` | {{what success looks like}} |
| {{Anything else: quota, existing VPC, key pair}} | {{command or console path}} | {{result}} |

<!-- Optional. Include it when the reader may never have used Terraform. -->
## Terraform in two minutes

Terraform reads `.tf` files that describe the infrastructure you want. It compares that description with what already exists and makes the changes. You'll use four commands:

| Command | What it does |
|---|---|
| `terraform init` | Downloads the providers and modules your configuration uses |
| `terraform plan` | Shows what Terraform would create, change or destroy. Changes nothing |
| `terraform apply` | Makes those changes after you type `yes` |
| `terraform destroy` | Removes everything this configuration created |

A **module** is a reusable package of Terraform configuration. You call it from your own `main.tf` and pass it **input variables**. It gives back **outputs**.

## Quickstart

1. **Create a working folder** and a `main.tf` file in it:

   ```hcl
   {{Minimal caller: terraform block with required_providers, provider block, module block with only the inputs a newcomer must set.}}
   ```

   Replace `{{<placeholder>}}` with {{what it is and where to find it}}.

2. **Download the providers.**

   ```shell
   terraform init
   ```

   ```console
   Terraform has been successfully initialized!
   ```

3. **Preview the changes.**

   ```shell
   terraform plan
   ```

   The last line should read `Plan: {{N}} to add, 0 to change, 0 to destroy.` {{One sentence on what the N resources are.}}

4. **Create the resources.**

   ```shell
   terraform apply
   ```

   Type `yes` when prompted. It takes about {{duration}}.

5. **Check that it worked.**

   ```shell
   terraform output {{most useful output}}
   ```

   {{What to do with the value: open the URL, SSH in, find it in the console.}}

## Inputs

| Name | Type | Default | Required | Description |
|---|---|---|---|---|
| {{name}} | `{{type}}` | `{{default}}` | {{yes/no}} | {{one line}} |

<!-- Optional. Include it when some inputs interact or have a non-obvious validation rule. -->
{{Prose on inputs that need more than one line.}}

## Outputs

| Name | Description |
|---|---|
| {{name}} | {{one line. Note it if sensitive.}} |

## Clean up

```shell
terraform destroy
```

Type `yes` when prompted. {{Any manual cleanup, e.g. snapshots or log groups the module leaves behind.}}

## Troubleshooting

<!-- Three to five entries. Quote the exact error text so readers can search for it. -->

**`{{exact error text}}`**
{{Cause in one sentence.}} {{Fix as a command or a console path.}}

## Learn more

- [{{Provider}} provider documentation]({{registry URL at the pinned version}})
- [Terraform: Get started](https://developer.hashicorp.com/terraform/tutorials)
- {{Links to the repo's examples/ and any related modules}}
