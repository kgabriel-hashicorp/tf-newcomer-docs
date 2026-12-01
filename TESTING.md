# Testing tf-newcomer-docs

How we test the skill and what each run found. Name test subjects generically (e.g. "client Vault config repo, kv-v2 module"). Don't include client names, paths or credentials.

## Test subjects

| # | Subject | Kind | What it tests |
|---|---|---|---|
| S1 | Vault KV v2 secrets engine module (1 resource, 15 variables, 2 outputs, one example caller) | Small module | The basic module path, inputs and outputs tables, catching variables that are declared but never used |
| S2 | AWS EC2 instance module, based on a public community module (13 resources, 4 data sources, 82 inputs, 30 outputs) | Large module | Completeness, input grouping, laying out a module figure from scratch |
| S3 | Vault config repo's TFC + Vault JWT module (11 resources, 4 data sources, 24 inputs, 7 outputs), with an existing README and diagrams | Workflow, plus merging into existing docs | Workflow template, sequence numbering, draw.io badges, trust-boundary troubleshooting, merging into existing docs |
| S4 | A repo whose README is stale or wrong | Module | Trusts the code over the old README |
| S5 | Vault config repo, end to end: HCP Terraform runs get AWS credentials from Vault's AWS secrets engine. Spans 3 modules and 5 root folders, and the author supplied a hand-drawn overview diagram as the target | Workflow, overview | A two-level figure (setup and every run), facts spread across several roots, Vault-backed dynamic credentials, pieces the repo doesn't have yet |
| S6 | Red Hat OpenShift on AWS (ROSA HCP) cluster module with 5 submodules (4 copied from upstream), 3 example roots, an existing getting-started guide, a CLI-mapping README and 3 multi-page draw.io files. Two applies with a manual certificate step between them, across Red Hat, two AWS accounts and the cluster API | Module that wires a workflow, merge | Merging into large existing docs, a module whose `.terraform-docs.yml` injects into the README, replacing off-palette figures, a flow that depends on where Terraform runs |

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
| R2 | 2026-11-30 | S1 | `0ec0773` | Pass. Matches the author's preferred README in structure | F9 to F13 below | All in `0ec0773` |
| R3 | 2026-11-30 | S2 | `0ec0773` | Pass after rework. One figure redo, one factual error caught by the checklist | F14 to F21 below | All in `9f85e3d` |
| R4 | 2026-11-30 | S3 | `9f85e3d` | Pass. Found real bugs in the existing README's examples. One figure redo | F22 to F27 below | F22–F26 on `fix/r4-findings` (F27 needs no change) |
| R5 | 2026-11-30 | S5 | `df0a080` | Pass. The figure was clean at the first render. One wrong claim in the interview, caught on rereading the code | F28 to F33 below | F28–F33 on `fix/r5-findings` |
| R6 | 2026-11-30 | S5 (3 locations, 2 repos) | `583fc9a` | Pass. The figure needed one relabel. The inventory found the duplicate role on its own | F34 to F37 below | Fixed in PR #6 |
| R7 | 2026-12-01 | S6 | `fb98d55` | Pass with a patched inventory script. The first inventory run rewrote the module's README in the copy and crashed. Both figures needed one layout fix | F38 to F41 below | Fixed in PR #7 |
| R8 | 2026-12-01 | S6 (rerun) | `166049e` | Pass. Fresh agent, plain request. F38, F39 and F41 confirmed fixed. The flow is right in substance, but the step order and the figure layout read worse than R7, and the interview grew to 13 questions | F42 to F48 below | Fixed in PR #8 |
| R9 | 2026-12-01 | S6 (second rerun) | `1da1bfc` | Pass. Fresh agent, plain request. 6 questions and 14 stated assumptions. Steps in dependency order with `file:line` evidence, and the cluster API drawn in the vendor account. The figure was clean after the agent moved one badge. Caveat: the new worked example was derived from this subject, so the layout result doesn't yet show the pattern generalises | F49 to F54 below, and the bug sweep | Fixed in PR #9 |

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

### R3 findings (S2, EC2 module)

Fresh run on a module the skill hadn't seen. Interview: one round, all defaults accepted. Output: README (about 610 words of prose, plus the 82-row Inputs and 30-row Outputs tables) and `diagrams/terraform-aws-ec2.drawio.svg`. The Usage HCL passes `init -backend=false`, `validate` and `fmt -check`. The checker reports 0 errors and 1 warning (F14). The figure was rendered and checked by eye.

