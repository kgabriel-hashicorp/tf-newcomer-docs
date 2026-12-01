# Interview questions

Ask only what the repo didn't answer and what would change the doc if you guessed wrong. Send everything in one message. Give each question a suggested default, so the author can reply "defaults are fine".

If step 2 found exposed secrets (credentials in `.tf` defaults, committed state or `.tfvars`), open the message with that warning. Name the file and what kind of secret it holds, never the value, and suggest revoking and moving it.

## Always check

1. **Reader.** Who opens this first? Default: someone who knows Terraform basics but is new to this module, which gives a short README. If the reader has never run Terraform, the doc also gets the template's optional getting-started section.
2. **Authentication.** How does Terraform authenticate to each provider in real use (environment variables, an HCP Terraform workspace with dynamic credentials, an OIDC/JWT role, CI secrets)? Default: describe it generically in one sentence and show no credentials. Ask whether the doc should show the real mechanism or just the fact that authentication happens.
3. **Existing docs** (only if step 1 found any). Overwrite, merge into the existing structure, or write alongside under a new name? Default: merge, which keeps the author's structure and wording and fixes only what the code proves wrong or missing. Say whether the existing files are committed. Uncommitted files can't be recovered once overwritten.
4. **Success signal.** How does the reader know it worked? Default: the module's most user-facing output, plus one CLI command that uses the result.
5. **Output location.** Default: `README.md` next to the module, with the figure in `diagrams/`. For a workflow, `docs/<workflow>.md` linked from the README. For a workflow across several repos, default to the repo that holds the trust setup (the auth method), with a "Part of" link from each other repo's README. A separate docs repo suits pieces owned by several teams with no natural home.

## Modules: ask when the repo doesn't say

- **Copied module** (only if the inventory found signs of one). Is it an unmodified copy of the upstream module, and which version? Default: say "based on" the upstream module, link its docs for the full reference, and don't claim it's unmodified.
- **Broken example callers** (only if the inventory reported any). Default: don't link them. Name the file and the bad `source`, and suggest the fix.
- What `source` string should callers use (relative path, registry, git)? Default: whatever the repo's own example caller uses.
- Which inputs does a first caller actually set? Default: the ones the example caller sets.
- Are unused inputs about to be wired up? Default: document them as "no effect yet". If they're about to be wired up, ask whether to wait.
- Are there known gotchas: quotas, merged defaults, a manual step before or after `apply`?

## Workflows: ask when the repo doesn't say

- **Locations** (only if the inventory found names with no definition, or the author named fewer repos than there are systems). Which repos and folders create the rest? Name each missing piece, and the search you ran for it.
- **Duplicates** (only if the inventory reported any). Which definition is the real one? Default: describe the one in the repo that owns that system, and tell the author to remove the other.

- **Systems in play** and who owns each one (this fills the "Applied by" column of "Where each piece lives"; with no answer, the column is dropped). For example: the platform team owns Vault, the app team owns the workspace.
- **Trust direction.** Which system proves its identity to which, and with what (a JWT/OIDC workload identity token, AppRole, a static token)? What claims are bound (organization, project, workspace, run phase)?
- **Credential lifetime.** Static or dynamic? What are the TTLs? Are plan and apply given different roles? For each mount under `ROOT CREDENTIALS set by Terraform`: does anyone rotate that credential outside Terraform? Default: no, Terraform owns it.
- **Where Terraform runs** (only if a root has a `cloud` block or `remote` backend and step 2 found local files, a kubeconfig or a private endpoint). Remote runs on HCP Terraform, an HCP Terraform agent inside the network, or local execution (HCP Terraform keeps the state, the run happens on the operator's machine)? Default: what the code needs, usually local execution. The doc says it in one line.
- **Setup order.** Which parts are one-time admin setup, and which does each new workspace or team repeat?
- **Namespaces and paths.** Are there Vault namespaces, non-default auth or secrets mount paths, or a TFC project scoping?
- **What the reader may change.** Which parts are the reader's to configure, and which belong to another team?

## Diagram questions (ask only if unclear)

- Should the figure keep components the reader never touches, such as a load balancer in front of Vault? Default: leave them out and list them in the fidelity ledger.
- Light theme only, or a dark draw.io variant too? Default: light only.
- For a module, do you also want a Mermaid flowchart next to the draw.io figure? Default: no.
