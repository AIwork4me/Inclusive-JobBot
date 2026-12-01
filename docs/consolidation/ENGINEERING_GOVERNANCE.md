# Research-to-engineering delivery policy (proposed v0.1)

This policy supplements AGENTS.md; existing safety and evidence rules take precedence. Adoption requires review of this PR. Tracks #16.

## Two lanes
- Research lane: mission/* branches, hypothesis/preregistration, frozen roster, raw evidence, negative findings, immutable manifests, scoped conclusions. A research milestone can be archived despite scientific failure; never relabel FAIL, BLOCKED or NOT_RUN. Avoid using research branches as product dependencies.
- Engineering lane: engineering/* branches, based on the integrated stable line, short-lived single-purpose PRs, public contracts, dependency lock, deterministic tests and versioned releases. No research expansion or physical test matrix in the same PR.
- Promotion: explicit source SHA and blob identity, minimal dependency closure, scope and excluded claims, reproducible tests, mutation and security controls where relevant, independent reviewer, exact-head CI and release notes. Do not import live qualification certificates, hardware secrets or production authorization; changes require fresh qualification.

## Required gates
1. L0 static/security/privacy: scan tracked files, dependencies and staged changes; no local identities or large binaries.
2. L1 unit/negative/mutation: deterministic CPU tests; do not hide failed assertions by skipping.
3. L2 integration: clean Windows/Linux checkouts, isolated temp directories, explicit adapters, no local runtime binaries or weights required for software tests.
4. L3 evidence replay: pinned source and raw artifact digests, original denominator and eligibility, separate historical provenance from living files. Historical manifests remain immutable; missing or changed evidence fails closed.
5. L4 physical qualification and L5 business acceptance: separate scopes and authorization, never inferred from software PASS.

## Pull request discipline
One contract, component or independently reviewable fix per PR; target 200–500 effective lines where practical (explain exceptions for exact-source extraction). Document source/target HEAD, source provenance, test command/output, risk, rollback, and ownership. Freeze an independent review SHA. Recheck ancestry and CI after any head/base change; use merge-commit/expected-head checks when preserving history. No force pushes, no historical evidence rewrite, no concurrent writes to research branches. Do not merge drafts or failed/pending checks. CI must remain fail-closed; a policy proposal is not enforcement until required checks are configured.

## Evidence and release
Keep research captures with content-addressed manifests and retention policy; do not delete existing evidence. Consider external immutable storage only after access and replay are validated. Stable component versions use SemVer and machine-readable contracts. Distinguish software candidate, physical qualification and commercial release. No GPU or publication authorization inherited from a different branch or test double.

## Current migration
C00–C04 in issue #16. Retain all original draft PRs until individual disposition is reviewed. First extract the reusable EAE kernel, then SDK/runtime interfaces and capability registry; Factory only consumes qualified versions. Do not start production job development before existing IJ-0 prerequisite gates are satisfied.
