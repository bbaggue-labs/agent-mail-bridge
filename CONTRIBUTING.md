# Contributing

Open an issue describing a reproducible problem or proposed improvement. Do not include personal data, credentials, or production message bodies. Use synthetic examples.

Run `python -m unittest discover -s tests -v` after installing from the checkout. Changes to the protocol should include negative test cases and compatibility notes. Keep the core transport-neutral and human approval mandatory. Transport adapters must document authentication and privacy assumptions.
