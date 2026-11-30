# Interview questions

Ask only what the repo didn't answer and what would change the doc if you guessed wrong. Send everything in one message. Give each question a suggested default, so the author can reply "defaults are fine".

## Always check

1. **Reader.** Who opens this first? Default: an engineer who knows the cloud but has never run Terraform.
2. **Starting point.** What does the reader already have? An account, credentials, an HCP Terraform org, a Vault cluster? Default: a cloud account and admin credentials, nothing else.
3. **Run location.** Will they run Terraform on their laptop (CLI), in HCP Terraform or Terraform Enterprise, or in CI? Default: whatever the repo's `backend`/`cloud` block implies. Laptop CLI if there is neither.
4. **Success signal.** How does the reader know it worked? A URL, a console page, an output value? Default: the module's most user-facing output.
5. **Output location.** Should this overwrite `README.md`, or go in `docs/`? Default: `README.md` for a module, `docs/<workflow>.md` linked from the README for a workflow.

## Modules: ask when the repo doesn't say

- Which example in `examples/` is the canonical first run? Is there a minimum-cost configuration?
- Which variables does a newcomer actually need to set? Which can safely be left at their defaults?
- Is it published to a registry (public or private)? What `source` string should the doc show?
- Are there known gotchas: quotas, regions, a manual step before or after `apply`?

## Workflows: ask when the repo doesn't say

- **Systems in play** and who owns each one. For example: the platform team owns Vault, the app team owns the workspace.
- **Trust direction.** Which system proves its identity to which, and with what (a JWT/OIDC workload identity token, AppRole, a static token)? What claims are bound (organization, project, workspace, run phase)?
- **Credential lifetime.** Static or dynamic? What are the TTLs? Are plan and apply given different roles?
- **Setup order.** Which parts are one-time admin setup, and which does each new workspace or team repeat?
- **Namespaces and paths.** Are there Vault namespaces, non-default auth or secrets mount paths, or a TFC project scoping?
- **What the reader may change.** Which parts are the reader's to configure, and which belong to another team?

## Diagram questions (ask only if unclear)

- Should the figure keep any component the reader never touches, such as a load balancer in front of Vault? Default: leave it out and list it in the fidelity ledger.
- Light theme only, or a dark draw.io variant too? Default: light only. GitHub renders the exported SVG on its own background.
