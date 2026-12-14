"""Synthetic FitnessMate-inspired review flow. No network, real records or advice."""
from pathlib import Path
from tempfile import TemporaryDirectory

from agent_mail_bridge import Bridge, ProtocolError, decode, encode, make_proposal


def validate_preferences(changes, state):
    return (
        set(changes) == {"demo_session_slots"}
        and type(changes["demo_session_slots"]) is int
        and 1 <= changes["demo_session_slots"] <= 5
    )


def main():
    with TemporaryDirectory() as tmp:
        bridge = Bridge(
            Path(tmp) / "demo.db",
            initial_state={"demo_session_slots": 2},
            allowed_keys={"demo_session_slots"},
            validate_changes=validate_preferences,
        )
        request = bridge.request({"scenario": "fictional planning simulation"})
        # This is a simulated response, not a call to a real AI model.
        proposal = make_proposal(
            decode(encode(request)),
            {"demo_session_slots": 3},
            "Illustrate a one-step change to a fictional planning preference.",
        )
        body = encode(proposal)
        response_id = bridge.receive(body)
        pending, status = bridge.review(response_id)
        print("Before review:", bridge.snapshot())
        print("Proposed changes:", pending["changes"])
        print("Review status:", status)
        decision = input("Approve the fictional change? [y/N] ").strip().lower()
        if decision == "y":
            print("Approved:", bridge.approve(response_id))
        else:
            bridge.reject(response_id)
            print("Rejected:", bridge.snapshot())

        try:
            bridge.receive(body)
        except ProtocolError:
            print("Replay blocked.")
        else:
            raise AssertionError("Replay should not be accepted")


if __name__ == "__main__":
    main()
