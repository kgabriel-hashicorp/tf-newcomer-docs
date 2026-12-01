# draw.io patterns

The `.drawio` file is the editable architecture view. Write it as uncompressed XML, which keeps it diffable and checkable. Token names refer to `style-tokens.md`. Worked files show the figure types: `examples/module-io.drawio` (module figure), `examples/tfc-vault-aws.drawio` (workflow figure), `examples/hub-two-applies.drawio` (workflow figure with a hub and manual steps) and `examples/overview-setup-run.drawio` (overview figure). Read the matching one before laying out a new figure.

## Before writing XML

Write the **inventory** first, with no coordinates:

| Element | Kind | Label | Column | Parent | Badges |
|---|---|---|---|---|---|

Then list the connectors as `from -> to : label (solid|dashed) [badges]`. Check both lists against the step list.

Before placing anything, order the components inside each column using the connector list, so that no two connectors cross. For example, if the run connects to both Vault's API and JWT auth, and the API connector would have to pass the JWT auth connector, put the API component on the side nearer its connector's other end. Only then place coordinates, in this order: column headers, containers and boundaries, components, connectors, badges.

## File skeleton

```xml
<mxfile host="tf-newcomer-docs" type="device">
  <diagram id="<stem>" name="<Figure title>">
    <mxGraphModel grid="1" gridSize="10" guides="1" connect="1" arrows="1" page="1"
                  pageWidth="1600" pageHeight="<height>" background="#FFFFFF" math="0" shadow="0">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <!-- headers, containers, components, edges, badges -->
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

- Cells `0` and `1` are required. Top-level shapes use `parent="1"`.
- Use readable ids (`run`, `jwt-auth`, `e-jwt-login`, `b2`). Every id must be unique.
- A shape inside a container uses `parent="<container id>"`, and **its geometry is relative to that container's top-left corner**.
- Escape `&`, `<` and `"` in `value` attributes. Labels are plain text, with no HTML and no line breaks. List boxes in a module figure are the exception: they use `<b>` for the title and `<br>` between lines, escaped inside the attribute as `&lt;b&gt;` and `&lt;br&gt;`.
- Set `background="#FFFFFF"` so the exported SVG stays readable on GitHub's dark theme.

## Style strings

Copy these exactly. Write colours as token hex values from `style-tokens.md`. The checker warns about any colour that isn't in that file.

| Element | `style` |
|---|---|
| Column header text | `text;html=1;align=left;verticalAlign=bottom;strokeColor=none;fillColor=none;fontFamily=Inter,Helvetica Neue,Helvetica,Arial,sans-serif;fontSize=17;fontColor=#000000;` |
| Column header rule | `line;html=1;strokeWidth=2;strokeColor=#000000;fillColor=none;` (height 4) |
| Component | `rounded=1;absoluteArcSize=1;arcSize=6;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#C2C5CB;strokeWidth=1.2;fontFamily=Inter,Helvetica Neue,Helvetica,Arial,sans-serif;fontSize=14;fontColor=#000000;` |
| Container (cluster, account, VCS) | `rounded=0;whiteSpace=wrap;html=1;container=1;collapsible=0;fillColor=none;strokeColor=#C2C5CB;strokeWidth=1;align=left;verticalAlign=top;spacingLeft=12;spacingTop=8;fontFamily=Inter,Helvetica Neue,Helvetica,Arial,sans-serif;fontSize=14;fontColor=#656A76;` |
| HCP Terraform zone | `rounded=0;whiteSpace=wrap;html=1;container=1;collapsible=0;fillColor=#F5EFFC;strokeColor=#9F70D8;strokeWidth=1;align=left;verticalAlign=top;spacingLeft=12;spacingTop=8;fontFamily=Inter,Helvetica Neue,Helvetica,Arial,sans-serif;fontSize=14;fontColor=#7B42BC;` |
| Workspace / Stack box | `rounded=1;absoluteArcSize=1;arcSize=6;whiteSpace=wrap;html=1;fillColor=#7B42BC;strokeColor=#7B42BC;fontFamily=Inter,Helvetica Neue,Helvetica,Arial,sans-serif;fontSize=15;fontColor=#FFFFFF;` |
| Trust boundary | `rounded=0;whiteSpace=wrap;html=1;container=1;collapsible=0;fillColor=none;strokeColor=#656A76;strokeWidth=1;dashed=1;dashPattern=7 5;align=left;verticalAlign=top;spacingLeft=12;spacingTop=8;fontFamily=Inter,Helvetica Neue,Helvetica,Arial,sans-serif;fontSize=14;fontColor=#656A76;` |
| Connector (request) | `edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;endSize=7;startArrow=oval;startFill=0;startSize=7;strokeColor=#3B3D45;strokeWidth=1.5;fontFamily=Inter,Helvetica Neue,Helvetica,Arial,sans-serif;fontSize=13;fontColor=#000000;labelBackgroundColor=#FFFFFF;` |
| Connector (response / async) | The request style plus `dashed=1;dashPattern=2 4;` |
| List box (module figure only) | `rounded=1;absoluteArcSize=1;arcSize=6;whiteSpace=wrap;html=1;tfnd=list;align=left;verticalAlign=top;spacingLeft=12;spacingTop=8;fillColor=#FFFFFF;strokeColor=#C2C5CB;strokeWidth=1.2;fontFamily=Inter,Helvetica Neue,Helvetica,Arial,sans-serif;fontSize=13;fontColor=#000000;` Value: `<b>Title</b><br>item<br>item` |
| List box, no effect yet | The list box style with `dashed=1;dashPattern=7 5;strokeColor=#656A76;fontColor=#656A76;` |
| Step badge | `ellipse;aspect=fixed;html=1;fillColor=#000000;strokeColor=none;fontFamily=Inter,Helvetica Neue,Helvetica,Arial,sans-serif;fontSize=12;fontStyle=1;fontColor=#FFFFFF;` (20 × 20, value is the step number) |

