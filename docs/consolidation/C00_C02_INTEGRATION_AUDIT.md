# C00–C02: repository integration audit and research-baseline disposition

Tracks #16. Snapshot: [C00_SNAPSHOT.json](C00_SNAPSHOT.json). Scope: remote metadata, comparison ancestry, PR descriptions, selected source and failing Actions logs. The default head is `0592c319ab341f70bda979874697386e33ccc680`. All eight existing PRs remain draft.

## Critical findings
- #2 -> #4 -> #6 is a linear historical stack. #8 is 17 ahead / 7 behind the current #6, forked at fe56f324. #9 is 99 ahead of #6. #11 is 81 ahead of #8. #13 is 51 ahead / 59 behind the latest #11, forked at bc4555e. #15 descends from #13 by seven commits. These are ancestry comparisons, not complete dependency closure.
- #8/#13: historical IJ06 artifact verifier reports .gitignore digest mismatch (runs 45961914157, 46422497973). Do not regenerate an old manifest to make CI green.
- #9: Linux imports Windows-only msvcrt (run 46532471352 at previous head 426c13b). Recheck the new pinned head.
- #11/#13/#15: tests assume a local llama-server.exe; #13/#15 also assume .runtime exists. Clean-room regression failures are separate from physical evidence.
- #11/#15: Atlas artifact verification fails (runs 46444485280, 46459343956). Determine which files differ before changing any manifest.
- #15 reports historical path disclosure. Audit history; no rewrite without separate owner authorization.

## C02 decision: BLOCKED for whole-PR merge
The old #2/#4/#6 heads are preserved research baselines, not stable product releases. CI at those heads is green (11/11, 10/10, 14/14). #2 still has AG-06/AG-11 and independent qualification open. #4 has failed capability gates and superseded scorer semantics. #6 reports A1/F0 and formal Oracle/AEVE qualification open. Preserve negative results and link replacements; do not promote them to qualified model capabilities.

The owner requested research/stable separation. A whole-PR merge would import large research trees before a stable-asset inventory and source-level independent review. Instead preserve the existing heads, prepare small scoped extraction PRs and retain explicit research references. Before any historical merge, verify all frozen manifests, review source-level safety and supersession, obtain independent approval, use exact-head/target checks, and run post-merge CI. Do not change original PR metadata, bases or research worktrees until their owners reconcile ongoing work.

## Acceptance and next steps
C00 remote ancestry/CI snapshot delivered; full file-level review and clean clone audit NOT_RUN. C01 proposed in ENGINEERING_GOVERNANCE.md. C02 final independent acceptance BLOCKED; no merge. C03 and C04 use separate branches. No GPU execution, no release, no change to physical authorization. Historical data is not reclassified.