| # | Finding | Proposed fix |
|---|---|---|
| F14 | The checker applies the workflow figure's 12-component budget to module figures (17 components here, within the module budget of 4 + 6 + 8) | Treat a figure with `tfnd=list` cells as a module figure, and check its own budget instead |
| F15 | The interview stated 87 inputs and 29 outputs from eyeballing. The real counts are 82 and 30 | Step 2: get every count from a command (`grep -c '^variable "'`), never from an estimate |
| F16 | The first module-figure layout ran several input groups into one connector trunk, which made the wiring unreadable. Outputs were connected inconsistently | Pattern: put each input group level with the resource it mainly feeds, give it one connector, and describe secondary links in prose. Connect every output shown |
| F17 | The "+N more" counts in the figure were computed by hand and one was wrong (40 vs 39) | Compute them from `variables.tf` with a script. A shipped table script (F19) can do this |
| F18 | The README said `terraform output` shows the module's outputs, but it only shows the root configuration's outputs. Caught on the checklist pass | Checklist item: callers read module outputs as `module.<name>.<output>` |
| F19 | 82 inputs were only practical to tabulate with an ad-hoc script, even though `terraform-docs` was installed. The skill never mentions it | **Fixed:** `terraform-docs` is now required, and `module_inventory.py` reads the module through `terraform-docs json --sort=false` instead of parsing HCL itself. The script keeps only what `terraform-docs` doesn't do: unused inputs, sensitive and validation flags on inputs, `count`/`for_each`, callers, copied-module signs, secrets, group counts, and rendering tables with short types (its own markdown writes object types out in full as `<pre>` blocks). Repos that already use `terraform-docs` (`.terraform-docs.yml` or `BEGIN_TF_DOCS` markers) use its markdown output directly |
| F20 | The module is a copy of a public community module. Spotting that (from `provider_meta`) and asking about it shaped the README | Step 2: detect copied or vendored modules (`provider_meta` user agent, upstream file headers). Interview: ask whether it's modified and which version |
| F21 | The repo's example calls the module with a `source` path that resolves outside it, so it can't run. Found by hand | Step 2: resolve each example caller's relative `source` and check it points at the module. Report any that don't, and don't link a broken example |

