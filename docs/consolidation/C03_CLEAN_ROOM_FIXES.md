# C03 candidate: clean-room regression fixes

Tracks #16. Parent f0328a54470ae5cd7879f72de60880e6fcd859c3 (PR #13). Source-level fixes based on actual failing runs 46422497973 and 46422497960.

1. .gitignore is a living repository control. Verify its historical IJ06 bytes using the already-pinned archive mechanism; do not mutate either manifest. Regression controls verify original, wrong, absent and tampered bytes.
2. Initialize the local temporary-directory parent in Wave C fixtures rather than depending on a workstation directory.
3. N02RR CPU replay requires only the sealed task builder and deterministic telemetry method. Inject a narrow offline fixture instead of constructing a physical ControllerV2 (which hashes local engine/weight files). Production controller and historical raw evidence are unchanged. Cleanup is registered before constructing the battery.

Acceptance: run historical manifest regression and existing full replay/mutation controls in clean Windows/Linux CI. Verify actual inherited evidence digests, including historical source identities; do not reinterpret a software fixture as physical qualification. No existing checks disabled. Remaining C03 work: #9 msvcrt platform isolation, #11 R0 runner fixtures, #11/#15 Atlas digest root cause and remaining CI regressions. No changes to original research branches.

Status: candidate submitted; local full regression and precommit repository scan NOT_RUN (connector-only); exact-head hosted CI required before any adoption.

## Follow-up from actual CI
PR run 46534866776: 1,172 passed, 7 failed, 6 skipped, 72 subtests passed. The first fixes removed the binary dependency but exposed Windows path separator, DualPath temporary root and platform-specific scanner test assumptions. This follow-up resolves legacy artifact paths at read time (rejects traversal/absolute/drive/stream escapes; existing bytes and hashes unchanged), initializes the DualPath fixture root, and uses a synthetic scanner-positive shape independent of host identity. Two new path controls. A modified replay implementation must be requalified before real consumer use. New exact-head CI pending.
