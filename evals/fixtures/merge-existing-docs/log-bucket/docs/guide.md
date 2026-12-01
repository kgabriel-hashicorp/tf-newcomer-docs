# Guide to the log-bucket module

This guide is for engineers who have not used this module before.

## Why we have this module

Every team used to write its own bucket for logs, and some of them were public. This module gives you a bucket that is private, encrypted and cleaned up automatically, so a log bucket is one short block of Terraform.

## Inputs you set

You must set `name`. Everything else has a default:

- `versioning` is off by default (`false`). Turn it on if you need to recover overwritten logs.
- `expire_after_days` deletes objects after 30 days.
- `kms_key_arn` picks your own KMS key.

The full procedure for requesting a new bucket is in the [runbook](../RUNBOOK.md).

## How it fits together

```mermaid
flowchart LR
  you["Your Terraform<br/>(one module block)"] --> mod["log-bucket module"]
  mod --> b["Private S3 bucket"]
  b --> life["Lifecycle rule<br/>deletes old logs"]
```

## Trying it out

Copy [examples/basic](../examples/basic) and change the name.

## When something goes wrong

**`BucketAlreadyExists`**: bucket names are global. Pick another `name`.
