# Envelope v1

Messages are UTF-8 plain text and contain one JSON object between these exact lines:

```text
-----BEGIN AGENT BRIDGE JSON-----
{"schema_version":1,"type":"request","request_id":"093b1c7d-96a4-41bc-9f3f-a936f452da73","base_revision":0,"expires_at":1800000000,"context":{"example":true}}
-----END AGENT BRIDGE JSON-----
```

A proposal replaces `type` with `proposal`, retains `request_id` and `base_revision`, and contains a fresh `response_id`, `expires_at`, a nonempty `changes` object, and `reason` instead of `context`.

- All required fields must be present; extra fields and duplicate keys are rejected.
- IDs are nonzero canonical lowercase UUID strings. `expires_at` is integer Unix UTC seconds. The agent cannot extend the request's expiration. Base revisions are nonnegative integers.
- JSON payload limit: 49,152 UTF-8 bytes; nesting limit: 20; proposal reason: 1–2,000 characters after trimming. Non-finite numbers and unsupported Python object types are rejected.
- Only a standalone frame is accepted. The transport adapter must safely extract the new message body before decoding; forwarding or quoted-only replies are not accepted as frames.
- `changes` performs a shallow replacement of allowlisted top-level state keys after explicit approval. The caller must validate field types and allowed ranges. The core does not execute code or commands.
- The initial revision is 0. Every approved proposal advances the revision. Pending proposals tied to an older revision fail safely. Create a new request instead of resubmitting a response to an answered request.
- Staged proposals do not modify state. Approval and version changes are atomic. A rejected proposal cannot be approved. An expired or stale proposal can still be reviewed/rejected, but cannot be approved.
- Framing and correlation IDs do not authenticate a sender. Authentication and authorization belong to the host application. This prototype does not support message signatures, multi-tenant authorization, external state synchronization, or retention automation.