By default, draw components without icons. The caption names the component, which keeps the figure clear of icon licensing and keeps it monochrome. If the author asks for icons, use draw.io's built-in AWS library for AWS services, keep everything else as plain components, and record the choice in the delivery note.

## Module figure

A module's figure answers "what do I pass in, what does it create, and what do I get back?" It has three columns, each with a header, and no badges. Canvas 1160 px wide.

| Column | x, width | Contents |
|---|---|---|
| Inputs | 40, 340 | One **list box** per group of related variables, titled by what they configure ("Mount settings", "Network"). List the variable names one per line, or two related names per line. Add a dashed **no effect yet** list box for unused inputs, if there are any |
| Resources created | 480, 320 | One list box per resource: the address in bold (`vault_mount.this`), then up to two lines of key facts (`type = kv, version 2`). Show `count`/`for_each` as `×N` |
| Outputs | 900, 220 | One component box per output, labelled with the output name. At most 8, then a muted `+N more outputs` text line |

- **One row per input group.** Place each input group level with the resource it mainly feeds, and give it exactly one connector, running straight across. If a group also configures other resources (network settings that apply to the instance too, say), say so in the doc's prose rather than adding a crossing connector. Several groups sharing one connector trunk make the wiring unreadable.
- An input group can feed two resources in its row, stacked one above the other, such as an "Optional add-ons" group feeding an IAM box and an Elastic IP box.
- Draw outputs level with the resource that produces them, and connect **every** output you show. If there are more outputs than fit, show the key ones and add a muted text line, such as `+22 more outputs`.
- Connectors have no labels. The dashed box gets no connector, because it feeds nothing.
- Get the `+N more` counts from `module_inventory.py --groups`, never by counting by hand.
- A list line holds 40 characters. When a resource address is longer, drop the provider prefix first (`vpc_endpoint_security_group_association.console_access`), then the resource name, and record each shortened address in the fidelity ledger. This is the one place a label may differ from the code.
- A local module call is a line of its own, written `module.<name>`, in the box for what it creates.
- With more than 6 resources, group them into boxes by what they are for, with a title such as "DNS" or "Admin login (optional)", as `examples/module-io-large.drawio` does.
- If the reader must authenticate first, add a small component box above the Inputs column (e.g. "Vault auth") with a connector to the resources. Keep it generic.
- No legend. Each box's title says what it is, including the dashed `No effect yet` box.
- The `tfnd=list` style key marks list boxes. The checker allows multi-line lists there, but checks each line's length.

## Workflow figure

A workflow's figure answers "which system does each step happen in, and who talks to whom?" It has one column per system or owner, each with a header, and a numbered badge for every step. Canvas 1600 px wide.

- **Columns** run left to right in the order the systems first act: the one that starts the flow on the left. Inside a column, a container is an account, a namespace or a network.
- **Each component sits in the system that runs it.** A managed service's control plane goes in the vendor's account, even when you reach it from your own network. Connect to the thing the step talks to (the cluster API, a secrets engine), not to a box that stands for the whole product.
- **Rows follow the steps.** Put the target of the earliest steps in the top row and the latest in the bottom row, so the badges read downwards and left to right. Put a request's target level with its source where you can, so the connector runs straight. When two orders compete, keep connectors from crossing first and badge order second, and say so in the fidelity ledger.
- **A hub keeps its size.** When one component (a CLI, a workspace run) talks to many others, use all four of its sides and spread the exit points along each side, at least 24 px apart. A 160 × 60 box takes up to four connectors on its top or bottom and two on its left or right. Give each bent connector one waypoint, and turn the outer connector last so two bent connectors from the same side don't cross. Never stretch the component to fit more exits. If it still needs more than about 8 connectors, split the figure by phase.
- **People.** A step done by hand starts from the component the person uses (the CLI, a browser portal). Add a separate "You" box only when the person, not a tool, is what the reader must picture.
- **Unnumbered connectors** are allowed for a standing relationship that isn't a step (state storage, a DNS alias). Keep them to two or three.
- `examples/hub-two-applies.drawio` shows all of this: a hub with 7 connectors, rows in step order, two manual steps and a vendor-hosted API.

## Overview figure (setup + every run)

