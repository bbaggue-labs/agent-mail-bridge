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

## Screenshots

These are screenshots captured from the actual FitnessMate application, not generated UI concepts. The first four are separate QA emulator scenarios from builds 34–35; the final watch screenshot is a build 33 real-device capture. The Android proposal test used synthetic messages and a mock mail boundary, and the approved-plan phone test used isolated synthetic data. These screenshots do **not** document a single live end-to-end transaction, external adoption, or integration with the public Python bridge.

| Request and review inbox (Android) | Review a one-visit suggestion (Android) |
| --- | --- |
| <img src="images/fitnessmate-request-review.png" width="240" alt="Empty plan review inbox and request button"> | <img src="images/fitnessmate-proposal-review.png" width="390" alt="Mock suggestion with expiry and accept or reject controls"> |
| Request a plan, check for replies, or import an agreed plan. No active approved strategy is shown. | Read the suggestion and reason, then choose to accept it for the next visit or reject it. |

| Approved plan (Android) | Versioned plan (Wear OS emulator) |
| --- | --- |
| <img src="images/fitnessmate-approved-phone.png" width="240" alt="Approved plan version 1 on Android, watch receipt unconfirmed"> | <img src="images/fitnessmate-approved-watch.png" width="210" alt="Version 1 plan in Wear OS QA"> |
| The app displays a versioned plan, validity window, edit/prepare controls, and explicitly notes that watch receipt is unconfirmed. | A separate Wear OS QA scenario displays the approved plan entry and version. |

### Physical watch UI

<img src="images/fitnessmate-physical-watch.png" width="220" alt="FitnessMate build 33 on a physical Galaxy Watch displaying its workout selection screen">

Build 33 real-device QA screenshot: FitnessMate's workout selection interface indicates a connected Fold7. This is evidence of an app running on a physical watch, not evidence of the bridge's deployment or of a live AI request/reply.

**Publication scope:** UI captures only, cropped where appropriate and re-encoded to omit original image metadata. No private source code, credentials, mailbox contents, database files, or personal health records are provided.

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
