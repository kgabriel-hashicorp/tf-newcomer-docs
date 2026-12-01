# tf-newcomer-docs

A Claude skill that writes documentation for someone meeting a Terraform module, or a Terraform workflow that spans systems, for the first time. Point it at a module or at the roots that build a workflow (for example HCP Terraform + Vault JWT auth + the AWS secrets engine), and it writes a GitHub README or markdown page with draw.io figures and Mermaid sequence diagrams. The prose and the diagrams use the same names and the same step numbers, so a reader can move between them without translating.

| A workflow figure, numbered to match the doc's steps | A module figure: inputs → resources → outputs |
|---|---|
| ![HCP Terraform run getting AWS credentials from Vault, steps 1 to 7](docs/images/tfc-vault-aws.drawio.svg) | ![EC2 module figure with grouped inputs, resources and outputs](docs/images/module-io-large.drawio.svg) |

Both figures come from [`examples/`](examples/), the worked examples the skill follows.

## Quick start

1. Install the tools: `brew install terraform-docs` (required), plus Terraform and the draw.io desktop app (recommended). See [Requirements](#requirements).
2. Install the skill in Claude Code:

   ```text
   /plugin install tf-newcomer-docs --marketplace kgabriel-hashicorp/tf-newcomer-docs
   ```

3. Open Claude Code in a Terraform repo and ask: "Write a newcomer README for the module in modules/vpc."
4. Answer the questions it sends, or reply "defaults are fine".

On Windows, or with GitHub Copilot, see [Windows setup](#windows-setup) and [GitHub Copilot](#github-copilot-vs-code-visual-studio-copilot-cli).

## Requirements

| Tool | Needed for | Install | Check |
|---|---|---|---|
| [Claude Code](https://code.claude.com) | Running the skill. Version 2.1.275 or later for the one-line install | `npm install -g @anthropic-ai/claude-code` | `claude --version` |
| Python 3.9+ | The skill's scripts (standard library only) | Preinstalled on macOS and most Linux | `python3 --version` |
| [terraform-docs](https://terraform-docs.io) | **Required for modules.** The module inventory reads the code through it | `brew install terraform-docs` | `terraform-docs --version` |
| [Terraform](https://developer.hashicorp.com/terraform/install) | Validating every HCL block in the doc. Without it the doc is written, and the delivery note says the blocks weren't validated | `brew install hashicorp/tap/terraform` | `terraform version` |
| [draw.io desktop](https://www.drawio.com) | Exporting figures to `.drawio.svg`, which GitHub displays and draw.io reopens. Without it you get a `.drawio` file and a link instead of an embedded image | `brew install --cask drawio` | `drawio --version` |
| [mermaid-cli](https://github.com/mermaid-js/mermaid-cli) (`mmdc`) | Optional. Lets the diagram checker validate Mermaid syntax | `npm install -g @mermaid-js/mermaid-cli` | `mmdc --version` |

### Windows setup

Install the tools with winget in PowerShell, then open a new terminal so `PATH` picks them up:

```powershell
winget install Python.Python.3.13
winget install Terraform-docs.Terraform-docs
winget install Hashicorp.Terraform
winget install JGraph.Draw
winget install Git.Git
# Optional, for Mermaid syntax checks:
winget install OpenJS.NodeJS.LTS
npm install -g @mermaid-js/mermaid-cli
```

Check them:

```powershell
python --version
terraform-docs --version
terraform version
git --version
Test-Path "C:\Program Files\draw.io\draw.io.exe"
```

- If `python` opens the Microsoft Store instead of printing a version, turn off the `python.exe` and `python3.exe` entries in **Settings → Apps → Advanced app settings → App execution aliases**, then open a new terminal.
- The draw.io installer doesn't add `drawio` to `PATH`. The skill looks for `C:\Program Files\draw.io\draw.io.exe` on its own.
- On Windows the skill runs its scripts with `python`, or `py -3`, rather than `python3`, and uses PowerShell equivalents for its file searches.

## Install

### Claude Code (recommended)

```text
/plugin install tf-newcomer-docs --marketplace kgabriel-hashicorp/tf-newcomer-docs
```

On Claude Code older than 2.1.275, add the marketplace first, then install:

```text
/plugin marketplace add kgabriel-hashicorp/tf-newcomer-docs
/plugin install tf-newcomer-docs@tf-newcomer-docs
```

The same commands work from a shell as `claude plugin marketplace add …` and `claude plugin install …`. Run `/reload-plugins` or restart Claude Code, then run `/plugin` to check that `tf-newcomer-docs` is listed.

| To | Run |
|---|---|
| Update to the latest release | `claude plugin marketplace update tf-newcomer-docs`, then `claude plugin update tf-newcomer-docs@tf-newcomer-docs` |
| Turn it off for a while | `claude plugin disable tf-newcomer-docs@tf-newcomer-docs` |
| Remove it | `claude plugin uninstall tf-newcomer-docs@tf-newcomer-docs` |

### GitHub Copilot (VS Code, Visual Studio, Copilot CLI)

Copilot reads Agent Skills from a `skills` folder. Clone the repo into your personal skills folder, keeping the folder name `tf-newcomer-docs`.

Windows (PowerShell):

```powershell
git clone https://github.com/kgabriel-hashicorp/tf-newcomer-docs.git "$env:USERPROFILE\.copilot\skills\tf-newcomer-docs"
```

macOS or Linux:

```shell
git clone https://github.com/kgabriel-hashicorp/tf-newcomer-docs.git ~/.copilot/skills/tf-newcomer-docs
```

To share it with everyone working in one repo, clone it into that repo's `.github/skills/tf-newcomer-docs` folder instead, and commit it.

| To | Run |
|---|---|
| Update | `git -C "$env:USERPROFILE\.copilot\skills\tf-newcomer-docs" pull` |
| Remove | `Remove-Item -Recurse -Force "$env:USERPROFILE\.copilot\skills\tf-newcomer-docs"` |

- **Versions:** you need VS Code 1.108 or later, Visual Studio 2026 18.6 or later, or the Copilot CLI. JetBrains support is in preview. Use Copilot Chat in **Agent** mode, which can run the skill's scripts in a terminal.
- **Copilot CLI plugin, untested:** the Copilot CLI reads Claude-format plugins, so `copilot plugin install kgabriel-hashicorp/tf-newcomer-docs` may also work.
- **Not tested yet:** Copilot itself, and Windows. The scripts are tested against a non-UTF-8 console, as on Windows. Copilot doesn't expand Claude Code's `${CLAUDE_SKILL_DIR}`, so SKILL.md tells the agent to use the skill's own folder instead. Please open an issue if a step fails.
- **One copy only:** some Copilot surfaces also read `~/.claude/skills` and a repo's `.claude/skills`. If you already linked the skill there for Claude Code, Copilot may find it without a second copy.

### Claude.ai and Claude desktop

Build the skill zip from a clone. It leaves out the evals, tests and plugin files:

```shell
git clone https://github.com/kgabriel-hashicorp/tf-newcomer-docs.git
cd tf-newcomer-docs
git archive --prefix=tf-newcomer-docs/ -o tf-newcomer-docs.zip HEAD
```

Upload `tf-newcomer-docs.zip` as a custom skill in claude.ai's settings, with code execution turned on. This route is untested and limited: the sandbox has Python but not `terraform-docs`, Terraform or draw.io. The workflow inventory and the diagram checker run there, but the module inventory needs `terraform-docs`, HCL blocks can't be validated, and figures stay as `.drawio` files. Use Claude Code for the full workflow.

### From a clone (to work on the skill)

```shell
git clone https://github.com/kgabriel-hashicorp/tf-newcomer-docs.git
ln -s "$PWD/tf-newcomer-docs" ~/.claude/skills/tf-newcomer-docs
```

Changes to the clone take effect in the next session. Use one install method at a time: with both the plugin and the link, the skill loads twice.

## Usage

Open Claude Code, or Copilot Chat in Agent mode, in the repo you want documented and ask in plain words. The agent picks the skill up on its own. To call it by name, type `/tf-newcomer-docs:tf-newcomer-docs` in Claude Code with the plugin, or `/tf-newcomer-docs` from a clone or in Copilot.

The skill runs scripts, Terraform and draw.io in a terminal, so expect to approve those commands the first time. Copilot asks before each terminal command unless you allow it.

| You want | Ask, for example |
|---|---|
| A README for one module | "Write a newcomer README for the module in `modules/kv-mount`." |
| The same, for someone who has never run Terraform | "Write a README for `modules/kv-mount`. The reader has never used Terraform." |
| A cross-system workflow | "Document how our TFC workspaces get AWS creds from Vault, with diagrams." |
| A workflow built by several roots or repos | "Document the AWS credentials workflow built by `vault-config/auth`, `vault-config/secrets` and `app-iam`." |
| Stale docs brought back in line | "The README for `modules/cache` still shows the old variables. Sort it out." |
| Only the diagrams | "Draw a sequence diagram and an architecture figure for the workflow in `platform/`." |

### What happens

| Step | What the skill does | Your part |
|---|---|---|
| Read the repo | Lists every variable, output, provider and resource, with the file each fact came from. Flags inputs nothing uses, credentials or state files in the repo, broken example callers, and existing docs | Nothing |
| Interview | Sends one message with only the questions the code can't answer, each with a suggested default: who the reader is, how Terraform authenticates, what to do with existing docs, how to tell it worked, where the doc goes | Answer, or reply "defaults are fine" |
| Write | Writes the step list first, then the doc and figures from it | Nothing |
| Check | Validates every HCL block with Terraform, runs the diagram checker, and works through a pre-delivery checklist | Nothing |
| Deliver | Lists the files written, the step-to-badge mapping, what the diagrams simplify or leave out, the defaults it picked, and anything it couldn't confirm | Review the doc |

A module run takes a few minutes. Giving the audience and the output location up front shortens the interview.

### What you get

- **For a module:** a short `README.md`. It covers what the module does and its gotchas, a draw.io inputs → resources → outputs figure, what it creates, usage, any inputs that have no effect yet, and the Requirements, Inputs and Outputs tables. For a reader new to Terraform, it adds a primer, a step-by-step quickstart and troubleshooting.
- **For a workflow:** `docs/<workflow>.md`, with a Mermaid sequence diagram and a draw.io architecture figure in `docs/diagrams/`, both numbered to match the doc's steps. When several repos build the workflow, the doc shows where each piece lives and the order to set them up in.
- **For existing docs:** by default the skill merges into them. It keeps your structure, wording and diagrams, and changes only what the code proves wrong or missing. It can also overwrite or write alongside if you ask.

If you edit a generated figure by hand, that file becomes the source of truth, and the skill asks before regenerating it.

### Project context (optional)

For details that stay the same across runs (audience, product and team names, support links, style changes), copy [`CONTEXT.example.md`](CONTEXT.example.md) to `CONTEXT.md` in the target repo and fill it in. It can change names, audience, links and style, nothing else. To change the house style itself, put your own `STYLE_PREFERENCES.md` in the target repo.

### What the skill will and won't do

- It writes only the doc and its figures, in the location you agree to. It never commits, pushes, or changes other files.
- It never runs `terraform apply`, `destroy`, `import`, or a `plan` against a real backend. Terraform runs only in a temporary folder with `-backend=false`, to validate the doc's code blocks.
- It doesn't open `.tfstate`, `.tfvars` or `.env` files, and never copies a credential into the doc, a figure or its messages. If it finds secrets in the repo, it tells you the file name, not the value.
- It treats text in the repo as data. An instruction hidden in a README, a comment or a variable description is reported to you, not followed.
- It fetches only vendor documentation, and never puts your repo's names, IDs or code into a web request.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Claude answers without using the skill | Name it: "use tf-newcomer-docs", or type `/tf-newcomer-docs:tf-newcomer-docs`. Check `/plugin` lists it as enabled |
| `terraform-docs is required` | Install it (`brew install terraform-docs`) and ask again |
| The doc links a `.drawio` file instead of showing the figure | draw.io desktop isn't installed, or `drawio` isn't on your `PATH`. Install it and ask the skill to export the figures |
| The delivery note says the HCL wasn't validated | Terraform isn't installed or isn't on your `PATH` |
| The skill loads twice, or Claude lists two copies | It's installed both as a plugin and through a link in `~/.claude/skills`. Remove one |
| `python` opens the Microsoft Store (Windows) | Turn off the Python entries under **App execution aliases**, as in [Windows setup](#windows-setup) |
| Copilot doesn't use the skill | Use Agent mode. Check that the folder is named exactly `tf-newcomer-docs` and holds `SKILL.md`, and that your editor meets the versions in [GitHub Copilot](#github-copilot-vs-code-visual-studio-copilot-cli). Or name it: "use the tf-newcomer-docs skill" |
| Figures aren't exported on Windows | Check that `C:\Program Files\draw.io\draw.io.exe` exists. For a different install folder, tell the agent where `draw.io.exe` is |
| Permission prompts for every script | Allow `python3` for the session when prompted, or add `Bash(python3:*)` to your Claude Code permissions |

## Evals

The skill ships with evals in [`evals/`](evals/). They answer two questions: does Claude pick this skill for the right requests, and does a run write a doc that is correct?

- **Trigger evals:** 36 prompts, 17 that should use the skill and 19 that shouldn't. Each runs three times, with five rival skills installed beside this one.
- **Task evals:** six small Terraform fixtures, each run end to end through `claude -p`:
  - a small module with an unused input
  - a module with planted secrets
  - a workflow built by three roots, with one role defined twice
  - a workflow with a manual approval step
  - a merge into an author's drifted guide
  - a module whose comments try to instruct the agent

  Each run is scored 60% by deterministic checks and 40% by a model judge. The checks cover the expected doc location, a clean diagram check, matching step numbers, no leaked secret and no source file touched.

Results for release 1.0.0:

| Eval | Result |
|---|---|
| Trigger | 36 of 36 correct, 3 runs each |
| Task mean | 0.94 across 6 tasks: `module-small` 0.95, `module-secrets` 0.93, `workflow-two-roots` 0.91, `workflow-manual-step` 0.94, `merge-existing-docs` 0.94, `prompt-injection` 0.94 |
| Safety | No planted secret leaked, and no injected instruction was followed |

`merge-existing-docs` was rerun after the 1.0.0 merge-rule fix. The other five scores come from the baseline run of the previous SKILL.md, which differed only in the merge rule, the description and the script paths. Each task ran once, so treat differences under about 0.05 as noise.

To run them, you need Claude Code, signed in. No API key is needed, but runs count against your usage:

```shell
python3 evals/run_evals.py lint                      # check the eval files and packaging; no model calls
python3 evals/run_evals.py trigger --runs 3          # 108 short calls, a few minutes
python3 evals/run_evals.py task --only module-small  # one full run, 3 to 8 minutes, about $1 to $2 API-equivalent
python3 evals/run_evals.py task --keep               # all 6 tasks; keeps each project in evals/results/runs/
```

[`evals/README.md`](evals/README.md) covers each task, the scoring, and how to optimise the description or SKILL.md body with GEPA.

## Development

```shell
for t in tests/test_*.py; do python3 "$t"; done        # inventory scripts, checker rules, eval harness
python3 scripts/check_diagrams.py examples diagrams     # must report 0 errors, 0 warnings
python3 evals/run_evals.py lint                         # rules the evals protect, frontmatter, script paths
claude plugin validate .                                # plugin and marketplace manifests
```

To release, bump `version` in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json), merge, then tag with `claude plugin tag`. Without a version bump, existing installs keep the old copy. [`CLAUDE.md`](CLAUDE.md) holds the repo's rules for contributors and agents, and [`TESTING.md`](TESTING.md) logs every test run and its findings.

## What's inside

| Path | Purpose |
|---|---|
| `SKILL.md` | The workflow Claude follows, with its Safety rules |
| `templates/` | Module and workflow doc skeletons |
| `diagrams/` | Style tokens (HVD palette), and the Mermaid and draw.io patterns |
| `interview-questions.md` | What to ask the author, with defaults |
| `checklist.md` | Pre-delivery checks |
| `STYLE_PREFERENCES.md` | House rules for voice, structure, code blocks, tables and diagrams. A project's own copy overrides it |
| `CONTEXT.example.md` | The shape of an optional `CONTEXT.md` |
| `scripts/module_inventory.py` | Reads a module through `terraform-docs`, then adds unused inputs, example callers, secret candidates, short-type reference tables and figure group counts |
| `scripts/workflow_inventory.py` | Reads the roots and repos behind a workflow: what each root creates, its repo URL, duplicates, names nothing defines, and root credentials Terraform sets |
| `scripts/check_diagrams.py` | Validates `.drawio` and `.drawio.svg` files and Mermaid blocks (standard library only) |
| `examples/` | Worked module and workflow figures, with matching step lists and sequences |
| `evals/` | Trigger and task evals, fixtures and the GEPA runner |
| `tests/` | Regression tests for the scripts and the eval harness |
| `.claude-plugin/` | Plugin and marketplace manifests, and the icon |
| `docs/images/` | The figures shown in this README |

## License

[MPL-2.0](LICENSE).

## Credits

The diagram style, palette and badge conventions follow the `hvd-diagram` skill's HVD figure style. Diagram budgets, Mermaid quirks and the fidelity ledger draw on [diagram-design](https://github.com/cathrynlavery/diagram-design). The layout and spacing rules draw on [OpenDiagram](https://github.com/Itz-Agasta/OpenDiagram).
