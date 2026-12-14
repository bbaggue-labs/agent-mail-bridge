"""Local demonstration with entirely synthetic data; no mail or AI API calls."""
from pathlib import Path
from tempfile import TemporaryDirectory
from agent_mail_bridge import Bridge, decode, encode, make_proposal

with TemporaryDirectory() as tmp:
    bridge = Bridge(Path(tmp) / 'demo.db', initial_state={'daily_limit': 5},
                    allowed_keys={'daily_limit'},
                    validate_changes=lambda c, s: type(c.get('daily_limit')) is int and 1 <= c['daily_limit'] <= 10)
    request_body = encode(bridge.request({'completed_items': 5}))
    proposal_body = encode(make_proposal(decode(request_body), {'daily_limit': 6}, 'Synthetic example'))
    response_id = bridge.receive(proposal_body)
    print('Before approval:', bridge.snapshot())
    print('Pending proposal:', bridge.review(response_id))
    if input('Approve the proposed change? [y/N] ').lower() == 'y':
        print('After approval:', bridge.approve(response_id))
    else:
        bridge.reject(response_id)
        print('Rejected; state unchanged:', bridge.snapshot())
