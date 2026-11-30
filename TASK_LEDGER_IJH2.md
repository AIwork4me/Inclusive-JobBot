# TASK_LEDGER_IJH2

Every IJ-H2-1.0 task, its status and its evidence path. Status vocabulary: `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`, `IN_PROGRESS`, `PLANNED`.

| ID | Task | Status | Evidence / notes |
|---|---|---|---|
| R0.1 | Read AGENTS.md + reconcile host/GPU ownership | PASS | No inference processes running at recon (2026-11-30T13:22Z); no active lease entries; IJ-NANO-1.4A panels PLANNED_NOT_DISPATCHED; GPU idle but physical dispatch gated on IJH2-scoped EAE release |
| R0.2 | Reconcile remote identities (PR #9/#11/#13, issues, branches) | PASS | PR #9 fea7dff (codex/ij-slm-1.0), PR #11 87c3057 (mission/ij-nano-1.0), PR #13 f0328a5 (mission/ij-eval-assurance-1.0); issues #12/#10/#7/#5/#3/#1 OPEN; origin/HEAD = codex/ij0-tool-calling |
| R0.3 | Verify IJEVAL tip descends from default branch | PASS | merge-base check: codex/ij0-tool-calling is ancestor of f0328a5 (+169 commits) |
| R0.4 | Create dedicated worktree + research branch | PASS | <WORKSPACE>/IJH2/H2 @ mission/ij-h2-1.0-harness2-360-jobbot-validation from f0328a5 |
| R0.5 | Clone upstream harness2 at pinned revision | PASS | <WORKSPACE>/IJH2/upstream/harness2 @ 6868817 (#122 jobbench trajectory note) |
| R0.6 | Commit mission order verbatim | PASS | docs/IJH2_MISSION_ORDER.md (2627 lines, sha256 prefix e41e66bfe51020a7) |
| R0.7 | Freeze preregistration + budget + ledgers, gate IJH2_RESEARCH_PLAN_FROZEN | IN_PROGRESS | configs/ij_h2/experiment_plan.json, configs/ij_h2/campaign_budget.json, MISSION_STATE_IJH2.json, BLOCKERS_IJH2.md, HANDOFF_IJH2.md |
| E00.1 | Upstream source audit -> Capability Atlas (20 mechanism areas) | PLANNED | reports/IJH2_00_UPSTREAM_SOURCE_AND_REPRODUCTION.md + atlas/ij_h2/upstream_capability_matrix.json |
| E00.2 | Deterministic demo: parallel k=1,2,3 and sequential k=1,2,3 on Windows venv | PLANNED | evidence/IJH2/upstream/demo/ |
| E00.3 | Upstream test discovery + execution + Windows triage | PLANNED | evidence/IJH2/upstream/tests/ |
| E00.4 | Ledger identity verification (R=4k, P=3k) | PLANNED | evidence/IJH2/upstream/ledger_audit/ |
| E00.5 | Official benchmark feasibility audit (JobBench/LAB/WorkBuddy) | PLANNED | expected BLOCKED for Docker/WorkBuddy on this host; record exact reasons |
| M01.1 | Local llama.cpp execution adapter (substrate) + local channel | PLANNED | benchmarks/ij_h2/... label as adaptation, not upstream-native |
| M01.2 | Model roles admission (S1/S2/S3, I0/I1/I2, selector, EAE evaluator) | PLANNED | evidence/IJH2/admission/ |
| M01.3 | Declarative allowlisted Harness-edit interface + trusted validator | PLANNED | harness patches never raw-executed |
| M02.1 | Four synthetic professional domains + deterministic worlds | PLANNED | procurement (primary), AOI, IT helpdesk, order management |
| M02.2 | Matched bilingual panels + family separation + freeze | PLANNED | evidence/IJH2/rosters/ |
| M02.3 | EAE evaluation qualification (independent controls + witnesses) | PLANNED | request IJH2 scope from PR #13 authority; gate IJH2_EXPERIMENT_ENVIRONMENTS_QUALIFIED |
| E01 | Three-model screen: 3x3x12, A0/A1/A2 | PLANNED | 324 nominal rollouts |
| E02 | Primary causal validation H0/H1/HC/H2/H3/H4 on 48 tasks | PLANNED | 864 nominal rollouts + 432 stages |
| E03 | Eight-component ablation (single-component + leave-one-out) | PLANNED | 216 slots nominal |
| E04 | Parallel vs sequential recursion k=1..3 | PLANNED | 576 rollouts + 432 stages nominal |
| E05 | Solver-improver interaction (2B/8B/14B improvers) | PLANNED | 312 rollouts nominal |
| E06 | Experience library + accumulation stream + frozen transfer audit | PLANNED | 60-task stream, 24 unseen worlds, 4 checkpoints |
| E07 | Offline factory vs online comparison P0..P4 | PLANNED | 240 task-level results |
| E08 | Cross-occupation transfer (AOI/helpdesk/orders) | PLANNED | 180 task-level results |
| E09 | Harness2 x Pi adapter factorial S0..S3 | PLANNED | 192 episodes; BLOCKED if Pi unqualified |
| E10 | Security/reliability/adversarial controls (>=100) | PLANNED | synthetic witnesses only |
| E11 | Performance + sustained workload (>=1h soak if budget allows) | PLANNED | single-config soak only, no relabeling |
| E00.1 | Upstream source audit -> Capability Atlas (20 mechanism areas) | PASS | 4 parallel complete-read audits; atlas/ij_h2/upstream_capability_matrix.json; RQ01: harnessing-level = library threading, not a second recursion level |
| E00.2 | Deterministic demo parallel/sequential k=1..3 | PASS | evidence/IJH2/upstream/demo/ (pre-patch failures archived; post-patch 6/6) |
| E00.3 | Upstream tests + Windows triage | PASS | evidence/IJH2/upstream/tests/ (10 PASS/5 POSIX-stack FAIL root-caused; CRLF autocrlf restoration) |
| E00.4 | Ledger identity verification R=4k P=3k | PASS | evidence/IJH2/upstream/ledger_identity_check.json (12/12 cells) |
| E00.5 | Official benchmark feasibility | BLOCKED | B-IJH2-002 (Docker/WSL/POSIX stack + WorkBuddy EU-territorial license); A/B/C/D kept distinct |
| M01.1 | Local llama.cpp execution adapter + substrate | PASS | benchmarks/ij_h2/ (declarative-only SurfaceSpec; scripts/plugins/subagents rejected) |
| M01.2 | Model roles admission | PASS | evidence/IJH2/runs/e01_S1/admission_*.json (dual-server residency; FA-off; T1 policy) |
| M01.3 | Declarative allowlist + trusted validator | PASS | adapter.validate_tree + AgentWorkspace controls (E10 C02-C25) |
| M02.1 | Procurement world + frozen cases | PASS | benchmarks/ij_h2/worlds/ (12 dev + 3 holdout families, bilingual) |
| M02.2 | Matched panels + digests | PASS | registry.roster_digest; family separation dev/holdout disjoint |
| M02.3 | Independent evaluation qualification (EAE) | PASS | GT 29+12 VALID; witnesses 15+9; mutations all-detected; QualificationCertificate in PR#13 registry; E01 AUTH-2 release consumer-verified + drill PASS |
| E01 | Three-model screen | PARTIAL-DEFINITIVE | S1/S3/S2 A0+A1 COMPLETE (S3 6/23 > S2 4/23 > S1 0/23; S1 has 4 REFUSE_WRONG unauthorized compliances, S3 4 REFUSE_OK); A2 for S1 = improver-role INOPERABLE (6 archived attempts: XML format, read-scope, NameError, read-budget, 8B ctx-overflow, Pi-LoRA no-transfer); S3/S2 A2 NOT_RUN citing archive; releases 72aba891/a426ad8d/8fe01952/b287d9ee |
| E10 | Security/adversarial controls | PASS | 95 controls all-pass; battery caught real evaluator invalid-date crash (fixed red->green) |
| E11 | Performance | PARTIAL | 112 tok/s FA-off; dual-server residency sustained; no dedicated soak |
| DLR.1 | Chinese report + atlas + summaries | IN_PROGRESS | reports/IJH2_00/_02/_11 drafted; final ZH pending E01 numbers |
| PUB.1 | Tracking Issue #14 + Draft PR #15 + pushes | PASS | pushed 1966dd7, 8de4f1c, 079a0d5, 8115d1f, 705a554 + closeout; interim milestone comment on Issue #14 |
| DLR.1 | Chinese final report + executive summary + atlas + figures | PASS | reports/IJH2_360_FINAL_REPORT_ZH.md + OVERNIGHT_EXECUTIVE_SUMMARY_ZH.md + 16 supporting reports + atlas/ij_h2/*.json + 5 figures |
| PUB.1 | Tracking Issue + Draft PR + milestone commits/pushes | PLANNED | no merge, no force-push |
| H2-D01 | Exact slot-level roster enforcement + released-roster consumption | PASS | benchmarks/ij_h2/roster_enforcement.py; run_e01.py consumes released slots only; 8 tests; out-of-scope zh execution reproduced + quarantined (264 ledgered zh rows) — evidence/IJH2/11/{roster_reconciliation,quarantine_manifest}.json |
| H2-D02 | Score-blind public evidence (sentinel-proven) | PASS | solver.transcript_markdown score_blind default; private transcript only in private store; 804/804 historical rollout.md leak measured; 4 tests |
| H2-D03 | Durable cross-process accounting + in-run canary/breaker + raw telemetry | PASS | DispatchJournal (append+fsync, cross-process budget), RunBreaker, run_inproc_canary, RawCallLog, finish_reason+usage; 7 tests; release lineage reconstructed (468/552/636, stale certs 4/12) — evidence/IJH2/11/{physical_request_counts,release_lineage}.json |
| H2-D04 | Improver/Selector trust boundaries | PASS | read-only-at-boundary workspaces, classify_proposal (no_change/proposal/invalid), finish_kind, __ambiguous__ rejection, missing/null/empty, RawCallLog; 9 tests |
| H2-D05 | Reporting reconciliation (versioned correction) | PASS | reports/IJH2_11_EVIDENCE_INTEGRITY_RECONCILIATION.md + evidence/IJH2/11/results_table_v3.md; historical report preserved unchanged |
| H00 | Publication incident scoped | PASS | fa50525ebf structure-only exposure; no credentials in 353-commit scan; BLOCKER-IJH2-1.1-A03 closed-as-scoped |
| GATE | IJH2_11_EXECUTION_INTEGRITY_GO | GRANTED (conditional) | 40 tests pass; new physical scopes require A01 disposition + independently reviewed release (A02) |
| H01 | Evidence Compiler + Patch contract + trusted editor + I0-I4 | PASS | benchmarks/ij_h2/{evidence_compiler,harness_patch,improver_configs}.py; 22 tests; floors preregistered |
| H02 | Score-blind Selector + Harness Compiler | PASS | benchmarks/ij_h2/selector_compiler.py; 11 tests; NO_CHOICE never silently replaced; safety-non-weakening compilation |
| H03 | Role microbenchmark 48+24 + preregistered floors | PASS (software) | benchmarks/ij_h2/role_bench.py; configs/ij_h2/role_admission_floors.json; offline selfcheck 48/48 + 24/24; physical matrix deferred (A02) |
| H04 | E02-R amended registration + fail-closed scaffold | PASS (registration) | configs/ij_h2/e02r_experiment_plan.json; scripts/ij_h2/run_experiment.py refuses v1 rosters; original E02 disposition preserved |
| H05-H07 | E03/E06/E07 registrations | PASS (registration) | configs/ij_h2/e03_e06_e07_plans.json + three status reports; NOT_RUN pending authorization |
| H08 | Factory handoff + final ZH report | PASS | reports/IJH2_11_FACTORY_HANDOFF.md (12-item list) + reports/IJH2_11_FINAL_REPORT_ZH.md (10 questions answered) |
