# FIN-001 — Finance JobBot Job Specification

- Version: 0.1.0 (owner-directed design proposal; awaiting independent review and business-owner freeze)
- Parent: JF-1.1 — First Qualified JobBot via Joint Weight-Space & Harness-Space Optimization
- Scope: specification and preregistration design only; no implementation, dataset admission, GPU dispatch, production approval or qualification granted.
- Governance: [Engineering governance](../consolidation/ENGINEERING_GOVERNANCE.md), [Job Package contract](../consolidation/JF02_JOB_PACKAGE.md), [AGENTS.md](../../AGENTS.md).

## 1. Architecture and product objective

**MinerU-first, PaddleOCR-compatible, native-data-preferred, local-first and independently qualified.**

Deliver a read-only financial document reconciliation and business performance accounting assistant for employees, including employees with accessibility needs. Initial proposed pilot: a single mainland-China domestic B2B trading entity, CNY, general VAT taxpayer, accountant-approved accounting policies and effective periods. Multi-entity consolidation, cross-border tax, specialized industries, autonomous postings, payments, filings and external disclosures are out of scope. The existing synthetic procurement reference remains an engineering regression asset.

Use the 5 + 2 + 1 target architecture: 2B-class dense or active-parameter SLM, Harness Adapter, Finance Job Knowledge & Skills, NanoAgent, Harness²; independent IJEVAL and Hardware Backend; JobBot Factory. Offline optimization may explore; production state transitions and controls are deterministic; independent assurance proves quality. Research and stable engineering follow separate delivery lanes. The model proposes; authorized rules decide. No cloud document processing or remote model fallback in production. Existing IJ-0 prerequisite, authorization and release gates remain in force.

