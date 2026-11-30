# draw.io patterns

The `.drawio` file is the editable architecture view. Write it as uncompressed XML, which keeps it diffable and checkable. Token names refer to `style-tokens.md`. A complete worked file is `examples/tfc-vault-aws.drawio`. Read it before laying out a new figure.

## Before writing XML

Write the **inventory** first, with no coordinates:

| Element | Kind | Label | Column | Parent | Badges |
|---|---|---|---|---|---|

Then list the connectors as `from -> to : label (solid|dashed) [badges]`. Check both lists against the step list. Only then place coordinates, in this order: column headers, containers and boundaries, components, connectors, badges.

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
- Escape `&`, `<` and `"` in `value` attributes. Labels are plain text: no HTML and no line breaks.
- Set `background="#FFFFFF"` so the exported SVG stays readable on GitHub's dark theme.

## Style strings

Copy these exactly. Write colours as token hex values from `style-tokens.md`. The checker rejects any colour that isn't in that file.

| Element | `style` |
|---|---|
| Column header text | `text;html=1;align=left;verticalAlign=bottom;strokeColor=none;fillColor=none;fontFamily=Inter;fontSize=17;fontColor=#000000;` |
| Column header rule | `line;html=1;strokeWidth=2;strokeColor=#000000;fillColor=none;` (height 4) |
| Component | `rounded=1;absoluteArcSize=1;arcSize=6;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#C2C5CB;strokeWidth=1.2;fontFamily=Inter;fontSize=14;fontColor=#000000;` |
| Container (cluster, account, VCS) | `rounded=0;whiteSpace=wrap;html=1;container=1;collapsible=0;fillColor=none;strokeColor=#C2C5CB;strokeWidth=1;align=left;verticalAlign=top;spacingLeft=12;spacingTop=8;fontFamily=Inter;fontSize=14;fontColor=#656A76;` |
| HCP Terraform zone | `rounded=0;whiteSpace=wrap;html=1;container=1;collapsible=0;fillColor=#F5EFFC;strokeColor=#9F70D8;strokeWidth=1;align=left;verticalAlign=top;spacingLeft=12;spacingTop=8;fontFamily=Inter;fontSize=14;fontColor=#7B42BC;` |
| Workspace / Stack box | `rounded=1;absoluteArcSize=1;arcSize=6;whiteSpace=wrap;html=1;fillColor=#7B42BC;strokeColor=#7B42BC;fontFamily=Inter;fontSize=15;fontColor=#FFFFFF;` |
| Trust boundary | `rounded=0;whiteSpace=wrap;html=1;container=1;collapsible=0;fillColor=none;strokeColor=#656A76;strokeWidth=1;dashed=1;dashPattern=7 5;align=left;verticalAlign=top;spacingLeft=12;spacingTop=8;fontFamily=Inter;fontSize=14;fontColor=#656A76;` |
| Connector (request) | `edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;endSize=7;startArrow=oval;startFill=0;startSize=7;strokeColor=#3B3D45;strokeWidth=1.5;fontFamily=Inter;fontSize=13;fontColor=#000000;labelBackgroundColor=#FFFFFF;` |
| Connector (response / async) | The request style plus `dashed=1;dashPattern=2 4;` |
| Step badge | `ellipse;aspect=fixed;html=1;fillColor=#000000;strokeColor=none;fontFamily=Inter;fontSize=12;fontStyle=1;fontColor=#FFFFFF;` (20 × 20, value is the step number) |

By default, draw components without icons. The caption names the component, which keeps the figure clear of icon licensing and keeps it monochrome. If the author asks for icons, use draw.io's built-in AWS library for AWS services, keep everything else as plain components, and record the choice in the delivery note.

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
- Top-level badges don't follow when components move. After moving anything, check the badges.

## Export for GitHub

GitHub doesn't render `.drawio` files. When the draw.io desktop CLI is installed (`drawio`, or `/Applications/draw.io.app/Contents/MacOS/draw.io` on macOS), export an editable SVG next to the source:

```shell
drawio --export --format svg --embed-diagram --border 10 --output docs/diagrams/<stem>.drawio.svg docs/diagrams/<stem>.drawio
```

The `.drawio.svg` file both renders on GitHub and reopens in draw.io. Embed it in the doc with `![<Figure title>](diagrams/<stem>.drawio.svg)`. If the CLI isn't installed, link to the `.drawio` file and say in the delivery note that the export was skipped.

## Reading an existing .drawio

Never edit a compressed file by hand. If `<diagram>` contains base64 text instead of an `<mxGraphModel>`, the file is compressed. `scripts/check_diagrams.py --decompress <file>` prints the plain XML. Write the plain XML back to the file before editing it.
