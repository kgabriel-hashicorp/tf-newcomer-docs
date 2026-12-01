# Style preferences

House rules for every doc this skill writes. If a project ships its own `STYLE_PREFERENCES.md` (in the target repo root or in `CONTEXT.md`), its rules win where they conflict with these.

## Voice

- Write in second person and present tense, with plain verbs: "Run `terraform init`. Terraform downloads the AWS provider."
- Use one idea per sentence. Keep paragraphs to three sentences or fewer.
- Spell out each acronym the first time it appears: "HCP Terraform (TFC)", "JSON Web Token (JWT)".
- Use the repo's names for things: workspace names, role names, mount paths, variable names. Use the product's current name (HCP Terraform, Terraform Enterprise), and mention an older name once if the reader may know it by that name.
- Explain *why* before *how* only when the why changes what the reader does. Put background reading in a "Learn more" list.

## Structure

- Start with the **story** sentence: what the reader will have at the end. If the reader must know a gotcha before using the module, mention it right after and link to its section.
- Keep it short. A module README should run to a few hundred words plus its tables. Leave out any section that would only restate the code or the template.
- Put the diagram near the top, directly above the text that walks through it, not in an appendix.
- Reference tables (Requirements, Inputs, Outputs) go last, so a reader can stop before them.
- In a workflow doc, number the steps exactly as the step list numbers them. The diagrams use the same numbers.
- For readers new to Terraform only: put prerequisites (each with a command that checks it) before any command, number the quickstart steps with the expected result after each, and close with "Troubleshooting" quoting the exact error text.
- If the subject holds data, say what removing it deletes.

## Code blocks

- Every block gets a language tag: `shell`, `hcl` or `console`.
- Commands must work when pasted as written. Mark placeholders as `<like-this>` and explain each one right after the block.
- Never put real credentials, account IDs, org names or tokens in a block. Use obvious placeholders. This wins over copying an example caller's values, and it holds even when the repo's own examples hard-code them.
- Show output in a separate `console` block, trimmed to the lines that show success.

## Tables

- Inputs use the terraform-docs columns `Name | Description | Type | Default | Required`. Outputs use `Name | Description`. Requirements use `Name | Version`. Mark sensitive values as sensitive.
- Keep descriptions to one line. Longer explanations go in prose under the table.

## Diagrams

Palette, geometry and budgets are in `diagrams/style-tokens.md`. Content rules:

- Labels are one to three words, mostly nouns, in the doc's terms. The one exception is a module figure's list boxes, which list variable names and resource addresses.
- Verbs appear only on connectors: `JWT login`, `issue creds`, `plan`, `apply`.
- Diagrams contain no sentences and no callouts. The numbered steps in the doc do the explaining.
- Purple marks an HCP Terraform or Terraform Enterprise feature, and nothing else.
