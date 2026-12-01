# Style tokens

The single source of truth for how diagrams look. `mermaid-patterns.md` and `drawio-patterns.md` refer to these tokens by name. `scripts/check_diagrams.py` reads the hex values in this file's tables to decide which colours are allowed, so a new colour only needs adding here.

The palette and vocabulary follow the HashiCorp Validated Design (HVD) figure style, taken from the `hvd-diagram` skill. Black and grey are the default. **Purple means an HCP Terraform or Terraform Enterprise feature, and nothing else.** Other HashiCorp products (Vault, Consul, Nomad, Boundary) and the clouds are drawn in black and grey.

## Palette

| Token | Light | Dark | Use |
|---|---|---|---|
| `bg` | `#FFFFFF` | `#15181E` | Canvas |
| `text` | `#000000` | `#EFEFF1` | Labels, captions |
| `muted` | `#656A76` | `#A3A7B0` | Boundary labels, notes |
| `tile` | `#FFFFFF` | `#1B1F26` | Component fill |
| `tilestroke` | `#C2C5CB` | `#4C515C` | Component border |
| `line` | `#3B3D45` | `#C2C5CB` | Connectors |
| `container` | `#C2C5CB` | `#4C515C` | Container outline (cluster, account, VCS) |
| `lav` | `#F5EFFC` | `#211A2E` | HCP Terraform zone fill |
| `lavstroke` | `#9F70D8` | `#8A5BC4` | HCP Terraform zone border, pipeline cell rules |
| `purple` | `#7B42BC` | `#7B42BC` | Workspace / Stack box fill |
| `purpletext` | `#7B42BC` | `#A067DA` | HCP Terraform zone label |
| `badge` | `#000000` | `#EFEFF1` | Step badge fill |
| `badgetext` | `#FFFFFF` | `#15181E` | Step badge number |
| `boundary` | `#656A76` | `#A3A7B0` | Dashed trust and network boundaries |

Light is the default. Make a dark draw.io variant only if the author asks for one.

## Type

| Role | Font | Size | Notes |
|---|---|---|---|
| Column header | Inter Medium | 17 px | Sits under a 2 px `text`-coloured rule |
| Component caption | Inter | 14 px | Under or inside the component, one to three words |
| Workspace label | Inter | 15 px | White, on `purple` |
| Connector label | Inter | 13 px | Short verb or identifier |
| Identifier | JetBrains Mono | 13 px | Only for literal identifiers: `run_phase`, `aws/creds/deploy`, `terraform apply` |
| Badge number | Inter Bold | 12 px | `badgetext` on `badge` |

draw.io has no medium weight, so Inter Medium renders as Regular there. Always write the font as a fallback list: `fontFamily=Inter,Helvetica Neue,Helvetica,Arial,sans-serif;` (and `JetBrains Mono,SF Mono,Menlo,monospace` for identifiers). GitHub shows exported SVGs as images, which can't load web fonts. With `Inter` alone, a viewer without Inter installed falls back to a serif font.

## Geometry (draw.io)

| Token | Value |
|---|---|
| Canvas width | 1600 px for a workflow or overview figure, 1160 px for a module figure. Height fits the content (about 450 for one band, 520 to 920 for two) |
| Grid | 10 px. Put every coordinate on the grid. The exception is a module figure's list boxes: their height comes from their line count (26 + 17 per line), so the boxes and the outputs centred on them can sit off the grid |
| Margin | 40 px from the canvas edge to any element |
| Component | 160 × 60 rounded box, 1.2 px `tilestroke`, arc 3. Never stretch one to fit more connectors. A workspace box may be up to 200 wide for a long name |
| Container padding | 56 px at the top (label band), 24 px on the other sides |
| Gap between components | 110 px or more along the flow, 40 px or more across it |
| Gap between parallel connectors | 24 px or more |
| Connector | 1.5 px `line`, orthogonal, open circle at the start, filled block arrow at the end |
| Async / review connector | The same, dashed `2 4` |
| Trust boundary | Dashed `7 5`, 1 px `boundary`, no fill, label on the top-left border in `muted` |
| Badge | 20 px circle, placed on the top-right corner of the component it numbers |

## Connector meaning

| Kind | Look | Use for |
|---|---|---|
| Request / action | Solid | A call, a push, a login, a run starting |
| Response / async / review | Dashed `2 4` | A returned token or credentials, a webhook, an approval, a merge |

Draw a request and its response as two connectors only in a sequence diagram. In an architecture figure, draw one connector labelled with the request.

## Budgets

These come from the three references and from what a newcomer can take in at once. Going over a budget means splitting the figure, not squeezing it.

| Figure | Components | Connectors | Boundaries | Steps / messages |
|---|---|---|---|---|
| Module figure (draw.io) | ≤ 4 input groups, ≤ 6 resources, ≤ 8 outputs | ≤ 14 | 0 | n/a |
| Module flowchart (Mermaid, optional) | ≤ 9 | ≤ 12 | ≤ 2 | n/a |
| Workflow architecture (draw.io) | ≤ 12 | ≤ 14 | ≤ 3 | ≤ 10 badges |
| Sequence (Mermaid) | ≤ 5 participants | ≤ 12 messages | n/a | 1 `alt` or `opt` block, no nesting |

Labels: no more than 3 words or 24 characters for components, and no more than 3 words for connectors. Column headers, container labels and Mermaid subgraph titles may run to 4 words or 32 characters. Never use a sentence. The exception is list boxes in a module figure: up to 12 lines of 40 characters or fewer, each a variable name, a resource address or a short fact.

When a figure is over budget, cut in this order and record each cut in the fidelity ledger:
1. Duplicates. Draw `Workspace ×N` once.
2. Components the reader never touches, such as load balancers or DNS.
3. Cross-cutting infrastructure: logging, monitoring, backups.
4. Split into an overview figure plus one detail figure per phase.

## Overriding

A project overrides tokens by listing replacement values in its own `STYLE_PREFERENCES.md` or `CONTEXT.md` ("Style overrides"). The checker accepts hex values from those files too, when passed with `--tokens`. Keep the purple rule whatever the override.