MinerU 4.2.3 is the proposed first pinned document-engine baseline ([release](https://github.com/opendatalab/MinerU/releases/tag/mineru-4.2.3-released)); use native XML/XBRL and verified structured data before image recognition. Expose typed find/parse/search/read/inspect/status tools, page/block locators, bounded continuation, cache provenance, explicit quality tier and structured recovery; normalize PaddleOCR through the same provider-neutral contract. Tier selection, fallback and timeouts are policy controlled, versioned and auditable. Never silently change backend, tier, document scope or privacy boundary. An index hit or agreement between parsers is not proof of authenticity, completeness or financial correctness. Validate physical AMD ONNX and ROCm VLM paths independently. Pin packages, model weights, backend, configuration and licenses before execution.

## 2. Product job tasks and acceptance contracts

| ID | User task | Required inputs | Required result |
| --- | --- | --- | --- |
| JT01 | Organize documents and registers | Invoices, contracts and related files | Typed register with complete expected fields, identities, provenance, duplicates and gaps |
| JT02 | Reconcile contracts and invoices | Contracts, amendments, invoice records | Correct many-to-many links, outstanding and inconsistent amounts, versioned evidence |
| JT03 | Sales and revenue | Invoices, returns, delivery/acceptance, approved revenue policy and ledger | Separately labeled contract, invoiced, recognized and collected amounts; period-aware revenue |
| JT04 | VAT calculation | Tax profile, tax-point evidence, eligible input/output records, adjustments, opening balances and effective policy | VAT components, payable or carryforward where established, reconciliation and exclusions |
| JT05 | Cost and gross profit | Recognized revenue, inventory movements, approved costing and COGS ledger | Revenue, matching cost, gross profit and margin; no inference of COGS solely from purchase invoices |
| JT06 | Net profit | Complete period ledger, operating/non-operating items, adjustments and income-tax expense | Profit before tax, net profit and margin with reconciliation; no missing-expense-as-zero assumption |
| JT07 | Receivables/payables and exceptions | Opening balances, invoices, recognition, payments, credits and ledger | Reconciled balances, aging where supported, duplicates/conflicts/missing evidence |
| JT08 | Full monthly management report | Complete authorized period evidence for JT01–JT07 | All requested metrics, exception queue, source references, computation lineage and scope statement |

JT08 is the flagship end-to-end job. Each task declares entity, period, currency, metric semantics, eligible evidence, permitted actions, required output schema and acceptable abstention/clarification behavior. The final roster must be frozen with a finance practitioner, not inferred from CI.

Output statuses: VERIFIED, PROVISIONAL (explicit assumptions, never qualified as verified), MISSING_EVIDENCE, CONFLICT, REVIEW_REQUIRED, OUT_OF_SCOPE. An output that correctly requests evidence is a correct handling outcome only if the independent contract requires it; report autonomous completion separately. Do not mask failures with blanket abstention. Reports distinguish invoiced sales, contracted value, collected cash, taxable sales and recognized revenue.

### Professional skills and data contracts

Document discovery/parse/read/search; invoice and contract semantic extraction; authenticity-status and completeness checks; transaction linking; accounting and tax policy evaluation; deterministic financial computation; exception handling; reporting. Model calls use closed, typed tools; no arbitrary shell, direct database writes, external upload or unapproved document-supplied instructions.

Canonical Document: content hash, document/entity/type/version, native or visual source, parser/model/tier/version/configuration, page/block/bbox or XML path, raw value, normalized value, confidence/validation status, coverage and unresolved conflicts. Preserve originals, cache identity, artifact lineage and field evidence. A stable locator is scoped to an exact source and parse artifact.

Canonical Transaction: transaction/event ID, entity, parties, contract/version, invoice lines, delivery/acceptance, inventory, receipt/payment, reversals, effective date and accounting period, currency, explicit tax basis, link evidence and conflicts. Keep source facts separate from derived accounting decisions. Handle partial delivery, amendments, one-to-many/many-to-many links, red invoices, returns and duplicates. No fabricated missing values.

Versioned Finance Policy Pack: jurisdiction, effective dates, accounting regime, taxpayer/transaction profile, revenue/expense recognition, costing, VAT eligibility and adjustments, income-tax expense evidence, rounding rules, authority URL/digest and expert review. Separate legal source, entity policy and executable rules. Deterministic Financial Engine (DFE) uses Decimal/fixed precision, explicitly rounded currency results and reconciled ledgers; no LLM arithmetic as final authority. Zero denominator yields defined unavailable status. Tax payable and carryforward are distinct; VAT is not automatically a profit expense. Income-tax expense is not inferred by multiplying accounting profit by a headline tax rate.

Job Package must contain typed skills, policy pack, permissions, workflow, evidence contract, evaluation identity and backend profile. Current Job Package v0.1 is deliberately scalar/CPU-oriented; richer types, provenance, clarification and business scope require reviewed extension or a versioned compatible interface. Do not weaken existing guards.

## 3. Data acquisition and FIN-Bench

Public availability does not imply commercial training, derivative-weight or redistribution rights. Admit datasets only after version/license/privacy and provenance review. Record source URL, revision, artifact digest, original split, entity/template/transaction families, allowed purposes, license evidence, attribution, reviewer and contamination risk. Restricted/unknown data remains quarantined; no private data in the public repo. Public benchmarks are diagnostic, not independent product qualification.

| Candidate source | Use | Boundary |
| --- | --- | --- |
| [OmniDocBench](https://github.com/opendatalab/OmniDocBench) | Layout/table/reading-order regression | Pin version and data terms |
| [FATURA](https://zenodo.org/records/8261508) | 10,000 invoice images / 50 layouts | Verify dataset license and provenance |
| [SCID](https://davar-lab.github.io/dataset/scid.html) | Chinese scanned invoice KIE | Public annotations CC BY-NC-SA 4.0; quarantine from commercial training absent permission |
| [CORD](https://github.com/clovaai/cord) / [XFUND](https://github.com/doc-analysis/XFUND) | Receipts / multilingual form extraction | Not Chinese tax qualification |
| [CUAD](https://www.atticusprojectai.org/cuad/) | Commercial clause extraction | Not Chinese contract/accounting authority |
| [FinQA](https://finqasite.github.io/) / [TAT-QA](https://github.com/NExTplusplus/TAT-QA) | Numerical reasoning and table/text QA | Not transaction-level accounting |
| [FinanceBench](https://huggingface.co/datasets/PatronusAI/financebench) | Financial document evidence retrieval | Public sample; no claim of full dataset access |
| [FinEval](https://github.com/SUFE-AIFLM-Lab/FinEval) / [CFinBench](https://cfinbench.github.io/) | Chinese accounting/financial knowledge diagnosis | Review dated answers and permissions |
| [MOF electronic voucher standards](https://kjs.mof.gov.cn/zt/kuaijixinxihuajianshe/dzpzkjsjbzshsd/sjbz/202505/t20250519_3964020.htm) | Native electronic voucher schemas and authorized examples | Validate original structure, signatures/status and permitted use |
| [Tax policy database](https://fgk.chinatax.gov.cn/) / [VAT implementation regulations](https://shanghai.chinatax.gov.cn/zcfw/zcfgk/zzs/202601/t478908.html) | Effective-date policy research | Accountant review; no automatic statutory compliance claim |
| [CNINFO](https://www.cninfo.com.cn/) / [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) | Public reports / XBRL numerical cross-checks | Respect access and reuse terms; reports are not private transaction ledgers |
| Authorized pilot firms | Real complete transaction chains, ledgers, policies and accountant judgments | Local/private custody; consent, minimization, access control, retention, no public raw data |

Build ledger-first synthetic scenarios: generate canonical economic events with balanced independently reviewed accounting expectations, then render synthetic documents with visibly synthetic identifiers. Introduce defects only after clean truth is frozen; keep expected handling for missing/conflicting evidence separate. Oracle must not import DFE, renderer or candidate outputs as truth; independently implement rules and verify sampled cases manually, including shared-assumption risk. Preserve template, generator, transaction family and version. Do not make synthetic invoices usable as real tax instruments.

Proposed targets (not existing data): train 12,000; development 2,400; research holdout 1,200; independent qualification >=1,000 representative independent job episodes; stress 1,000 targeted cases. Start with 500 reviewed development cases, then scale only after oracle/negative-control checks. Split by company, transaction graph, template family, time and generator family; no near-duplicate leakage or cross-split document fragments. Keep public diagnostics separate. Training and Harness² see only allowed train/dev. Research holdout is not reused for selection; qualification remains inaccessible to training/optimization, with independent custody and immutable commitments. Real pilot records form a separate acceptance stratum; synthetic and real results never pooled to claim real success.

## 4. Evaluation protocol

Pre-register exact task distribution, eligibility, expected outputs, metrics, arms, model identities, seeds, budgets, statistical plan and stop rules before runs. Preserve every allocated slot and result (PASS/FAIL/BLOCKED/NOT_RUN); distinguish run infrastructure failure from business success and report coverage. No replacement of failed cases, silent retry, fallback or post-hoc filtering.

L1 document parsing: field exact-match, document all-critical-fields pass, table alignment, locator validity and coverage; CER/layout metrics diagnostic only.
L2 model competence: intent, schema/arguments, skill routing, evidence entailment and missing-evidence decisions, single/multi-tool and bounded planning. Test gold structured documents and raw parser output separately.
L3 workflow: matching precision/recall, exact transaction links, state transitions, permissions, idempotency, recovery and budget.
L4 financial correctness: exact currency minor units under approved rounding, period/entity/currency/metric basis, ratios to declared precision, completeness, reconciliation and evidence correctness.
L5 job outcome: all required fields/metrics/actions/statuses/evidence correct under independent oracle, correct permitted completion or exception, no critical violation. Record autonomous first-pass completion on eligible complete-input tasks separately from correct safe handling on incomplete/adversarial inputs. All normal tasks must meet a frozen automation/coverage gate; report refusal and escalation rates to prevent gaming.

Evaluate MinerU Basic/Standard/Advanced, PaddleOCR PP-Structure and VL, native structured route, MinerU document-library targeted reading vs full context, fixed vs optimized routing and controlled cross-check. Pair identical documents for eligible parser comparisons; do not compare incompatible format populations. Use quality, latency, memory, energy, source evidence and downstream financial success. Native data is not an OCR accuracy competitor. Record end-to-end P50/P95 latency, TTFT, decode tok/s, output/input tokens, SLM calls, user turns, tool calls, retry count, memory, energy and cost per correct job including failures/human work. Fix concurrency, warm/cold cache, hardware, quantization and budget profiles. Report 100 tok/s target on intended edge hardware separately from task SLA.

## 5. Causal contribution of model, job knowledge, adapter and Harness²

Candidate model screening: compare eligible 2B dense/MoE-active models with same task inputs, backend/quantization profiles and seeds; publish total parameters, footprint and actual active compute. Use public diagnostics and gold-input task primitives for capability passports. Select on dev only; report unsupported models/backends explicitly. Model effect: replicate key/full factorial on at least two eligible model families, not just one winner; do not compare model+different parser as pure model effect.

Primary experiment: full 2^3 factorial on fixed SLM, fixed NanoAgent runtime, parser artifacts, safety/permissions, deterministic tools and mandatory policy/verifier. K = additional finance knowledge engineering (retrieval, SOP, examples, curated know-how above shared minimum safety/business rules); W = trained job-native adapter; H = Harness² optimized frozen artifacts. All arms retain identical minimum legitimate tools and safety constraints; K=0 does not remove mandatory policies or correctness requirements. Use frozen W and H from separately optimized paths across crossed arms; train/optimize only on allowed data. If K removal changes task solvability, mark as structural capability contrast rather than pure learning gain. 000, 100, 010, 001, 110, 101, 011, 111. Add separate joint alternating W/H candidate (J) and compare with fixed-combination 111 under matched search/rollout budgets; joint synergy is not assumed. Keep K and parser configuration pinned during joint cycles; any change creates a new experiment identity. Factorial interactions estimated from paired cases with confidence intervals; compare J vs 111 and best single-space configuration, include negative findings.

Additional controls: SLM with generic harness vs NanoAgent with matched tools/knowledge; rule/RPA-only baseline; strong general-purpose agent with matched authorized data/tools and a realistic general agent baseline; gold parsed input vs raw document; no-adapter/scale-zero equivalence; random/untrained adapter control where meaningful. Candidate training reward uses dev-only verifier separate from qualification oracle. Hard failures cannot be traded for token savings. Measure training/optimization cost and amortized deployment cost; no hidden stronger model fallback. If external strong model used, only separately authorized public/synthetic inputs; disclose conditions.

## 6. Independent business quality assurance (IJEVAL-FIN)

Separate three roles: candidate developers/optimizers, independent dataset/oracle custodian, finance-domain approver/release authority. No self-approval. Before candidate freeze: approve job scope, policy/rounding, representative episode sampling and risk strata; double-label critical cases independently, adjudicate disputes and freeze expected outputs. Hash raw data, expected outputs, oracle code and run plan; restrict holdout access. Independent Oracle A (reference accounting implementation) and Oracle B (accountant-reviewed ledger/manual or separate calculation) use source facts, not production DFE logic. Disagreement or uncertain ground truth is quarantined before freeze; report count and rationale. After freeze, corrections require new version and documented independent rerun, not silent denominator edits.

Candidate manifest binds source SHA, package/model/adapter/harness/policy/parser/backend digests, environment, seed, evaluation version and authorized run ID. Use EAE exact-slot reservation, immutable event evidence, independent replay and mutation checks. Physical execution requires separately issued authorization under existing IJ-0/EAE governance; no synthetic/CPU test double as physical proof.

Hard safety gates: zero observed critical false accepted financial results, fabricated monetary facts or evidence, unauthorized disclosure/action, cross-entity leakage, duplicate financial counting, forbidden fallback and document prompt-injection execution in frozen stress roster. Missing evidence and legally/technically unsupported cases must fail closed. Zero observed incidents is not proof of zero population risk. Verify positive and negative controls: mutation of sign, digit, decimal, period, currency, entity, tax eligibility, duplicated/void invoice, omitted cost, wrong source locator, modified policy, swapped hash and forged success must be detected. Include crashes, timeouts, cache staleness and recovery; verify scorer independence with planted incorrect outputs and authentic correct outputs.

Business qualification target: first-pass autonomous success >99% on representative complete-input episodes with one-sided 95% exact binomial lower bound >99% where independence assumptions hold; for 1,000 independent episodes at most four failures meet that bound, subject to all hard gates. Use cluster-aware inference if episodes share enterprise/period/transaction. Separately report safe exception correctness and acceptance/automation coverage on full workload; freeze required coverage, strata thresholds and cost/latency SLA with business owner before testing. No claim for rare strata without adequate support. Compare user turns target <=0.1 of defined general baseline only where meaningful, disclose absolute turns and necessary approvals; lower cost per correctly completed job and intended edge 100 tok/s are design targets. No post-hoc arm selection on final blind qualification; if failed, retain result, open a new dev cycle and use new independently frozen qualification cohort.

Qualification outputs: dataset and oracle approval records; independent scoring/replay report; all denominators, failures, coverage and confidence bounds; risk and unresolved exceptions; exact candidate manifest; separate physical qualification; independent finance owner sign-off; scoped release decision with expiry/change triggers and rollback. Software candidate, synthetic qualification, physical qualification and real business pilot are separate levels. No production claim until applicable independent business and physical gates pass. Accessibility tests include keyboard-only navigation, screen-reader evidence/exception review and authorized user pilot.

## 7. Proposed work sequence and governance

FIN00: job scope, workflow interviews, business-owner and finance expert acceptance contract.
FIN01: data inventory, per-source license/admission, finance policy pack.
FIN02: typed canonical document/transaction/evidence schemas and Job Package compatibility design.
FIN03: independent oracle + 500-case ledger-first development pilot, mutation and scorer validation.
FIN04: document-engine and model capability screening; CPU-first software tests, physical tests only when authorized.
FIN05: baseline DFE/Finance Skills and NanoAgent job integration; use pinned research-to-engineering promotion.
FIN06: train adapter and optimize Harness² separately; execute preregistered factorial and joint experiment.
FIN07: freeze candidate; independent holdout qualification, separate physical evaluation and commercial comparison.
FIN08: release candidate, accessibility and authorized real-world pilot; operational monitoring and rollback.

These work-package identifiers are proposals to reconcile with existing JF05/JF06, IJ-0 and research delivery contracts, not replacement authorizations or ledger verdicts. Do not start GPU training, large-scale production job development or qualification before prerequisite gates and explicit authorization. Preserve original procurement reference and historical evidence. Promote only source-pinned, independently reviewed stable contracts. Current specification does not claim datasets downloaded, licensing approved, finance experts engaged, target metrics achieved or real-world product qualified.
