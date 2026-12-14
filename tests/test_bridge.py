import tempfile
import unittest
from pathlib import Path
from agent_mail_bridge import Bridge, ProtocolError, encode, decode, make_proposal


class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.now = 1000
        self.path = Path(self.tmp.name) / 'state.db'
        self.validator = lambda changes, state: all(type(v) is int and 1 <= v <= 10 for v in changes.values())
        self.bridge = Bridge(self.path, initial_state={'level': 2}, allowed_keys={'level'}, validate_changes=self.validator, clock=lambda: self.now)
        self.request = self.bridge.request({'example': True})
        self.proposal = make_proposal(self.request, {'level': 3}, 'Example change')

    def stage(self, proposal=None):
        return self.bridge.receive(encode(proposal or self.proposal))

    def test_roundtrip(self):
        self.assertEqual(decode(encode(self.proposal)), self.proposal)

    def test_staging_does_not_apply(self):
        response_id = self.stage()
        self.assertEqual(self.bridge.snapshot(), (0, {'level': 2}))
        self.assertEqual(self.bridge.review(response_id), (self.proposal, 'pending'))
        self.assertEqual(self.bridge.approve(response_id), (1, {'level': 3}))
        self.assertEqual(self.bridge.review(response_id)[1], 'approved')

    def test_persistence(self):
        self.bridge.approve(self.stage())
        reopened = Bridge(self.path, initial_state={'level': 99}, allowed_keys={'level'}, validate_changes=self.validator)
        self.assertEqual(reopened.snapshot(), (1, {'level': 3}))

    def test_duplicate_response(self):
        self.stage()
        with self.assertRaises(ProtocolError):
            self.stage()

    def test_second_response_to_same_request(self):
        self.stage()
        with self.assertRaises(ProtocolError):
            self.stage(make_proposal(self.request, {'level': 4}, 'Another'))

    def test_reject(self):
        response_id = self.stage()
        self.bridge.reject(response_id)
        self.assertEqual(self.bridge.review(response_id)[1], 'rejected')
        with self.assertRaises(ProtocolError):
            self.bridge.approve(response_id)
        self.assertEqual(self.bridge.snapshot(), (0, {'level': 2}))

    def test_stale_approval(self):
        a = self.stage()
        b = self.stage(make_proposal(self.bridge.request({}), {'level': 4}, 'Another'))
        self.bridge.approve(a)
        with self.assertRaises(ProtocolError):
            self.bridge.approve(b)
        self.assertEqual(self.bridge.snapshot(), (1, {'level': 3}))

    def test_expired_approval(self):
        response_id = self.stage()
        self.now = self.proposal['expires_at']
        with self.assertRaises(ProtocolError):
            self.bridge.approve(response_id)
        self.assertEqual(self.bridge.snapshot(), (0, {'level': 2}))

    def test_extended_expiration(self):
        with self.assertRaises(ProtocolError):
            self.stage(make_proposal(self.request, {'level': 3}, 'Example', expires_at=self.request['expires_at'] + 1))

    def test_unknown_request(self):
        obj = dict(self.proposal, request_id='57bd263a-f244-4d91-8bda-9aa3be809d6d')
        with self.assertRaises(ProtocolError):
            self.stage(obj)

    def test_allowlist(self):
        with self.assertRaises(ProtocolError):
            self.stage(make_proposal(self.request, {'admin': 1}, 'Invalid key'))

    def test_domain_validator(self):
        for v in (True, '3', 99):
            with self.assertRaises(ProtocolError):
                self.stage(make_proposal(self.request, {'level': v}, 'Invalid value'))

    def test_quoted_reply(self):
        with self.assertRaises(ProtocolError):
            decode('\n'.join('> ' + line for line in encode(self.proposal).splitlines()))

    def test_extra_text(self):
        with self.assertRaises(ProtocolError):
            decode(encode(self.proposal) + 'signature')

    def test_duplicate_keys(self):
        with self.assertRaises(ProtocolError):
            decode(encode(self.proposal).replace('"schema_version":1', '"schema_version":1,"schema_version":1'))

    def test_unknown_field(self):
        with self.assertRaises(ProtocolError):
            encode(dict(self.proposal, confirmed=True))

    def test_oversized(self):
        with self.assertRaises(ProtocolError):
            self.bridge.request({'data': 'a' * 50000})

    def test_nonfinite(self):
        with self.assertRaises(ProtocolError):
            self.bridge.request({'bad': float('nan')})

    def test_boolean_revision_rejected(self):
        with self.assertRaises(ProtocolError):
            encode(dict(self.proposal, base_revision=False))

    def test_crlf(self):
        self.assertEqual(decode(encode(self.proposal).replace('\n', '\r\n')), self.proposal)


if __name__ == '__main__':
    unittest.main()
