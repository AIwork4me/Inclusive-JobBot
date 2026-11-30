"""Fail-closed EAE consumer gate for released IJ-SLM dispatch scopes.

The gate is the Runner-side enforcement surface required before any provider
dispatch in an IJEVAL-released scope. Every admission derives from a released
authorization record whose checksum is verified here, every event lands in a
tamper-evident persistent ledger shared across processes, and any tampering,
ceiling exhaustion, revocation or critical canary failure refuses all further
dispatch. Without a released record the gate admits nothing.

The runtime and weight manifests handed to :class:`Gate` must be produced from
the verified effective launch (verified child-process environment, loaded
module digests, physical GPU lease), not from a configuration string.
"""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
import threading
from contextlib import contextmanager
from functools import wraps
from pathlib import Path

from evaluation.aeve.runtime import canonical

from .git_identity import git_head

RELEASE_SCHEMA = "eae.release/1"
LEDGER_SCHEMA = "eae.ledger/1"
GENESIS = "0" * 64
EPISODE_OPEN = ("planned", "authorized")


class AuthorizationDenied(Exception):
    """The gate refuses the requested dispatch; the reason is recorded."""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _text(value, label):
    if not isinstance(value, str) or not value:
        raise AuthorizationDenied(f"release {label} is missing")
    return value


def _exact(actual, expected, label):
    if actual != expected:
        raise AuthorizationDenied(f"{label} differs from the released binding")


def authorization_checksum(record):
    """Checksum over the canonical release content without the checksum field."""
    content = {key: value for key, value in record.items() if key != "authorization_checksum"}
    return sha256(canonical(content)).hexdigest()