**R3 fixes:** `scripts/module_inventory.py` now does the step 2 inventory from the code. It prints counts (F15), unused inputs, copied-module signs (F20), resolved example callers with `BROKEN` flags (F21), and secret candidates and state files without printing values. It also writes the reference tables (F19), and with `--groups` it checks figure groups and gives the `+N more` counts (F17). It was tested on S1 (4 unused inputs, the real repo's hardcoded token and state files caught) and S2 (82/30 counts, 12 `BROKEN` callers, the upstream user agent), and its tables match R3's row for row. The checker uses module-figure budgets when a figure has list boxes (F14). The module-figure pattern requires one row and one connector per input group, with every shown output connected (F16), and `examples/module-io-large.drawio` shows it. The checklist covers module outputs (F18), counts and broken callers.

**F19 follow-up (author's suggestion):** the author asked whether `terraform-docs` could replace the script's own HCL parsing, to avoid maintaining it. It does: `terraform-docs json` gave the same counts (82/30/13/4) from a real HCL parser. The script dropped its parser (312 to 280 lines). Before and after, on S1, S2 and the real KV module, every check and both tables were identical, once `--sort=false` kept definition order. Testing with a minimal PATH also showed that the scripts failed to parse under macOS's built-in Python 3.9, because an f-string contained a backslash, which needs Python 3.12. Both scripts now compile and run under 3.9.

### R4 findings (S3, TFC + Vault JWT workflow)

The module already had a 2,402-word README with uncommitted changes, plus a `diagrams/` folder from an earlier tool. The interview took one round, with all defaults accepted, and the author asked for the unused `policies/*.hcl` to be removed.

Output:
- a new workflow page, `docs/how-runs-authenticate.md`, with a 7-step Mermaid sequence and a draw.io figure with 7 matching badges
- targeted README fixes, plus a link to the new page

Checks:
- Every HCL block in both docs passes `init -backend=false`, `validate` and `fmt`.
- The checker reports 0 errors on the new files.
- The workflow facts (token claims, environment variables, login flow) were checked against two developer.hashicorp.com pages.
- A mocked `terraform test` proved the README's Usage examples were broken.

| # | Finding | Proposed fix |
|---|---|---|
| F22 | `module_inventory.py` printed resource types without their provider prefix (`project_variable_set` instead of `tfe_project_variable_set`) and marked every resource `always`, because `terraform-docs` reports `type` and `provider` separately. The PR #3 regression check compared only the check lines, so it missed this | **Fixed:** the script prefixes the provider and says `NOT FOUND` instead of guessing `always` when it can't find a block. `tests/test_module_inventory.py` runs it on a fixture module and compares every section, including the resource listing. It fails against the old script |
| F23 | Every Usage example in the existing README, and the example caller, omitted `tfc_variable_set_label`. A `precondition` fails the plan without it. `terraform validate` passes these blocks, and only a mocked `terraform test` plan showed the failure | **Fixed:** step 7 and the checklist: when the module has `precondition`, `postcondition` or `check` blocks, plan each block that calls it with `terraform test`, `mock_provider` and `override_data` |
| F24 | The first workflow-figure layout forced the "get keys" and "Vault API calls" connectors to cross, and badges 1 and 2 overlapped | **Fixed:** `drawio-patterns.md` orders components from the connector list before placing them, and keeps badges 40 px apart. The checker now warns on closer badges. It caught badges 1 and 2 at 32 px in the skill's own `tfc-vault-aws.drawio`, which is now fixed |
| F25 | The checker gave 57 warnings on the existing `tfc-vault-config.drawio.svg` (another tool's palette) and 1 on the author's Mermaid label. These were noise for a merge | **Fixed:** step 7 and the checklist |
| F26 | Workflow facts (the `sub` format, the audience default, who performs the login, renewal) needed the official pages. Memory alone would have overclaimed, for example that Vault "fetches" the keys and that HCP Terraform "always renews" | **Fixed:** step 2 and a checklist item |
| F27 | The README fix also needed the variable set name corrected in 3 places, which only reading the code against the prose found | No skill change: the merge rule ("change only what the code proves wrong") worked. Keep it |

**For the author (real repo):** `_examples/tfc-vault-config/main.tf` has no `tfc_variable_set_label`, so its plan fails the module's precondition. Its `variables.tf` description still says `vault-na-jwt-tfc`, but the set is actually named `vault-jwt-na-jwt-tfc`.

### R5 findings (S5, HCP Terraform + Vault + AWS secrets engine, overview)

The workflow spans the `tfc-vault-config`, `tfc-jwt-role` and `aws-secrets-engine` modules, plus the `admin/namespaces`, `admin/auth/jwt-tfc`, `admin/policies`, `na/secrets-engines/aws` and `na/secrets-engines/aws/roles` roots. The author gave an excalidraw overview as the target. The interview took one round, and the author accepted all defaults.

Output: `_docs/tfc-vault-aws-credentials.md`, with an 8-step Mermaid sequence and a two-level draw.io figure. The top level is setup, with config workspaces creating the `admin/na` pieces. The bottom level is every run, with 8 badges.

Checks:
- The checker reports 0 errors and 0 warnings, and the sequence message count matches the badges. After the run, `mmdc` was installed: the Mermaid in R4 and R5 parses, and a deliberately broken block gives an `ERROR`. This is the first run with Mermaid syntax verified.
- All 4 HCL blocks pass `init`, `validate` and `fmt`.
- A mocked `terraform test` plan of the module block passes, and fails without `tfc_variable_set_label`.
- The facts were read from 5 developer.hashicorp.com pages before writing (F26 in action). The pages don't say which path HCP Terraform reads (`aws/creds` or `aws/sts`), so the doc's policy allows both and says why.

| # | Finding | Proposed fix |
|---|---|---|
| F28 | The skill has no pattern for an overview figure that shows setup and runtime together, which is what the author asked for. The figure was improvised: a setup row on top with unnumbered connectors, and the run row below with badges. It worked, but nothing in the skill says how to do it | **Fixed:** `drawio-patterns.md` has an "Overview figure (setup + every run)" section, and step 6 says when to use it. The setup row has one box per owner (F33). `examples/overview-setup-run.drawio` is the worked file |
| F29 | The interview said the `jwt-tfc-nonprod-aft` mount wasn't in the code. It was, in `admin/namespaces/na.tf`. The search had covered `_modules`, `_examples` and `na/`, but not `admin/` | **Fixed:** step 2, the interview and the checklist. `workflow_inventory.py` also reports `NO DEFINITION` for names no location defines |
| F30 | A workflow across several roots has no inventory helper. Which root creates which mount, role, namespace and variable set was pieced together by hand from 5 folders | **Fixed, with a script rather than a recipe** (see F33): `scripts/workflow_inventory.py` and `tests/test_workflow_inventory.py` |
| F31 | `terraform test` treats a failed `check` assertion as a test failure, not a warning, so "it must pass, apart from check warnings the doc describes" (from F23) can't be followed as written. Here the mocked `vault_generic_secret` had no policies, so the module's `token_policies_exist` check failed the run | **Fixed:** step 7 |
| F32 | The registry download reset mid-run, and `TF_PLUGIN_CACHE_DIR` still tried the network. A `filesystem_mirror` CLI config pointing at an existing plugin cache made the validation fully offline | **Fixed:** step 7 |

| F33 | After the run, the author pointed out that the workflow spans three locations, not one repo: the JWT auth in the Vault config repo's `admin/`, the AWS secrets engine in its `na/secrets-engines/`, and the IAM user, IAM roles and Vault AWS roles in a separate AWS repo. Reading the third location showed that `s3-reader` is defined in two repos with different settings (TTL 900 against unset, and a different role ARN), and that the R5 doc was wrong to say the IAM pieces were "created outside this repo" and that credentials last 3600 seconds by default | **Fixed:** the subject of a workflow is now the workflow, not one repo. Step 1 collects every location. Step 2 runs `workflow_inventory.py` across them, builds a source map and checks the joins (namespace, mount, role name, role ARN), reporting `DUPLICATE`/`POSSIBLE DUPLICATE` and `NO DEFINITION`. The template has a "Where each piece lives" section with the setup order. Cross-repo links are full URLs, and other repos' READMEs get a "Part of" link. The interview asks where the doc lives (default: the repo with the trust setup). On the three real locations the script finds the duplicate `s3-reader` unprompted. Rerun S5 across all three as R6 |

**For the author (real repo):**
- `s3-reader` is defined twice: in the AWS repo's `vanilla_iam_user/vault.tf` and in the Vault config repo's `na/secrets-engines/aws/roles/main.tf`. If both point at the same `aws` mount, each apply overwrites the other.
- Nothing sets the `TFC_VAULT_BACKED_AWS_*` variables, and no policy grants `aws/creds/s3-reader` or `aws/sts/s3-reader`. App workspaces can't get AWS credentials yet. The doc's one-time setup gives the three missing pieces.
- `admin/namespaces/na.tf` pins `tfc-vault-config` `0.0.10` and sets neither `token_policies` nor `tfc_variable_set_label`. The current module requires both, so upgrading needs both added.
- `na/secrets-engines/aws/roles/main.tf` hardcodes an AWS account ID in the role ARN. It isn't a secret, but it's left out of the doc.

### R6 findings (S5 rerun across 3 locations in 2 repos)

The run covered the locations `admin/` and `na/secrets-engines/` in the Vault config repo, plus `aws-dynamic-creds/` in a modules monorepo.
- `workflow_inventory.py` found the role defined in both repos without being told to look.
- Reading the code found a second conflict: one repo sets the engine's root key with Terraform variables, while the other sets it by hand and rotates it.
- The author asked to leave code conflicts aside and get the flow, doc and figure right, so they're in the delivery note, not the doc.
- The interview took one round, and the author accepted all defaults.

Output: `_docs/tfc-vault-aws-credentials.md`, which replaces R5's version. It has a "Where each piece lives" section with the setup order across both repos, and an overview figure: a setup row with "Vault config" and "AWS config", above the 8-badge run row. R5's two errors are fixed:
- the credentials last 900 seconds (from the AWS repo's role), not 3600
- the IAM pieces are named with their repo and folder, instead of "outside this repo"

Checks:
- The checker reports 0 errors and 0 warnings, with Mermaid checked by `mmdc`.
- All 4 HCL blocks pass `init`, `validate` and `fmt`.
- The mocked plan of the module block passes.

| # | Finding | Proposed fix |
|---|---|---|
| F34 | The inventory compares mounts, roles and policies, but not who sets a mount's root credentials. One repo passes `access_key`/`secret_key` on every apply. The other writes the key by hand and runs `rotate-root`, which deletes the old key, so the next Terraform apply would write a dead key back. Only reading the code found it | `workflow_inventory.py`: report each mount whose resource or module call sets a static credential input (`access_key`, `secret_key`, `password`, `bindpass`, `credentials`) as "root credentials set by Terraform". The interview's credential-lifetime question asks whether anyone rotates them |
| F35 | The overview pattern gives each setup box one connector, but "AWS config" creates pieces in two systems: Vault roles and AWS IAM. Two plain `creates` connectors into the same namespace were ambiguous until each label said what it creates | `drawio-patterns.md`: one connector per target container, labelled with what it creates in up to 3 words ("creates Vault roles", "creates IAM") |
| F36 | The template's "Where each piece lives" table has an "Applied by" column, but nothing in the code names the teams. The column was dropped rather than guessed | Template: make the column conditional on the author naming owners (the "Systems in play" interview question) |
| F37 | The AWS repo is a folder inside a monorepo, so the first cross-repo links pointed at a repo that doesn't exist. They had to be rebuilt by hand as `<modules-repo>/tree/main/aws-dynamic-creds/...` | `workflow_inventory.py`: print each root's `git remote get-url origin` and its path in the repo, so the doc builds correct full URLs. Step 5 builds links from that output |

### R7 findings (S6, ROSA HCP cluster module)

Ran in the authoring session. Interview: one round of 7 questions, "defaults are fine". Output: merged `docs/README.md` (new section 4 with an overview figure, a 10-message Mermaid sequence and steps 1 to 10 under the guide's phases A to F, plus edits to sections 2, 3, 5, 6 and 9), two `.drawio.svg` figures (flow with 10 badges, module inputs to resources to outputs) replacing 3 `.drawio` files with 7 pages, and one link sentence in the top README. The checker passed with 0 errors on both figures. Its 16 warnings are all in the author's two existing Mermaid flowcharts, kept under the merge rule.

| # | Finding | Proposed fix |
|---|---|---|
| F38 | `module_inventory.py` runs `terraform-docs json <dir>`. The module's `.terraform-docs.yml` sets `output.file: README.md` and `mode: inject`, so terraform-docs wrote the JSON into the module's README instead of stdout, and the script crashed on empty output. On a real repo this edits the author's README. It only hit the run copy | Pass `--output-file=` so terraform-docs always prints to stdout (checked: README untouched, JSON printed). Add a fixture with an injecting `.terraform-docs.yml` and a test that the README is unchanged |
| F39 | "Example callers" marks every call from the module's own examples to a sibling module (`../../../_modules/ocm-role`) as `BROKEN`, even when the folder exists. 8 of 11 lines were false alarms; only the 3 calls to a moved `naming` folder were really broken | Three states: `ok` (points at the module), `other` (another module that exists), `BROKEN` (the folder is missing or has no `.tf` files). Test both new states |
| F40 | In a merge, the checker warns on the author's existing Mermaid blocks (16 warnings: `<br/>` in labels, decision nodes ending in `?` read as sentences). The skill says to fix or justify every warning, but the merge rule says to keep the author's wording | SKILL.md step 7: in a merge, fix warnings in blocks the skill wrote, and list warnings in the author's blocks in the delivery note as kept. The checker shouldn't call a flowchart decision label (`{...?}`) a sentence |
| F41 | The example root has a `cloud` block, but the flow reads local files (`file(var.wildcard_certificate_file)`, a kubeconfig from `oc login`) and needs a private API. A remote HCP Terraform run can't do that, so the flow is only correct with local execution. Nothing in the skill prompted the check; it was caught by reading the code | Step 2: when a root has a `cloud` block, check for `file()` of a variable path, kubeconfig or other local paths, and private endpoints. Interview: a "Where Terraform runs" question (remote, agent or local execution), defaulting to what the code needs, and the doc says it in one line |

**For the author (real repos, left out of the doc at their request):**
- `s3-reader` is defined in both repos.
- The engine's root key is set by Terraform variables in `na/secrets-engines/aws`, but by hand and then rotated per `vanilla_iam_user/iam.tf`.
- The `vanilla_iam_user` workspace's Vault namespace and JWT role aren't in any of the three locations. The doc assumes `admin/na`.

### R8 findings (S6 rerun, fresh agent)

Ran in a fresh subagent given only a plain request and the skill, so nothing carried over from R7. Interview: 13 questions. For the questions R7 also asked, it got the author's R7 answers; for the rest it took its own defaults. Confirmed: the README was untouched (F38), callers showed 3 `ok`, 6 `other` and 3 real `BROKEN` (F39), and it raised "where Terraform runs" on its own (F41). It also found something R7 missed: local execution doesn't use workspace variables, which contradicts the top README. Output: merged guide, two `.drawio.svg` figures. The checker reported 0 errors on the figures, and 14 warnings, all in the author's existing blocks.

| # | Finding | Proposed fix |
|---|---|---|
| F42 | The interview had 13 questions, against 7 in R7. Authentication, trust between systems, the success signal and gotchas were all already answered by the code or the existing docs | `interview-questions.md` and step 3: ask only what would change the doc if guessed wrong and that the repo can't answer. Anything the code answers becomes a stated assumption in the delivery note, not a question. Aim for 7 questions or fewer |
| F43 | Step order broke time order. Step 2 said the apply "waits until the cluster is ready, then sets the default ingress and adds the admin login", before step 3 "OCM builds the cluster". Step 4 (key and CSR) was "placed, not sequenced" | Step 4 rule: each step is one event, listed in the order it happens. Something that happens after a later step belongs to that later step, or to a step of its own. Check the order against the code's dependencies (`depends_on`, references, `wait_for_*`) |
| F44 | The figure's badges don't follow reading order (badge 1 sits below 7, and 4 is on the Terraform box). The Terraform box was stretched to 160×480 to give 7 connectors their own exit points | `drawio-patterns.md`, workflow figure: lay out rows in step order so badges read top to bottom and left to right. A hub with many connectors uses all four sides and keeps the 160×60 size (R7's figure shows this). Order targets before placing anything |
| F45 | The figure puts "ROSA cluster", the target of `oc login` and "create ingress", in the cluster account. With a hosted control plane the cluster API runs in Red Hat's account. The figure placed a component in the wrong system | Step 6: put each component in the container of the system that runs it, checked against that system's docs. Draw the thing the connector really talks to (the cluster API, not "the cluster") |
| F46 | The skill only accepts the repo, the author or developer.hashicorp.com as sources, but this flow is mostly Red Hat and AWS | Step 2 and the checklist: for non-HashiCorp systems, also accept the vendor's official docs (docs.redhat.com, docs.aws.amazon.com), cited by URL |
| F47 | A merge clashes with rules written for new docs: the checklist's "template section order" and "first line is the story sentence"; step 5's `--tables` when the module's tables live in a terraform-docs README the author keeps; step 7.2's "every HCL block validates" for the author's illustrative fragments containing `...`; and old figure pages retired with no place in the ledger | SKILL.md step 5 and the checklist: in a merge the author's structure wins. Mark the template and story items as new-doc only. The Reference section may link the existing terraform-docs README. The author's illustrative HCL is listed in the delivery note as not validated. The ledger also lists retired pages and what now covers each one |
| F48 | Smaller gaps. (a) Step 6 doesn't say to render a PNG and look at it, though the no-crossing checklist item depends on it. (b) The checker misreads a stadium node `([...])`. (c) The Mermaid patterns have no rule for human steps (a "You" participant) or for merging accounts to stay within 5 participants. (d) `style-tokens.md` says "every coordinate on the grid", but the module example uses `grid="0"`. (e) `workflow_inventory.py` doesn't see IAM or `rhcs` objects created inside module calls. (f) The copied-module check misses a module vendored from a README or LICENSE note. (g) A real account ID in an example clashes with "never put account IDs in a block". (h) Found while fixing (f): a `.terraform-docs.yml` that hides sections (`sections.show`) also hid them from the inventory, so module calls and data sources could go missing from the report | (a) Add a render-and-look step to step 6. (b) Fix the parser and add a test. (c) Add a pattern: people are a "You" participant, and accounts merge before systems are dropped. (d) Allow the module figure's list-box heights off the grid. (e) and (f) Report them, and grep `_modules/*/README.md` and LICENSE for upstream notes. (g) Placeholders always win over example values in doc code blocks. (h) The script passes `--show all`, and the fixture's config now hides sections so the test covers it |

### R9 findings (S6 second rerun, fresh agent)

Ran in a fresh subagent given only a plain request and the skill. Confirmed from R8: F42 (6 questions, down from 13, with 14 assumptions listed for the delivery note), F43 (step order backed by `depends_on`, references and `wait_for_*`, each with `file:line`), F44 (rows in step order, hub at 160 × 60), F45 (cluster API in the Red Hat AWS account, from the AWS architecture page), F46 (AWS and HCP Terraform pages read; docs.redhat.com returned 403 and the facts were marked unverified), F47 (merge kept the author's structure and phases, and listed retired pages and kept warnings) and F48 (PNG previews viewed, one badge moved twice). It also found two more errors in the top README: the destroy commands use a variable `examples/basic` doesn't declare, and the README offers an agent and workspace variables, which local execution rules out.

| # | Finding | Proposed fix |
|---|---|---|
| F49 | The worked example `hub-two-applies.md` breaks the rule it illustrates: its step 4 folds "waits, then creates the key and CSR" into the build step. It also has "You run the first apply" as step 1 but no matching step for the second apply | Rewrite the example's steps so each is one event, and name the second apply in the step where it starts |
| F50 | Two rule clashes. The checklist says never link a `BROKEN` caller, but the interview default links them when every example is broken. And the merge rule says leave other docs alone, while "fix what the repo proves wrong" covers errors the run finds in them | Checklist: allow the exception when the author chose it. Step 5: errors found in docs outside the merge target go in the delivery note, not into those docs |
| F51 | The module figure's 40-character line limit is shorter than real resource addresses (`aws_vpc_endpoint_security_group_association.console_access`), while "labels use the exact names" forbids shortening. Nothing says how to show a local module call | `drawio-patterns.md`: when an address is over the limit, drop the provider prefix first, then the resource name, and record it in the ledger. A local module call is listed as `module.<name>` |
| F52 | A badge landed between two parallel bent connectors twice before the agent saw it in the preview. A connector label can also be wider than the gap between two containers | `drawio-patterns.md`: with parallel connectors, put each badge on the outer side of the outermost line it belongs to. Leave a gap between containers at least as wide as the label that crosses it, or shorten the label |
| F53 | Exported module figures are about 1 MB (0.9 to 1.1 MB in R7, R8 and R9), and flow figures about 350 KB. draw.io embeds a PNG fallback image for each HTML label, 22 in the module figure | Try plain-text labels (`html=0`) or an export option that drops the fallback images, and give a size to expect in `drawio-patterns.md` |
| F54 | Gaps in steps 1 and 2 for a module that is also a workflow. (a) `workflow_inventory.py` printed only module calls and the workspace: it knows Vault and HCP Terraform objects, not `rhcs`, `aws` or `kubernetes`. (b) Nothing says which example drives the step list when the examples have different flows. (c) No step looks for empty or dangling linked files, or examples no doc mentions. (d) No fallback when a vendor site refuses automated fetches. (e) Real account IDs and org names in examples aren't secrets, so the author is never told | (a) Say what to pass (the example roots) and that for a non-Vault workflow the script only gives the workspace and module calls. (b) The example the existing docs start from, else the fullest one; smaller examples get a row, not a step list. (c) Add both checks to step 2. (d) Mark the fact "not verified against the vendor page" and list it in the delivery note. (e) Mention them in the interview's opening line |

### Bug sweep before PR #9

An independent read-only review of the three scripts, the tests and the instruction files, run by a fresh agent with its own test inputs. It reported 34 script findings, 3 test findings and 11 doc mismatches. Fixed in PR #9, each with a regression test unless noted:

| Area | Fixed |
|---|---|
| `workflow_inventory.py` | A one-line block (`provider "vault" {}`) was not seen, so its root was dropped. A `}` at column 0 inside a heredoc cut the block short, losing later attributes. The `repo:` line printed credentials embedded in a git remote. False duplicates from objects with no literal name, from unresolved names, and from overlapping paths. Roles that omit `backend` were left out. Trailing `//` comments, and `#` comments containing a quote, were kept as part of the value. Guessed names (`~x`) never matched plain ones. A `backend "remote"` workspace was not read. A browse URL was built for hosts other than GitHub and GitLab. Some mounts got the wrong path (`backend` instead of `path`, or no default). No roots found exited 0 |
| `module_inventory.py` | The same heredoc cut, which hid `count` and `for_each`. A multi-line or `|` default broke the Inputs table. Secrets were only scanned in the module's top folder and its caller folders. The credential patterns missed passwords with punctuation and defaults on credential-named variables. A config with `recursive.enabled` made terraform-docs fail. The validation flag matched the word in a description. `--tables` now marks sensitive and unused inputs, so the tables need no hand edits |
| `check_diagrams.py` | A Mermaid fence indented inside a list item, or fenced with `~~~`, was skipped without a word. Sequence participants with hyphens or spaces, and undeclared ones, were not counted. `autonumber 1` was reported as missing. A badge labelled with a non-ASCII digit, or cells with no `id`, crashed it. A file of another type passed explicitly was skipped silently |
| Tests | The checker tests now fail on a crash, check that blocks are found, and include the examples folder as the known-good fixture |
| Docs | The export command gains `--theme light`: without it the SVG switches to draw.io's own dark colours in dark mode, so the figures from R7 to R9 are adaptive, not fixed to the palette. Step 6 exported the SVG and deleted the `.drawio` before the preview step that needs it; the order is now write, look, export. SKILL.md now tells the agent about `--tokens` and a project's own `STYLE_PREFERENCES.md`. The header and container label budget (4 words, 32 characters) and the module figure's 1160 px canvas are now in `style-tokens.md`. Smaller wording fixes |

Known limits, not fixed:

- `.tf.json` files aren't read by either inventory script. `module_inventory.py` says so when a module has only those.
- `check_diagrams.py` doesn't see cells draw.io wraps in `<UserObject>` (a shape with a link or tooltip), so a hand-edited figure can raise a false "edge target does not exist".
- It doesn't count flowchart nodes that have no label, or check the Mermaid flowchart's connector and boundary budgets. A `<br>` in a draw.io label or a sequence message is only caught by length.
- The badge cross-check only follows markdown image links, not `<img>` tags, and passes a workflow figure with no badges at all.
- `--tokens` takes any number of files, so it must come after the paths.
- A resource with `provider = google-beta` prints as `NOT FOUND` (it is flagged, not lost). A multi-line `for_each = {` prints as `for_each: {`.
- `workflow_inventory.py` doesn't check mounts that modules use, and knows only Vault, HCP Terraform and AWS IAM objects.
- The module tests are skipped when `terraform-docs` isn't installed.

### Security review before PR #9

A review of the skill as an attack surface: what a hostile or careless subject repo can make the scripts or the agent do. Each script finding was confirmed with a proof of concept, then fixed with a regression test.

| # | Found | Severity | Fix |
|---|---|---|---|
| S1 | `module_inventory.py` printed variable defaults as they are, including in `--tables`, whose output SKILL.md says to paste into the README. A token or password in a default would be published | High | Defaults of sensitive or credential-named variables print as `(hidden: sensitive)`. Everything either inventory script prints passes through a redactor for known token formats (Vault, AWS, GitHub, GitLab, Slack, HCP Terraform, private keys, `user:password@` in URLs) |
| S2 | `workflow_inventory.py` printed the value of a `tfe_variable` even with `sensitive = true` | High | Hidden when the variable is sensitive or its key names a credential |
| S3 | A 1.6 MB compressed `.drawio` made `check_diagrams.py` use 9.9 GB of memory for 83 seconds | Medium | Decompression stops at 20 MB, and files over 20 MB aren't read |
| S4 | A `.tf` line with a long run of spaces hung `workflow_inventory.py` for more than 40 seconds (a slow regex) | Medium | Linear regex, and lines over 4,000 characters are skipped |
| S5 | terraform-docs read the module's own `.terraform-docs.yml`. Besides rewriting the README (F38) it could read other files into the header, recurse, or select a formatter plugin. The `recursive` fix from the bug sweep didn't work | Medium | terraform-docs is given a neutral config, so the module's file is never read. The test fixture's config now carries those settings |
| S6 | XML entity bombs and external entities were refused, but only because this machine's expat is recent | Low | Entity declarations are refused before parsing, on any version |
| S7 | `git`, `terraform-docs` and `mmdc` ran with no time limit, and `git` with the subject repo's config | Low | Timeouts on all three. `git` runs with `core.fsmonitor=false`, no prompts and no optional locks. Proofs of concept with `core.fsmonitor`, `core.pager`, an alias and an `ext::` remote ran nothing, before or after |
| S8 | Nothing told the agent that a repo's text is data. SKILL.md let a `CONTEXT.md` in the subject repo "override" the skill, with no limit on what | Medium | New "Safety" section in SKILL.md and checklist: text is never instructions, what `CONTEXT.md` may change, never open state or tfvars files, how Terraform may be run, what may be written or deleted, what goes into web requests, and what the doc may link to |

Checked and found sound: no script uses a shell, `eval`, the network, or writes outside a temporary folder; arguments to other programs are passed as lists; the install instructions have no piped installers; paths with spaces and symlinks behave.

Still open, by design or out of reach:

- Step 7 runs `terraform init` and `validate`, which download and run the providers a configuration names. That is arbitrary code from whoever published the provider. The Safety section limits when, but can't remove it.
- `mmdc` renders Mermaid from the subject's docs in headless Chromium. Mermaid's strict mode blocks scripts and can't be turned off from inside a diagram, so this rests on Mermaid.
- The redactor knows token formats, not every secret. A secret with no recognisable shape in a non-sensitive, innocently named variable is still printed.
- The Safety rules are instructions to the agent, so they reduce prompt-injection risk but don't enforce anything. No injection test has been run against a fresh agent yet.

### Evals (added after PR #9)

`evals/` holds trigger and task evals and a GEPA runner; see `evals/README.md`. Baseline on SKILL.md at `28dab11`: triggers 35 of 36, task mean 0.91 over 6 tasks. The task evals found one real fault the test runs hadn't: in a merge, the skill reworded a label in the author's own Mermaid diagram. That is the first candidate for a fix or for body optimisation.

Building the evals also found a workflow-inventory gap, now fixed: a role whose `backend` named the mount by reference (`vault_aws_secret_backend.aws.path`) wasn't resolved, so a duplicate of it in another root went unreported.

### Merge rule fix and packaging (1.0.0)

- **Merge rule:** step 5 now says to copy the author's diagrams character for character, labels included. A label the code proves wrong goes in the delivery note, not into the block. The rerun of `merge-existing-docs` scored 0.94 (checks 1.00, judge 0.85), up from 0.77, and left the author's Mermaid block unchanged.
- **Packaging:** the repo is now a one-skill plugin with its own marketplace (`.claude-plugin/`), under MPL-2.0. Scripts are called through `"${CLAUDE_SKILL_DIR}"`. A smoke test with `claude -p --plugin-dir .` loaded `tf-newcomer-docs:tf-newcomer-docs`, ran `module_inventory.py` from the plugin's own folder and found the planted unused input. `run_evals.py lint` now also fails on frontmatter keys claude.ai rejects, a script path outside `${CLAUDE_SKILL_DIR}`, or a plugin.json without a version. The claude.ai zip route (`git archive`) is untested.
- **Description:** added "or to bring a stale README back in line with the code". Triggers went from 35 of 36 to 36 of 36 (3 runs each), and none of the 19 should-not prompts fired.
- **Harness fix:** `task --keep` crashed when an earlier kept run existed, because git's object files are read-only. It now replaces the old copy.

### Windows and GitHub Copilot (1.1.0)

- **Scripts:** run with a cp1252 stdout, as on Windows when an agent reads a pipe, `module_inventory.py --tables` and `check_diagrams.py` crashed with `UnicodeEncodeError` on a non-ASCII description or label. All three scripts now write UTF-8, replacing what can't be encoded, and decode `terraform-docs` and `git` output as UTF-8. `tests/test_windows_output.py` covers it, and fails without the fix.
- **SKILL.md:** a "Commands on Windows or in another agent" note. It says what to do when `${CLAUDE_SKILL_DIR}` arrives unexpanded (Copilot doesn't expand it), to use `python` or `py -3` on Windows, how to quote paths and search in PowerShell, and where draw.io lives on Windows.
- **README:** winget setup for Windows, and a Copilot install by cloning into `~/.copilot/skills/` or a repo's `.github/skills/`.
- **Not tested:** the skill hasn't run in Copilot or on a Windows machine yet.

