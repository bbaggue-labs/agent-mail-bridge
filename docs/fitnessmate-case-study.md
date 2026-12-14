# Case study: FitnessMate

## The existing application

FitnessMate is a private Android and Wear OS fitness application under active development. It combines exercise recording, local workout planning and an asynchronous external AI coaching workflow. The phone and watch handle workouts; the external agent can review a report and propose a change to a future workout strategy.

A core design constraint is that the agent is not the authority that changes the application. The app remains responsible for input validation, domain constraints, review, approval, and persistence.

## Architecture

```mermaid
flowchart LR
    W[Wear OS workout records] --> P[Android application]
    P --> C[Consent and selected report]
    C --> E[Asynchronous email request]
    E --> A[External AI coaching agent]
    A --> R[Structured proposal reply]
    R --> V[App validation and version checks]
    V --> H{Human review}
    H -->|Approve| N[Revalidate and apply to next visit]
    H -->|Reject| U[Keep existing strategy]
```

The diagram describes the existing application's design, not a completed integration with this repository.

## Why this pattern is reusable

| Problem | Application design | Standalone bridge |
| --- | --- | --- |
| Delayed or out-of-order replies | Correlate replies with their requests and strategy versions | Request UUID and base revision |
| Accidental repeated changes | Review and validate proposed updates | One accepted proposal per request |
| Agent suggests an unsuitable setting | App-owned domain checks and user approval | Allowlist and required domain validator |
| User declines a suggestion | Keep the existing strategy | Reject without mutating state |
| Application state changes during review | Revalidate before applying | Transactional revision and expiry checks |

The two implementations are separate and their wire formats are not asserted to be compatible.

## Evidence and limits

The maintainer's private December 13, 2026 build report for FitnessMate 0.22.0 (build 33) records installation on Android and Wear OS devices and 433 phone plus 62 watch unit tests passing in the reported build. These are application tests, **not** Agent Mail Bridge tests. The report describes strategy approval as implemented, with only explicitly approved changes applied to the next visit. Its QA reporting path used a mock transport; it did not establish live email delivery or long-term reliability for that build.

The preceding December 12 report records Gmail read/send authorization and permission checks. These are not evidence of a live integration of this Python library with Gmail or FitnessMate.

These build reports are internal and are not independently reproducible from this public repository. No external users, downloads, production deployment, or health outcomes are claimed for Agent Mail Bridge.

## Reproduce the public demonstration

From a checkout of this repository:

```sh
python -m pip install .
python examples/fitnessmate_demo.py
python -m unittest discover -s tests -v
```

The example creates a temporary database and uses a fictional session preference. A simulated agent proposes a small change. The app stages it without changing the preference, displays it for human review, and updates the preference only on explicit approval. Rejection leaves it unchanged. Replaying the same message is rejected.

The example deliberately uses no real workouts, health information, mailboxes, API keys, device identifiers or network calls. It is a demonstration of state management, not exercise or medical advice.

## Next steps

- Build a transport adapter contract with authenticated message binding and privacy controls.
- Validate a separate, consented integration using synthetic test records.
- Publish independently reproducible integration tests before claiming FitnessMate uses the bridge.
