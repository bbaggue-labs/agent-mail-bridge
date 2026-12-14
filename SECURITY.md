# Security policy

This is an initial prototype, not a hardened production security boundary. Do not deploy it with real private data without reviewing authentication, authorization, storage and retention.

Do not post credentials or sensitive message samples in public issues. If private vulnerability reporting is enabled on the repository, use that channel; otherwise ask the maintainer for a private contact channel without publishing exploit details. The maintainer must configure a reporting channel before a supported public release.

The core never performs network access, evaluates model-generated code, or applies a received proposal without an explicit application-side approval call. Transport authentication and operator access controls are the integrator's responsibility.