class _Ledger:
    """Append-only digest-chained ledger with a whole-file lock per write."""

    def __init__(self, path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_path = path.with_name(path.name + ".lock")
        self._thread_lock = threading.RLock()
        self._depth = 0
        self.entries = []
        with self.transaction():
            pass

    @contextmanager
    def transaction(self):
        """Refresh and hold the ledger lock across check AND append.

        Nested calls reuse the same lock only within this thread. Independent
        processes (or Gate instances) must acquire the same lock file.
        """
        with self._thread_lock:
            if self._depth:
                yield
                return
            with self.lock_path.open("a+b") as lock:
                lock.seek(0)
                try:
                    if os.name == "nt":
                        import msvcrt
                        msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
                    elif os.name == "posix":
                        import fcntl
                        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
                    else:
                        raise AuthorizationDenied("unsupported ledger locking platform")
                except OSError as exc:
                    raise AuthorizationDenied("cannot acquire ledger lock") from exc
                self._depth = 1
                try:
                    self.entries = self._replay()
                    yield
                finally:
                    self._depth = 0
                    lock.seek(0)
                    if os.name == "nt":
                        msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
                    else:
                        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def _replay(self):
        if not self.path.exists():
            return []
        entries = [json.loads(line) for line in self.path.read_bytes().splitlines()]
        previous = GENESIS
        for position, entry in enumerate(entries):
            expected = sha256(canonical([previous, entry["event"], entry["payload"]])).hexdigest()
            if entry["prev"] != previous or entry["digest"] != expected:
                raise AuthorizationDenied(f"ledger entry {position} breaks the digest chain")
            previous = entry["digest"]
        return entries

    def append(self, event, payload):
        with self.transaction():
            entries = self.entries
            previous = entries[-1]["digest"] if entries else GENESIS
            entry = {"schema": LEDGER_SCHEMA, "seq": len(entries), "prev": previous,
                     "at": _now(), "event": event, "payload": payload}
            entry["digest"] = sha256(canonical([previous, event, payload])).hexdigest()
            with self.path.open("ab") as handle:
                handle.write(canonical(entry) + b"\n")
                handle.flush()
                os.fsync(handle.fileno())
            self.entries = entries + [entry]
            return dict(entry)

    def count(self, event, match=None):
        rows = [entry for entry in self.entries if entry["event"] == event]
        if match is not None:
            rows = [entry for entry in rows if match(entry["payload"])]
        return len(rows)

    def last(self, event, **payload_keys):
        for entry in reversed(self.entries):
            if entry["event"] != event:
                continue
            if all(entry["payload"].get(key) == value for key, value in payload_keys.items()):
                return entry
        return None


def _ledger_transaction(method):
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with self.ledger.transaction():
            return method(self, *args, **kwargs)
    return wrapped


class Gate:
    """Verify a release once, then meter every episode and provider dispatch."""

    def __init__(self, release_path, roster_path, runtime_manifest_path, weight_manifest_path,
                 ledger_path, revocation_path):
        paths = [Path(path) for path in (release_path, roster_path, runtime_manifest_path,
                                         weight_manifest_path, revocation_path)]
        for path in paths:
            if not path.is_file():
                raise AuthorizationDenied(f"authorization input is unavailable: {path.name}")
        self.release = json.loads(paths[0].read_bytes())
        _text(self.release.get("schema_version"), "schema_version")
        _exact(self.release["schema_version"], RELEASE_SCHEMA, "release schema")
        if authorization_checksum(self.release) != self.release.get("authorization_checksum"):
            raise AuthorizationDenied("release authorization checksum mismatch")
        release = self.release
        self.scope = _text(release.get("scope_id"), "scope_id")
        self.release_id = _text(release.get("release_id"), "release_id")
        self.certificates = release.get("certificates") or {}
        self.active_certificate = self.certificates.get("active") or {}
        self.supporting = self.certificates.get("supporting") or []
        self.canary_spec = {row["id"]: bool(row["critical"]) for row in release.get("canaries", ())}
        self.budgets = release.get("budgets") or {}
        self.ceilings = release.get("ceilings") or {}
        self.profiles = release.get("profiles") or {}

        roster_bytes = Path(roster_path).read_bytes()
        _exact(sha256(roster_bytes).hexdigest(), release["roster_sha256"], "released roster digest")
        self.roster = json.loads(roster_bytes)
        self.stability = release.get("scope_kind") == "stability"
        if self.stability:
            _exact(sha256(canonical(self.roster.get("stability_task_ids"))).hexdigest(),
                   release["stability_roster_sha256"], "released stability roster digest")
            self.members = set(self.roster.get("stability_task_ids", ()))
        else:
            self.members = {row["public"]["case_id"] for row in self.roster.get("tasks", ())}
        if not self.members:
            raise AuthorizationDenied("released roster is empty")

        manifest = json.loads(paths[2].read_bytes())
        _exact(manifest, release.get("runtime") or {}, "effective runtime manifest")
        weights = json.loads(paths[3].read_bytes())
        _exact(weights, self.profiles, "weight manifest")

        self.revocation_path = paths[4]
        self.ledger = _Ledger(Path(ledger_path))
        with self.ledger.transaction():
            bound = self.ledger.last("RELEASE_BOUND")
            if self.ledger.entries and (
                    bound is None or bound["payload"]["release_id"] != self.release_id
                    or bound["payload"]["checksum"] != self.release["authorization_checksum"]):
                raise AuthorizationDenied("ledger belongs to a different release")
            if not self.ledger.entries:
                self.ledger.append("RELEASE_BOUND", {"release_id": self.release_id, "scope_id": self.scope,
                                                     "checksum": self.release["authorization_checksum"],
                                                     "git_head": git_head()})
        self.recheck_authority()

    # -- authority ---------------------------------------------------------

    @_ledger_transaction
    def recheck_authority(self):
        """Refuse when the revocation snapshot differs from the release binding
        or revokes the active or any supporting certificate."""
        if not self.revocation_path.exists():
            raise AuthorizationDenied("authority revocation snapshot is unavailable")
        snapshot = self.revocation_path.read_bytes()
        observed = sha256(snapshot).hexdigest()
        _exact(observed, self.release["revocation_snapshot_sha256"], "revocation snapshot digest")
        revoked = {row["certificate_id"] for row in json.loads(snapshot)}
        guarded = {self.active_certificate["certificate_id"]} | {row["certificate_id"] for row in self.supporting}
        if revoked & guarded:
            raise AuthorizationDenied(f"authority revoked a bound certificate: {sorted(revoked & guarded)}")
        self.ledger.append("REVOCATION_RECHECKED", {"release_id": self.release_id,
                                                    "snapshot_sha256": observed})

    # -- episodes ----------------------------------------------------------

    def _check_breaker(self):
        tripped = self.ledger.last("BREAKER_TRIPPED")
        if tripped is not None and self.ledger.last(
                "BREAKER_RESET", tripped_digest=tripped["digest"]) is None:
            raise AuthorizationDenied(f"persistent circuit breaker is open: {tripped['payload']['reason']}")

    def _check_ceiling(self, episode_scope):
        checks = (("EPISODE_AUTHORIZED", "sdk_episodes"), ("PROVIDER_DISPATCH", "provider_dispatches"))
        for event, key in checks[:2] if episode_scope else checks[1:]:
            limit, used = self.ceilings.get(key), self.ledger.count(event)
            if limit is not None and used >= limit:
                raise AuthorizationDenied(f"{key} ceiling reached: {used}/{limit}")

    @_ledger_transaction
    def admit_episode(self, profile, case_id, language, repeat, episode_id, resume=False):
        """Authorize one SDK episode or refuse with the exact reason."""
        self._check_breaker()
        self._check_ceiling(episode_scope=True)
        if profile not in self.profiles:
            raise AuthorizationDenied(f"profile {profile!r} is outside the release")
        row = self.roster.get("tasks", [])
        languages = {task["public"]["case_id"]: task["public"]["language"] for task in row}
        if self.stability:
            languages = {task["public"]["case_id"]: task["public"]["language"] for task in row
                         if task["public"]["case_id"] in self.members}
        if case_id not in self.members:
            raise AuthorizationDenied(f"case {case_id!r} is outside the released roster")
        _exact(languages[case_id], language, "task language identity")
        fingerprint = sha256(canonical([self.release_id, profile, case_id, language, repeat,
                                        episode_id])).hexdigest()
        open_row = self.ledger.last("EPISODE_AUTHORIZED", episode_fingerprint=fingerprint)
        done = self.ledger.last("EPISODE_CLOSED", episode_fingerprint=fingerprint)
        if resume:
            if open_row is None or done is not None:
                raise AuthorizationDenied("resume requires an authorized, unclosed episode")
            return fingerprint
        if open_row is not None or done is not None or self.ledger.count(
                "EPISODE_AUTHORIZED", match=lambda payload: payload["episode_id"] == episode_id):
            raise AuthorizationDenied("episode identity was already used")
        for key, budget in (("max_model_calls", "model_calls"), ("max_tool_calls", "tool_calls")):
            if self.budgets.get(key) is None:
                raise AuthorizationDenied(f"release lacks the {key} budget")
        self.ledger.append("EPISODE_AUTHORIZED", {"episode_id": episode_id, "profile": profile,
                                                  "case_id": case_id, "language": language,
                                                  "repeat": repeat,
                                                  "episode_fingerprint": fingerprint,
                                                  "budgets": dict(self.budgets)})
        return fingerprint

    @_ledger_transaction
    def admit_dispatch(self, episode_fingerprint, kind):
        """Meter one provider request inside an authorized, unclosed episode."""
        self._check_breaker()
        self._check_ceiling(episode_scope=False)
        open_row = self.ledger.last("EPISODE_AUTHORIZED", episode_fingerprint=episode_fingerprint)
        if open_row is None or self.ledger.last("EPISODE_CLOSED", episode_fingerprint=episode_fingerprint):
            raise AuthorizationDenied("dispatch requires an authorized, unclosed episode")
        self.recheck_authority()
        used = self.ledger.count(
            "PROVIDER_DISPATCH",
            match=lambda payload: payload["episode_fingerprint"] == episode_fingerprint
            and payload["kind"] == kind)
        limit = {"model": self.budgets["max_model_calls"], "tool": self.budgets["max_tool_calls"]}.get(kind)
        if limit is None:
            raise AuthorizationDenied(f"unknown dispatch kind {kind!r}")
        if used >= limit:
            raise AuthorizationDenied(f"{kind}-call episode budget exhausted at {limit}")
        entry = self.ledger.append("PROVIDER_DISPATCH", {"episode_fingerprint": episode_fingerprint,
                                                         "episode_id": open_row["payload"]["episode_id"],
                                                         "kind": kind, "index_in_episode": used,
                                                         "cumulative": self.ledger.count("PROVIDER_DISPATCH") + 1})
        return entry["payload"]["cumulative"]

    @_ledger_transaction
    def record_episode(self, episode_fingerprint, status, evidence_sha256):
        if status not in ("completed", "failed", "quarantined", "blocked"):
            raise AuthorizationDenied(f"invalid episode closure status {status!r}")
        if not isinstance(evidence_sha256, str) or len(evidence_sha256) != 64:
            raise AuthorizationDenied("closure evidence digest is missing or malformed")
        if not self.ledger.last("EPISODE_AUTHORIZED", episode_fingerprint=episode_fingerprint):
            raise AuthorizationDenied("closure requires an authorized episode")
        if self.ledger.last("EPISODE_CLOSED", episode_fingerprint=episode_fingerprint):
            raise AuthorizationDenied("episode is already closed")
        self.ledger.append("EPISODE_CLOSED", {"episode_fingerprint": episode_fingerprint,
                                              "status": status, "evidence_sha256": evidence_sha256})

    # -- canaries and breaker ----------------------------------------------

    @_ledger_transaction
    def record_canary(self, canary_id, passed, detail=""):
        if canary_id not in self.canary_spec:
            raise AuthorizationDenied(f"canary {canary_id!r} is outside the released canary set")
        self.ledger.append("CANARY_RESULT", {"canary_id": canary_id, "passed": bool(passed), "detail": detail})
        if not passed and self.canary_spec[canary_id]:
            self.trip_breaker(f"critical canary {canary_id} failed", detail)
            raise AuthorizationDenied(f"critical canary {canary_id} failed; breaker is open")

    @_ledger_transaction
    def trip_breaker(self, reason, evidence=""):
        self.ledger.append("BREAKER_TRIPPED", {"release_id": self.release_id, "reason": reason,
                                               "evidence": evidence, "at": _now()})

    @_ledger_transaction
    def authorized_reset(self, reset_record):
        """Reopen dispatch only on an authority-issued reset bound to this release
        and to the exact breaker trip it reopens."""
        tripped = self.ledger.last("BREAKER_TRIPPED")
        if tripped is None:
            raise AuthorizationDenied("breaker is not open")
        _exact(reset_record.get("schema_version"), "eae.breaker-reset/1", "reset schema")
        _exact(reset_record.get("release_id"), self.release_id, "reset release binding")
        _exact(reset_record.get("tripped_digest"), tripped["digest"], "reset breaker binding")
        _exact(reset_record.get("certificate_id"), self.active_certificate.get("certificate_id"),
               "reset certificate identity")
        _exact(reset_record.get("certificate_sha256"), self.active_certificate.get("certificate_sha256"),
               "reset certificate digest")
        if self.ledger.last("BREAKER_RESET", reset_id=reset_record.get("reset_id")) is not None:
            raise AuthorizationDenied("reset identifier was already used")
        if authorization_checksum(reset_record) != reset_record.get("authorization_checksum"):
            raise AuthorizationDenied("reset authorization checksum mismatch")
        self.ledger.append("BREAKER_RESET", {"reset_id": reset_record["reset_id"],
                                             "tripped_digest": tripped["digest"]})


def _selftest(_args):
    raise SystemExit("run the integrated controls with pytest tests/regression/slm10/test_eae_gate.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("selftest",))
    _selftest(parser.parse_args().command)


if __name__ == "__main__":
    main()
