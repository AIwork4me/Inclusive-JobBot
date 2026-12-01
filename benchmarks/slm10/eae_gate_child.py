"""Child probe for the cross-process EAE gate control: one refused dispatch."""

from hashlib import sha256
import sys

from evaluation.aeve.runtime import canonical

from benchmarks.slm10.eae_gate import AuthorizationDenied, Gate


def fingerprint(release_id, profile, case_id, language, repeat, episode_id):
    return sha256(canonical([release_id, profile, case_id, language, repeat, episode_id])).hexdigest()


def main(argv):
    tmp, ledger, revocation = argv[0], argv[1], argv[2]
    try:
        gate = Gate(f"{tmp}/release.json", f"{tmp}/roster.json", f"{tmp}/runtime.json",
                    f"{tmp}/weights.json", f"{tmp}/{ledger}", revocation)
        gate.admit_dispatch(fingerprint("rel-001", "C4", "task-000", "zh", 0, "ep-1"), "model")
    except AuthorizationDenied as denied:
        print(denied, file=sys.stderr)
        return 1
    print("child dispatch was unexpectedly admitted", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
