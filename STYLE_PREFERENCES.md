# Style preferences

House rules for every doc this skill writes. If a project ships its own `STYLE_PREFERENCES.md` (in the target repo root or in `CONTEXT.md`), its rules win where they conflict with these.

## Voice

- Write in second person and present tense, with plain verbs: "Run `terraform init`. Terraform downloads the AWS provider."
- Use one idea per sentence. Keep paragraphs to three sentences or fewer.
- Spell out each acronym the first time it appears: "HCP Terraform (TFC)", "JSON Web Token (JWT)".
- Use the repo's names for things: workspace names, role names, mount paths, variable names. Use the product's current name (HCP Terraform, Terraform Enterprise), and mention an older name once if the reader may know it by that name.
- Explain *why* before *how* only when the why changes what the reader does. Put background reading in a "Learn more" list.

## Structure

- Start with the **story** sentence: what the reader will have at the end.
- Put prerequisites before any command. Give each prerequisite a way to check it (`terraform version` shows 1.6 or later).
- Number the steps. Each step is one action, followed by the command, then the expected result.
- In a workflow doc, number the steps exactly as the step list numbers them. The diagrams use the same numbers.
- Put the diagram directly above the steps it illustrates, not in an appendix.
- Close with "Clean up" (`terraform destroy`, plus any manual cleanup) and "Troubleshooting" (the three to five errors a newcomer is most likely to hit, with the exact error text).

## Code blocks

- Every block gets a language tag: `shell`, `hcl` or `console`.
- Commands must work when pasted as written. Mark placeholders as `<like-this>` and explain each one right after the block.
- Never put real credentials, account IDs, org names or tokens in a block. Use obvious placeholders.
- Show output in a separate `console` block, trimmed to the lines that show success.

## Tables

- Inputs and outputs go in tables with the columns `Name | Type | Default | Required | Description`. Mark sensitive values as sensitive.
- Keep descriptions to one line. Longer explanations go in prose under the table.

## Diagrams

Palette, geometry and budgets are in `diagrams/style-tokens.md`. Content rules:

- Labels are one to three words, mostly nouns, in the doc's terms.
- Verbs appear only on connectors: `JWT login`, `issue creds`, `plan`, `apply`.
- Diagrams contain no sentences and no callouts. The numbered steps in the doc do the explaining.
- Purple marks an HCP Terraform or Terraform Enterprise feature, and nothing else.
