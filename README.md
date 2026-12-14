# Agent Mail Bridge

A small, transport-neutral Python reference implementation for applications that ask AI agents for asynchronous, structured setting changes. The application can send a framed JSON request via an authenticated channel, receive a proposal, and present it for explicit human approval. The agent never directly applies a change.

**Status:** initial prototype (0.1.0). No external adoption or production readiness is claimed. This is a new standalone implementation inspired by the request/reply and versioned strategy design of an existing personal application; it is not extracted production code or an official OpenAI integration.

## Why

AI agent replies are often plain text, may contain stale data or quoted previous messages, and should not be allowed to silently change application settings. This library demonstrates a narrow boundary between a proposal and an authorized state change.

- Strict JSON framing and field validation; duplicate keys and extraneous text are rejected.
- UUID correlation between request and proposal; one accepted proposal per request.
- Version and expiration checks, repeated at approval time.
- Application-defined setting allowlist and required domain validator.
- Transactional SQLite state, pending review, approval and rejection.
- No dependencies beyond Python's standard library.

## Real-world motivation: FitnessMate

This project grew out of a private, actively developed Android and Wear OS fitness application called **FitnessMate**. Its existing workflow uses versioned messages to request AI coaching feedback, review proposed strategy changes, and apply only explicitly approved changes to a subsequent session.

The standalone Python bridge in this repository is a new reference implementation of that pattern, **not a library currently integrated into FitnessMate**. The private app's source and user records are not published.

- [FitnessMate architecture case study](docs/fitnessmate-case-study.md) — existing application workflow, validation boundaries, and development status.
- [Runnable synthetic fitness example](examples/fitnessmate_demo.py) — demonstrates a proposed setting change, pending review, explicit approval or rejection, and replay protection.

```sh
python -m pip install .
python examples/fitnessmate_demo.py
```

The demo is a local simulation, not a medical recommendation, live email integration or agent API call.

### Screenshots from the existing app

<table>
<tr><th>Review an agent suggestion (Android)</th><th>Approved plan (Android)</th><th>Versioned plan (Wear OS)</th></tr>
<tr>
<td><img src="docs/images/fitnessmate-proposal-review.png" width="310" alt="FitnessMate QA: agent suggestion with accept and reject controls"></td>
<td><img src="docs/images/fitnessmate-approved-phone.png" width="190" alt="FitnessMate QA: approved versioned plan on the phone"></td>
<td><img src="docs/images/fitnessmate-approved-watch.png" width="170" alt="FitnessMate QA: versioned plan on the watch"></td>
</tr>
</table>

*Actual screenshots of the private FitnessMate app running in isolated Android/Wear OS QA emulators (not generated mockups). These separate test scenarios illustrate the design; they do not establish live email delivery, device-to-device synchronization, or integration of this Python bridge. Korean UI captions are explained in the [case study screenshot gallery](docs/fitnessmate-case-study.md#screenshots).*

## Quick start

Python 3.10 or later is required. From the source checkout:

```sh
python -m pip install .
python -m unittest discover -s tests -v
python examples/local_demo.py
```

The example uses synthetic data, a temporary database and an interactive approval prompt. It does not contact an email service or AI model.

## Workflow

```text
Application -> request -> authenticated transport -> agent
Application <- proposal <- authenticated transport <- agent
Application -> schema/correlation/version/domain checks -> pending review
Human -> explicit approve/reject -> application state transaction
```

The library supplies `Bridge.request`, `encode`, `decode`, `make_proposal`, `Bridge.receive`, `Bridge.review`, `Bridge.approve`, `Bridge.reject`, and `Bridge.snapshot`. See [protocol.md](protocol.md) for the exact envelope and failure behavior.

## Integration boundaries

The application owns transport authentication, TLS, user authorization, consent, email/MIME parsing, redaction, resource limits, and domain validation. The sample is not a Gmail connector and does not communicate directly with any commercial agent product. Never connect untrusted mail directly to `receive` without authenticating the sender and the message. Never expose `approve` to the model. Do not pass sensitive records in request context unless the user has authorized that transfer. SQLite stores local request and proposal content in plaintext; use appropriate storage controls and retention in a real deployment.

## Roadmap

- Document a real transport adapter interface and authenticated message binding.
- Add a user review UI example and configurable retention.
- Test integration with a consenting application using synthetic or redacted data.
- Publish an initial tagged release after maintainer review and CI validation.

The roadmap describes intended work, not completed integrations. Feedback and reproducible bug reports are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## License

MIT.
