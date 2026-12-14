"""Strict message framing and transactional, versioned proposal application.

The caller must authenticate the transport and operator before calling methods.
This module never sends email or executes model-generated commands.
"""
import json
import math
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

BEGIN = "-----BEGIN AGENT BRIDGE JSON-----"
END = "-----END AGENT BRIDGE JSON-----"
MAX_BYTES = 49_152
MAX_DEPTH = 20
REQUEST = {"schema_version", "type", "request_id", "base_revision", "expires_at", "context"}
PROPOSAL = {"schema_version", "type", "response_id", "request_id", "base_revision", "expires_at", "changes", "reason"}


class ProtocolError(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise ProtocolError(message)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _constant(value):
    raise ProtocolError("non-finite JSON number")


def _check_value(value, depth=0):
    _require(depth <= MAX_DEPTH, "JSON nesting limit exceeded")
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float:
        _require(math.isfinite(value), "non-finite JSON number")
    elif type(value) is list:
        for item in value:
            _check_value(item, depth + 1)
    elif type(value) is dict:
        for key, item in value.items():
            _require(type(key) is str, "JSON object keys must be strings")
            _check_value(item, depth + 1)
    else:
        raise ProtocolError("unsupported JSON value")


def _uuid(value):
    try:
        return type(value) is str and str(uuid.UUID(value)) == value and uuid.UUID(value).int != 0
    except (ValueError, TypeError, AttributeError):
        return False


def _dump(value):
    _check_value(value)
    try:
        raw = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"), sort_keys=True)
        _require(len(raw.encode("utf-8")) <= MAX_BYTES, "message too large")
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ProtocolError("invalid JSON value") from exc
    return raw


def _validate(obj):
    _require(type(obj) is dict, "message must be an object")
    _require(type(obj.get("schema_version")) is int and obj["schema_version"] == 1, "unsupported schema")
    kind = obj.get("type")
    _require(kind in ("request", "proposal"), "unknown message type")
    _require(set(obj) == (REQUEST if kind == "request" else PROPOSAL), "incorrect message fields")
    _require(_uuid(obj["request_id"]), "invalid request ID")
    _require(type(obj["base_revision"]) is int and obj["base_revision"] >= 0, "invalid base revision")
    _require(type(obj["expires_at"]) is int and obj["expires_at"] > 0, "invalid expiration")
    if kind == "request":
        _require(type(obj["context"]) is dict, "context must be an object")
    else:
        _require(_uuid(obj["response_id"]) and obj["response_id"] != obj["request_id"], "invalid response ID")
        _require(type(obj["changes"]) is dict and bool(obj["changes"]), "changes must be a nonempty object")
        _require(type(obj["reason"]) is str and 0 < len(obj["reason"].strip()) <= 2000, "invalid reason")
    _dump(obj)
    return obj


def encode(obj):
    """Return an exact standalone text frame; no signatures or quotes."""
    return f"{BEGIN}\n{_dump(_validate(obj))}\n{END}\n"


def decode(body):
    """Reject extra text, quoted-only replies, duplicate keys, and invalid JSON."""
    _require(type(body) is str, "body must be text")
    try:
        _require(len(body.encode("utf-8")) <= MAX_BYTES + len(BEGIN) + len(END) + 8, "message too large")
    except UnicodeError as exc:
        raise ProtocolError("invalid Unicode") from exc
    lines = body.replace("\r\n", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    _require(len(lines) >= 3 and lines[0] == BEGIN and lines[-1] == END, "invalid frame")
    raw = "\n".join(lines[1:-1])
    _require(len(raw.encode("utf-8")) <= MAX_BYTES, "message too large")
    try:
        obj = json.loads(raw, object_pairs_hook=_pairs, parse_constant=_constant)
    except (ValueError, RecursionError) as exc:
        raise ProtocolError("invalid JSON") from exc
    return _validate(obj)


def make_proposal(request, changes, reason, *, expires_at=None):
    _validate(request)
    _require(request["type"] == "request", "expected request")
    return _validate({"schema_version": 1, "type": "proposal", "request_id": request["request_id"],
        "response_id": str(uuid.uuid4()), "base_revision": request["base_revision"],
        "expires_at": request["expires_at"] if expires_at is None else expires_at,
        "changes": changes, "reason": reason})


class Bridge:
    """A SQLite-backed single-app workflow. State is a flat JSON object.

    `allowed_keys` defines which top-level settings may change. The application
    should supply `validate_changes` for domain-specific types/ranges. This is
    not an authentication boundary; only trusted application code may call it.
    """
    def __init__(self, path, *, initial_state, allowed_keys, validate_changes, clock=time.time):
        _require(type(initial_state) is dict, "initial state must be an object")
        _require(callable(validate_changes), "a domain validator is required")
        self.path = str(Path(path))
        _require(self.path != ":memory:", "use a persistent database file")
        self.allowed_keys = frozenset(allowed_keys)
        _require(all(type(k) is str for k in self.allowed_keys), "invalid allowed keys")
        self.validate_changes = validate_changes
        self.clock = clock
        with self._tx() as db:
            db.execute("CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, body TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS requests (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS proposals (id TEXT PRIMARY KEY, request_id TEXT NOT NULL UNIQUE REFERENCES requests(id), body TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','approved','rejected')))")
            db.execute("INSERT OR IGNORE INTO state VALUES (1,0,?)", (_dump(initial_state),))

    @contextmanager
    def _tx(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    @staticmethod
    def _state(db):
        revision, raw = db.execute("SELECT revision,body FROM state WHERE id=1").fetchone()
        return revision, json.loads(raw)

    def snapshot(self):
        with self._tx() as db:
            return self._state(db)

    def request(self, context, *, ttl_seconds=3600):
        _require(type(ttl_seconds) is int and 1 <= ttl_seconds <= 7 * 86400, "invalid TTL")
        with self._tx() as db:
            revision, _ = self._state(db)
            req = _validate({"schema_version": 1, "type": "request", "request_id": str(uuid.uuid4()),
                "base_revision": revision, "expires_at": int(self.clock()) + ttl_seconds, "context": context})
            db.execute("INSERT INTO requests VALUES (?,?)", (req["request_id"], _dump(req)))
            return req

    def _eligible(self, db, proposal):
        row = db.execute("SELECT body FROM requests WHERE id=?", (proposal["request_id"],)).fetchone()
        _require(row is not None, "unknown request")
        req = json.loads(row[0])
        revision, state = self._state(db)
        _require(proposal["base_revision"] == req["base_revision"] == revision, "stale revision")
        _require(self.clock() < proposal["expires_at"] <= req["expires_at"], "expired or extended proposal")
        _require(set(proposal["changes"]).issubset(self.allowed_keys), "setting not allowed")
        # Copy to keep an application validator from mutating the actual proposal.
        try:
            accepted = self.validate_changes(json.loads(_dump(proposal["changes"])), json.loads(_dump(state)))
        except Exception as exc:
            raise ProtocolError("application rejected changes") from exc
        _require(accepted is True, "application rejected changes")
        return revision, state

    def receive(self, body):
        """Stage a proposal from an already authenticated transport; never apply it."""
        obj = decode(body)
        _require(obj["type"] == "proposal", "expected proposal")
        with self._tx() as db:
            self._eligible(db, obj)
            try:
                db.execute("INSERT INTO proposals VALUES (?,?,?,'pending')", (obj["response_id"], obj["request_id"], _dump(obj)))
            except sqlite3.IntegrityError as exc:
                raise ProtocolError("duplicate response or request already answered") from exc
        return obj["response_id"]

    def review(self, response_id):
        """Return a proposal and status for the application's human review UI."""
        with self._tx() as db:
            row = db.execute("SELECT body,status FROM proposals WHERE id=?", (response_id,)).fetchone()
            _require(row is not None, "unknown proposal")
            return json.loads(row[0]), row[1]

    def approve(self, response_id):
        """Call only after an authenticated operator has explicitly approved."""
        with self._tx() as db:
            row = db.execute("SELECT body,status FROM proposals WHERE id=?", (response_id,)).fetchone()
            _require(row is not None and row[1] == "pending", "proposal is not pending")
            obj = json.loads(row[0])
            revision, state = self._eligible(db, obj)
            state.update(obj["changes"])
            db.execute("UPDATE state SET revision=?,body=? WHERE id=1", (revision + 1, _dump(state)))
            db.execute("UPDATE proposals SET status='approved' WHERE id=?", (response_id,))
            return revision + 1, state

    def reject(self, response_id):
        with self._tx() as db:
            changed = db.execute("UPDATE proposals SET status='rejected' WHERE id=? AND status='pending'", (response_id,)).rowcount
            _require(changed == 1, "proposal is not pending")
