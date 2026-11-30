# Testing tf-newcomer-docs

How we test the skill and what each run found. Name test subjects generically (e.g. "client Vault config repo, kv-v2 module"). Don't include client names, paths or credentials.

## Test subjects

| # | Subject | Kind | What it tests |
|---|---|---|---|
| S1 | Vault KV v2 secrets engine module (1 resource, 15 variables, 2 outputs, one example caller) | Small module | The basic module path, inputs and outputs tables, catching variables that are declared but never used |
| S2 | A larger module with `examples/`, validations and sensitive outputs | Large module | Completeness, diagram size limits |
| S3 | TFC + Vault JWT auth + AWS secrets engine | Workflow | Workflow template, sequence numbering, draw.io badges, trust-boundary troubleshooting |
| S4 | A repo whose README is stale or wrong | Module | Trusts the code over the old README |

## How to run a test

1. Copy the subject to a throwaway git repo at `~/devel/agentic/skills/tf-newcomer-docs-runs/run<N>/`, which sits outside this repo and isn't committed. That way the skill can overwrite `README.md` safely and `git diff` shows exactly what it wrote. Strip any state files and credentials from the copy.
2. Start a fresh Claude Code session in the copy and ask in plain words ("Write a newcomer README for this module"). Don't name the skill.
3. Answer the interview. On at least one run per subject, reply "defaults are fine".
4. Score the run against the table below and log it under **Runs**.
5. Fix the skill on `main`, then rerun the same subject to confirm the fix.

## Scoring

| Area | Pass when |
|---|---|
| Triggering | The skill loaded from a plain request |
| Interview | One message, only questions the code couldn't answer, sensible defaults |
| Accuracy | Every variable, output and version matches the code, and nothing is invented. Spot-check 5 facts |
| Newcomer test | Someone new to Terraform can follow it from top to bottom. Actually run the quickstart where possible |
| Doc and diagrams agree | Step numbers, Mermaid numbers and badges match. Labels use the doc's names |
| Diagrams | `check_diagrams.py` reports 0 errors, and the figures look clean in draw.io and on GitHub, in light and dark mode |
| Delivery note | Lists the files, the step-to-badge mapping, what the diagrams simplify or leave out, the defaults chosen, and any unconfirmed facts |

## Runs

| Run | Date | Subject | Skill commit | Result | Findings | Fixed in |
|---|---|---|---|---|---|---|
| R1 | 2026-11-30 | S1 | `dc662cd` | Pass, but with workarounds the skill doesn't spell out | F1 to F8 below | F1–F8 in the R2 changes |
| R2 | 2026-11-30 | S1 | R2 changes (uncommitted) | Pass. Matches the author's preferred README in structure | F9 to F13 below | All in the R2 changes |

### R1 findings (S1, KV v2 module)

Ran in the authoring session with the skill loaded by hand, so triggering wasn't tested. Interview: one round, the author answered the auth question and accepted defaults for the rest. Output: README with one Mermaid flowchart. Quickstart HCL passes `terraform init`, `validate` and `fmt -check`. Not run against a real Vault, and Mermaid syntax not checked (`mmdc` not installed).

| # | Finding | Proposed fix |
|---|---|---|
| F1 | Step 6 requires a draw.io figure for every subject. For a single-resource module with no flow it adds nothing, and the checklist assumes an embedded `.drawio.svg` | Make draw.io optional for modules: default off when there's no multi-step flow, ask in the interview. Make the checklist item conditional |
| F2 | No guidance for variables that are declared but no resource uses (4 of 15 here). Handled with an ad-hoc "Inputs that have no effect yet" section | In step 2, list unused variables. Add an optional template section for them |
| F3 | Modules have no provider block, and the skill doesn't say how the quickstart authenticates. The author wanted auth shown generically | Add an interview question on how the reader authenticates. Template: an empty `provider {}` block plus environment variables, with a generic HCP Terraform note. Never put credentials in HCL |
| F4 | A hardcoded credential and state files in the example caller went unflagged by the skill | In step 2, scan callers and examples for credentials and state files, warn the author, and never copy values into the doc |
| F5 | The real module already had an uncommitted README and `diagrams/`. The skill would have overwritten them without asking | Before writing, check for an existing README or diagrams and ask whether to overwrite, merge or write alongside |
| F6 | The clean-up step didn't warn that destroying a stateful resource deletes its data | Template prompt: say what data `destroy` loses |
| F7 | Checking the quickstart (`init`, `validate`, `fmt`) was ad hoc | Add it to step 7 as a required check, when Terraform is installed |
| F8 | Vault CLI version requirement (`-mount` needs 1.11 or later) caught only on the checklist pass | Add a checklist item: CLI flags used in the doc match the stated tool version |

**Author feedback on R1:** the author preferred a README written earlier in a separate session over R1's output. The preferred README is short (728 words vs R1's 1,511), with no Terraform primer or walkthrough. It has: purpose and gotcha, then a draw.io inputs → resources → outputs figure, then What it creates, Usage, gotcha subsections, Inputs that have no effect yet, and Requirements, Inputs and Outputs tables in terraform-docs order. That changed the R1 fixes: the default reader became "knows Terraform, new to this module", the module template follows that structure, and F1 became "modules get a draw.io module figure, Mermaid optional" instead of "draw.io optional".

### R2 findings (S1 rerun with the R1 fixes)

Same subject and interview answers as R1. Output: 803-word README in the template's order, plus `diagrams/kv-v2-secrets-engine.drawio`. The Usage HCL passes `init -backend=false`, `validate` and `fmt -check`, using a locally cached provider because the registry was unreachable. The checker reports 0 errors and 0 warnings. Caveat: the module figure is `examples/module-io.drawio`, which was built from this same module. Laying out a figure for a new module is untested until S2.

| # | Finding | Proposed fix |
|---|---|---|
| F9 | No `drawio` CLI on the machine, so there's no `.drawio.svg` and GitHub shows a link instead of the figure. The preferred README had an embedded SVG | **Fixed:** the author installed draw.io desktop (`brew install --cask drawio`), and the README lists it under optional tools. The skill already falls back to a link when the CLI is missing |
| F11 | The first real render showed every label in a serif font, because Inter isn't installed. GitHub shows SVGs as images, which can't load web fonts, so readers would see the same | **Fixed:** all style strings use `Inter,Helvetica Neue,Helvetica,Arial,sans-serif`, and the checker warns on any font without a fallback |
| F12 | The module figure's legend box repeated the dashed box's own "No effect yet" title | **Fixed:** removed from the pattern and the example |
| F13 | The module ended up with both `.drawio` and `.drawio.svg`, two copies that drift apart once either is edited. The preferred README keeps one file | **Fixed:** after a successful export the skill deletes the `.drawio` and keeps the `.drawio.svg`, which embeds the full diagram. The checker now reads `.drawio.svg` files |
| F10 | The unused-input search counted `var.secrets` as used, because its own `validation` block references it | Step 2 now ignores references inside a variable's own block |

