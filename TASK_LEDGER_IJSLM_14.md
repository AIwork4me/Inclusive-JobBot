# IJ-SLM-1.4 task ledger

| Scope | Status | Evidence |
|---|---|---|
| P0.1 EAE reconciliation and progressive release request | PASS | [Mission order](docs/IJSLM_14_MISSION_ORDER.md) · [Request](docs/IJSLM_14_EAE_PROGRESSIVE_RELEASE_REQUEST.md) · [Machine-readable request](evidence/IJSLM/14/eae-progressive-release-request.json) · [Receipt](evidence/IJSLM/14/eae-progressive-request-receipt.json) |
| P0.1 historical evidence preservation audit | PASS | IJ-SLM-1.3 verdicts and sealed evidence untouched (see [mission state](MISSION_STATE_IJSLM_14.json) `historical_preserved`) |
| P0.2 Runner exact-authorization verification | PASS (CPU controls) | [Execution integrity report](reports/IJSLM_14_EXECUTION_INTEGRITY.md) · [Gate](benchmarks/slm10/eae_gate.py) · [11 integrated negative controls](tests/regression/slm10/test_eae_gate.py) |
| P0.3 exact numerical candidate verification | PASS (with stated limits) | [Candidate identity verification](evidence/IJSLM/14/candidate-identity-verification.json) · 480/480 pairs recomputed from raw arrays; boot-log capture required at every future launch |
| P1 C4 one-hour engineering admission | BLOCKED (runner ready) | Awaiting IJEVAL release of S1. Campaign runner built and CPU-controlled: [c4_engineering.py](benchmarks/slm10/c4_engineering.py) · [8 controls](tests/regression/slm10/test_c4_engineering.py) · [frozen roster](evidence/IJSLM/14/c4-engineering-roster.json) `af9475e3…` |
| P2 C4/C5 semantic (240) + stability (300) | BLOCKED | Awaiting IJEVAL releases of S2/S3 |
| P3 C0–C3 causal matrix (1,080 slots) | BLOCKED | Awaiting IJEVAL release of S6 |
| P4 representative resource profile | BLOCKED | Awaiting IJEVAL release of S4 |
| P5 8 h / 24 h soak | BLOCKED | Awaiting S1 pass + exact extension release |
| P6 Factory candidate preparation | NOT_RUN | Contract and profiles updated only after qualified evidence |
| P7 Vulkan source-level investigation | IN_PROGRESS | [Source mapping](reports/IJSLM_14_VULKAN_SOURCE_INVESTIGATION.md): fused coopmat V read via `tensorLayoutV` clamp specialization is the root-cause candidate; perturbation matrix registered, CPU-prepared, no GPU dispatch |
