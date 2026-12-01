<!--
Worked excerpt: the step list, Mermaid sequence and draw.io badges for a workflow where one
component (the Terraform CLI) talks to many systems, and people do some steps by hand.
Illustrative only: every name comes from the target repo, not from here.
-->

## How it works

![A private cluster built in two applies](hub-two-applies.drawio.svg)

```mermaid
sequenceDiagram
  autonumber
  participant T as Terraform CLI
  participant P as Certificate portal
  participant S as Cluster service
  participant API as Cluster API
  participant AWS
  T->>T: First apply
  T->>AWS: Create roles
  T->>S: Create cluster
  S->>AWS: Build workers
  T->>P: Submit CSR
  T->>API: oc login
  T->>API: Secrets, ingress
  API->>AWS: Create NLB
  T->>AWS: Zone, record
  T->>AWS: Associate zones
```

**First apply:**

1. **You run the first apply** with the Terraform CLI, from inside the company network. The state goes to the cluster workspace.
2. **Terraform creates the IAM roles** in the cluster account.
3. **Terraform asks the cluster service to create the cluster.**
4. **The cluster service builds the worker nodes** in the cluster account. The cluster API runs in the vendor account. The first apply ends when both are ready.

**By hand:**

5. **You submit the certificate signing request (CSR) in the certificate portal** and save the certificate it issues. The key and CSR come from the first apply. They don't depend on the cluster, so Terraform can create them before step 3.
6. **You log in to the cluster API** with `oc login`.

**Second apply:**

7. **Terraform creates the TLS secrets and the ingress** through the cluster API. This is where you run the second apply.
8. **The cluster creates an internal NLB** for that ingress.
9. **Terraform creates the private hosted zone**, with a record that points at the NLB.
10. **Terraform associates the zone with the shared VPC.**

What this example shows:

- **One event per step, in the order it happens.** Step 3 is the request and step 4 is the build, which ends the first apply. The key and CSR have no dependency on the cluster, so they are mentioned in step 5, where the reader needs them, and the step says they could come earlier.
- **Each apply is named where it starts**: step 1 for the first, step 7 for the second.
- **Rows follow the steps.** Roles are at the top, then the cluster, then what happens inside it, then DNS, so the badges read downwards.
- **The hub keeps its size.** The Terraform CLI box is 160 × 60 and uses its top, right and bottom sides, with a waypoint on each bent connector.
- **People are folded into the tool they run.** "You" and the Terraform CLI share a participant, which keeps the sequence at 5. Both AWS accounts share one participant too. No system that receives a message is dropped.
- **Each component sits in the system that runs it.** The cluster API is in the vendor account, not the cluster account.
