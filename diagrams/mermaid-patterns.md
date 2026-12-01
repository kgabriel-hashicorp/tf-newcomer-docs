# Mermaid patterns

Mermaid blocks live inline in the markdown, inside ```` ```mermaid ```` fences. GitHub renders them in both light and dark mode. Token names refer to `style-tokens.md`.

## Rules

- **Leave Mermaid's theme alone** except for the one HCP Terraform class below. GitHub swaps Mermaid's default theme between light and dark mode. A full custom `%%{init}%%` theme breaks dark mode, while a single white-on-purple class reads fine in both.
- Use `flowchart LR` by default. Switch to `TB` when the chain is more than 6 deep.
- Give nodes short IDs (`ws`, `vault`, `aws`) and put the label in double quotes: `ws["Prod workspace"]`. Only double quotes start a label.
- Write link labels in the spaced form: `a -- "JWT login" --> b`. The compact form breaks when the label starts with `o` or `x`, because `A--orders-->B` reads as a circle-ended link.
- Use `subgraph` for boundaries: an HCP Terraform org, a Vault namespace, an AWS account. Give each subgraph a quoted title.
- Draw request arrows with `-->` and response or async arrows with `-.->`.
- Never use a `<br>` or a sentence in a label. If a label needs two lines, it is too long.
- Every label uses the doc's names. The checker flags labels longer than 3 words.

HCP Terraform class (the only styling allowed):

```
classDef tfc fill:#7B42BC,stroke:#7B42BC,color:#FFFFFF
```

Apply it only to HCP Terraform or Terraform Enterprise nodes: `class ws,run tfc`.

## Module: what gets created

Show the module boundary as a subgraph, the resources it creates inside it, and the reader's inputs and the outputs at the edges. Group resources by what they're for, not by resource type.

```mermaid
flowchart LR
  you["Your main.tf"] -- "inputs" --> mod
  subgraph mod["EC2 module"]
    sg["Security group"]
    ec2["EC2 instance"]
    eip["Elastic IP"]
    sg --> ec2
    ec2 --> eip
  end
  eip -- "public_ip" --> out["Outputs"]
```

## Workflow: who talks to whom

Use a `sequenceDiagram` with `autonumber`. Its numbers must match the doc's step list exactly. Order the participants left to right, starting with the one that sends the first message.

- A solid arrow (`->>`) is a request. A dashed arrow (`-->>`) is a response.
- Use at most one `alt`, `opt` or `loop` block (for example, an `alt` for "token rejected"), and never nest blocks.
- Label messages with the action, not a sentence: `JWT login`, `issue creds`.
- When the doc has setup steps before the runtime steps, draw only the runtime steps in the sequence. Setup goes in the doc's "Set it up" section.
- A step a person does by hand is a message from the tool they use (`Terraform CLI ->> Certificate portal: Submit CSR`), and the doc's step says "You". Add a `You` participant only when there's room and the person acts without a tool.
- To stay within 5 participants, merge in this order: accounts of the same cloud into one participant, then the person into the tool they run. Never drop a system that receives a message, and record each merge in the fidelity ledger. `examples/hub-two-applies.md` shows both merges.

```mermaid
sequenceDiagram
  autonumber
  participant TFC as HCP Terraform run
  participant V as Vault
  participant AWS
  TFC->>TFC: Sign identity token
  TFC->>V: JWT login
  V-->>TFC: Vault token
  TFC->>V: Read aws/creds/deploy
  V->>AWS: Create IAM credentials
  V-->>TFC: Short-lived AWS keys
  TFC->>AWS: plan / apply
```

Check this example against the repo before reusing it. Mount paths, role names and whether Vault issues IAM users, assumed roles or federation tokens all vary from setup to setup. Confirm details such as JWT claims and the workspace environment variables on developer.hashicorp.com ("Dynamic provider credentials"), not from memory.

## Workflow: trust relationships (optional)

A small flowchart next to the sequence, showing which system trusts which and who owns each boundary.

```mermaid
flowchart LR
  subgraph tfc["HCP Terraform org"]
    ws["Prod workspace"]
  end
  subgraph vns["Vault namespace"]
    jwt["JWT auth"]
    awsse["AWS secrets"]
  end
  subgraph acct["AWS account"]
    iam["IAM"]
  end
  ws -- "JWT login" --> jwt
  jwt -- "policy" --> awsse
  awsse -- "create creds" --> iam
  class ws tfc
  classDef tfc fill:#7B42BC,stroke:#7B42BC,color:#FFFFFF
```

## Validating

`scripts/check_diagrams.py` pulls out every Mermaid block. If `mmdc` (`@mermaid-js/mermaid-cli`) is installed, it renders each block to catch syntax errors. Without `mmdc` it runs only the label and budget checks, and says so.