Use it when the workflow's pieces are created by different repos or workspaces, or when the author wants the whole picture in one figure. It answers two questions at once: who sets each piece up, and what happens on every run. `examples/overview-setup-run.drawio` is the worked file.

- **Same three columns** as a workflow figure, in two rows.
- **Setup row (top).** One workspace box per owner (a repo, or a root in one) that creates pieces, such as "Vault config" and "AWS config", inside a "Config projects" zone. Name each box after its row in the doc's "Where each piece lives" table. Each box gets one unnumbered connector, in the request style, per container it builds pieces in (a namespace, an AWS account). Label each with what it creates there, in up to 3 words ("creates Vault roles", "creates IAM"), so two connectors into the same container still read differently. No badges in this row. At most 4 setup boxes. With more owners, use one box per repo.
- **Run row (below).** The workflow figure as usual, with badges 1 to N.
- **Gap.** Leave at least 60 px between the rows, and route setup connectors through that gap, or along the setup row. Never route them through the run row. Order the setup boxes so their connectors don't cross: the box whose target is furthest right leaves from its right side, along the setup row, and the others drop into the gap.
- **In the doc.** The paragraph under the figure names both rows ("The top row is setup ... The bottom row is every run, numbered to match the steps below").

## Connectors

- Always set `source` and `target` to component ids, so the edge follows the components when someone moves them in draw.io.
- Choose the side each edge leaves and enters with `exitX/exitY` and `entryX/entryY` (0 to 1 across the shape). When two edges leave the same side, give them different exit points, for example `exitX=0.25` and `exitX=0.75`.
- Add waypoints (`<Array as="points">`) only when the automatic orthogonal route would cross a component or a label. Route around containers below or above them, never through a component.
- Keep labels short (`JWT login`, `read creds`). The white label background stops a label from sitting on top of a line.

```xml
<mxCell id="e-read-creds" value="read creds" style="...connector style...;exitX=0.75;exitY=1;entryX=0;entryY=0.5;"
        edge="1" parent="1" source="run" target="aws-secrets">
  <mxGeometry relative="1" as="geometry">
    <Array as="points"><mxPoint x="260" y="320"/></Array>
  </mxGeometry>
</mxCell>
```

## Badges

Badges carry the doc's step numbers, from 1 to N with no gaps and no extras.

- **A step that happens inside one component** (signing a token, running a plan) gets a badge on that component's top-right corner. Make the badge a child of the component, `parent="<component id>"`, with geometry `x = width - 10`, `y = -10`, so it moves with the component.
- **A step that is a message** gets a top-level badge (`parent="1"`) just above its connector. A request's badge goes near the connector's start. Its response's badge goes near the other end of the same connector. One connector carries at most two badges.
- Keep badge centres at least 40 px apart, so each badge clearly belongs to one connector or component. A component's own badge and the badge on a connector leaving its top-right corner are the usual clash. `check_diagrams.py` warns on any pair closer than that.
- Top-level badges don't follow when components move. After moving anything, check the badges.
- Put a badge beside its own line, clear of the connector's label and not halfway between two parallel lines. On a bent connector, the first straight run after the bend is usually the clearest place. When two connectors run side by side, put each badge on its line's outer side: above the upper line, below the lower one, left of the left one, right of the right one.
- A connector label must fit in the clear space its line crosses. Between two containers, leave a gap at least as wide as the label, or shorten the label.

## Export for GitHub

GitHub doesn't render `.drawio` files. When the draw.io desktop CLI is installed (`drawio`, `/Applications/draw.io.app/Contents/MacOS/draw.io` on macOS, or `C:\Program Files\draw.io\draw.io.exe` on Windows), export an editable SVG next to the source:

```shell
drawio --export --format svg --embed-diagram --embed-svg-fonts false --theme light --border 10 --output docs/diagrams/<stem>.drawio.svg docs/diagrams/<stem>.drawio
```

Before the final export, export a PNG to a temporary folder (`--format png`, without `--embed-diagram`) and look at it. The checker can't see a connector crossing another, a label that overflows its box or a badge sitting on a label.

`--theme light` keeps the palette fixed. Without it, the SVG adapts to the viewer and swaps in draw.io's own dark colours in dark mode. `--embed-svg-fonts false` keeps the file small: a module figure is about 60 KB, against about 800 KB with the fonts embedded. The text then uses the font list in each style, so a viewer without Inter sees Helvetica or Arial.

The `.drawio.svg` file both renders on GitHub and reopens in draw.io, so delete the `.drawio` once the export succeeds. Embed the SVG in the doc with `![<Figure title>](diagrams/<stem>.drawio.svg)`. `check_diagrams.py` reads the diagram embedded in a `.drawio.svg`, so rerun it on the exported file. If the CLI isn't installed, keep the `.drawio`, link to it, and say in the delivery note that the export was skipped.

To edit an existing `.drawio.svg` by hand, read the diagram from its `content` attribute, edit it, and export again.

## Reading an existing .drawio

Never edit a compressed file by hand. If `<diagram>` contains base64 text instead of an `<mxGraphModel>`, the file is compressed. `scripts/check_diagrams.py --decompress <file>` prints the plain XML. Write the plain XML back to the file before editing it.
