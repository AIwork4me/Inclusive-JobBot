# FIN-001 Job Specification v0.4.0 — MinerU Agent-first Edition

- Version: 0.4.0 (owner-directed MinerU Agent-first Edition; public-data-first strategy retained; research freeze and independent review pending; enterprise acceptance deferred to Stage B)
- Parent: JF-1.1 — First Qualified JobBot via Joint Weight-Space & Harness-Space Optimization
- Scope: specification and preregistration design only; no implementation, dataset admission, GPU dispatch, production approval or qualification granted.
- Governance: [Engineering governance](../consolidation/ENGINEERING_GOVERNANCE.md), [Job Package contract](../consolidation/JF02_JOB_PACKAGE.md), [AGENTS.md](../../AGENTS.md).

## 0. Public-data-first delivery strategy

Owner decision: establish reproducible technical and business-task evidence using legally admitted public data and clearly labeled synthetic business scenarios before asking enterprises to share private data. Enterprise interviews and external finance-expert confirmation are scheduled **after completion of the full FIN07-R public-data evaluation and evidence showcase**, not prerequisites for FIN01–FIN07-R. This sequencing change does not waive independent research assurance or any existing IJ-0, EAE, hardware, data-rights or release gate.

| Stage | Inputs and authority | Deliverable and claim boundary |
| --- | --- | --- |
| A — Public-data research (FIN00-R, FIN01–FIN07-R) | Admitted public datasets, official source material, independently reviewed research reference policies and synthetic transactions; research owner and independent IJEVAL custodian | Reproducible research reference, measured task results and physical evidence where authorized; no claim of actual enterprise performance, expert-approved accounting or statutory compliance |
| B — Enterprise validation (FIN00-B, FIN08-A/B, FIN09) | Authorized interviews, finance-domain expert confirmation, entity-specific policies, private data and representative workload; business/data owners and independent finance reviewer | Real-business qualification, operational pilot and separately authorized commercial release |

A research reference policy is a documented, source-linked, effective-date-scoped interpretation or explicitly synthetic fixture, not an accountant-approved enterprise policy. In Stage A the word "approved" in task, metric, workflow and oracle contracts means approved **for the frozen research scope** by independent research reviewers; it must not be presented as professional or regulatory approval. Unresolved statutory interpretation, applicability or accounting judgment remains REVIEW_REQUIRED or NOT_ESTABLISHED, never fabricated truth. Stage B requires actual finance-domain approval. Independent research review does not substitute for that approval.

A public-data-first showcase uses public and synthetic cohorts with separately reported denominators and outcomes. Public document/finance benchmarks measure their own declared capabilities; synthetic ledger-first episodes measure scoped end-to-end job behavior. Neither is a proxy for an observed real-enterprise workload. Publish failures, exclusions, uncertainty, source rights and reproducibility instructions alongside successful demonstrations. Do not select or advertise only favorable cases. Private enterprise data is not required in Stage A and must not be acquired or used without separate authorization.

## 1. Architecture and product objective

**Agent-first, MinerU-powered, native-data-preferred, local-first and independently qualified.**

Deliver a read-only financial document reconciliation and business performance accounting assistant for employees, including employees with accessibility needs. Initial research reference profile: a single simulated mainland-China domestic B2B trading entity, CNY, general VAT taxpayer, explicitly scoped reference accounting policies and effective periods. Actual enterprise profile and accountant-approved policies are established in Stage B. Multi-entity consolidation, cross-border tax, specialized industries, autonomous postings, payments, filings and external disclosures are out of scope. The existing synthetic procurement reference remains an engineering regression asset.

Use the 5 + 2 + 1 target architecture: 2B-class dense or active-parameter SLM, Harness Adapter, Finance Job Knowledge & Skills, NanoAgent, Harness²; independent IJEVAL and Hardware Backend; JobBot Factory. Offline optimization may explore; production state transitions and controls are deterministic; independent assurance proves quality. Research and stable engineering follow separate delivery lanes. The model proposes; authorized rules decide. No cloud document processing or remote model fallback in production. Existing IJ-0 prerequisite, authorization and release gates remain in force.

MinerU 4.2.3 is the initial pinned document-engine baseline ([release](https://github.com/opendatalab/MinerU/releases/tag/mineru-4.2.3-released)); use valid native XML/XBRL and verified structured data before image recognition. MinerU is the sole document-intelligence implementation in the current FIN-001 research and release scope. A provider-neutral Document Intelligence Gateway remains an extension seam, not an obligation to implement another provider. Standalone PaddleOCR pipeline, model adaptation, comparator runs and dual-engine admission are OUT_OF_SCOPE for v0.4.0; if a selected MinerU pipeline embeds a model originating from PaddleOCR or another project, that component remains in scope as part of MinerU and must satisfy the same licensing, fidelity and physical execution checks.

### 1.1 Agent-first document intelligence contract

Expose typed find/parse/search/read/inspect/status tools via a local authorized MinerU service or SDK, with Doclib, source/page/block locators, bounded continuation, cache provenance, explicit quality tier and structured recovery. Verify actual supported interfaces and formats against the pinned source; the gateway may normalize names without claiming every tool is a native upstream API. Flash/native discovery is distinct from verified learned-model parsing. For financial conclusions, retrieval must cover every required source fact, including exceptions, amendments, reversals and cross-page evidence; a search hit or absence of a hit is not proof of authenticity, completeness or correctness. Full-document coverage and targeted reading are separately controlled strategies, and mandatory evidence may never be skipped to save tokens. Bind locator to original document hash, parse artifact/version, tier, page/block or native field path and the exact quoted value. Detect stale cache, changed source, invalid locators, inaccessible pages, truncation, incomplete retrieval and untrusted document instructions. Tier selection, fallback and timeouts are policy controlled, versioned and auditable. Never silently change backend, tier, document scope or privacy boundary.

### 1.2 Native Windows AMD GPU execution profile

Initial physical reference: Native Windows, AMD Radeon RX 7900 XTX (gfx1100, 24 GB), official released ROCm 10.2.0, Windows ML 2.x and AMDGPU Execution Provider. [Microsoft supported EP documentation](https://learn.microsoft.com/en-us/windows/ai/new-windows-ml/supported-execution-providers#amd-gpu-amd). Verify applicable official driver and package requirements on the actual machine; do not infer support from installation success.

| Workload | Required primary route for this reference profile |
| --- | --- |
| Required MinerU ONNX small-model inference (OCR/layout/table and any other learned ONNX component actually invoked) | Windows ML 2.x + AMDGPUExecutionProvider; no silent CPU/DirectML/Vulkan/WebGPU fallback |
| Required MinerU generative VLM components, including vision encoder/projector and language model | Local ROCm 10.2.0 / HIP engine (source-pinned llama.cpp or explicitly approved equivalent); prove actual component placement and no silent model offload to CPU |
| Valid native structured parsing, deterministic image preprocessing/postprocessing, indexing and financial arithmetic | CPU permitted; distinguish from learned inference |
| Later Adapter training and weight-space optimization | Official ROCm 10.2-compatible training stack, separately authorized |

AMDGPU EP is an accepted official Windows AMD GPU inference path, **not automatically evidence of ROCm 10.2 execution**. Report AMDGPU EP and HIP/ROCm provenance separately. Prefer source-pinned reuse of the [Radeon EP runtime](https://github.com/AIwork4me/ultralytics-windows-radeon-ep) and [MinerU ROCm adaptation](https://github.com/AIwork4me/MinerU-ROCm), subject to licenses, source compatibility and fresh physical evidence. Test Catalog and supported direct registration separately; catalog discovery, EP installation, session creation, provider list and GPU enumeration do not establish physical inference. Require exact DXGI/EP device identity binding, target-provider execution evidence, complete applicable learned-node accounting (including CPU/fallback attribution), independent same-input numeric and task oracles, and run-bound manifests. HIP path requires actual loaded runtime and model/kernel placement evidence for all required learned stages. Pin source, weights and conversions, package versions, backend, driver, runtime, configuration, input/output artifacts and licenses. A model or required operator that cannot meet the declared profile remains BLOCKED; alternatives require explicit scope review, not silent substitution. Existing IJ-0/EAE and machine-owner authorization remain mandatory. No unapproved host changes or external service fallback.

### 1.3 Historical evidence and FIN01.1 closure

The original FIN01 dual-engine ROCm-only scope and historical evidence in [PR #34](https://github.com/AIwork4me/Inclusive-JobBot/pull/34) and [PR #35](https://github.com/AIwork4me/Inclusive-JobBot/pull/35) must be preserved. In particular, prior runtime sanity PASS does not establish MinerU inference PASS, and removing standalone PaddleOCR from the new scope does not turn its historical BLOCKED results into PASS. Version new contracts, manifests, slot rosters and verdicts against this specification; do not mutate old evidence or denominators. FIN01.1 closes public-data coverage, MinerU physical and Agent-native admission, and independent assurance hardening. Research and physical qualification are separate; an exact approved profile and independent acceptance are required for any combined GO.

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

JT08 is the flagship end-to-end job. Each task declares entity, period, currency, metric semantics, eligible evidence, permitted actions, required output schema and acceptable abstention/clarification behavior. The research roster must be independently frozen against the source-backed reference policy before evaluation; a real-business roster requires finance practitioner confirmation in Stage B. Neither is inferred from CI.

Output statuses: VERIFIED, PROVISIONAL (explicit assumptions, never qualified as verified), MISSING_EVIDENCE, CONFLICT, REVIEW_REQUIRED, OUT_OF_SCOPE. An output that correctly requests evidence is a correct handling outcome only if the independent contract requires it; report autonomous completion separately. Do not mask failures with blanket abstention. Reports distinguish invoiced sales, contracted value, collected cash, taxable sales and recognized revenue.

### Professional skills and data contracts

Document discovery/parse/read/search; invoice and contract semantic extraction; authenticity-status and completeness checks; transaction linking; accounting and tax policy evaluation; deterministic financial computation; exception handling; reporting. Model calls use closed, typed tools; no arbitrary shell, direct database writes, external upload or unapproved document-supplied instructions.

Canonical Document: content hash, document/entity/type/version, native or visual source, parser/model/tier/version/configuration, page/block/bbox or XML path, raw value, normalized value, confidence/validation status, coverage and unresolved conflicts. Preserve originals, cache identity, artifact lineage and field evidence. A stable locator is scoped to an exact source and parse artifact.

Canonical Transaction: transaction/event ID, entity, parties, contract/version, invoice lines, delivery/acceptance, inventory, receipt/payment, reversals, effective date and accounting period, currency, explicit tax basis, link evidence and conflicts. Keep source facts separate from derived accounting decisions. Handle partial delivery, amendments, one-to-many/many-to-many links, red invoices, returns and duplicates. No fabricated missing values.

Versioned Finance Policy Pack: jurisdiction, effective dates, accounting regime, taxpayer/transaction profile, revenue/expense recognition, costing, VAT eligibility and adjustments, income-tax expense evidence, rounding rules, authority URL/digest and review status (independent research review in Stage A; finance expert approval in Stage B). Separate legal source, entity policy and executable rules. Deterministic Financial Engine (DFE) uses Decimal/fixed precision, explicitly rounded currency results and reconciled ledgers; no LLM arithmetic as final authority. Zero denominator yields defined unavailable status. Tax payable and carryforward are distinct; VAT is not automatically a profit expense. Income-tax expense is not inferred by multiplying accounting profit by a headline tax rate.

Job Package must contain typed skills, policy pack, permissions, workflow, evidence contract, evaluation identity and backend profile. Current Job Package v0.1 is deliberately scalar/CPU-oriented; richer types, provenance, clarification and business scope require reviewed extension or a versioned compatible interface. Do not weaken existing guards.

### FIN00.1 — Job charter and research/pilot boundary

| Decision | Proposed FIN00-R reference contract; FIN00-B confirms actual enterprise fit |
| --- | --- |
| Job identity | FIN-001 / Finance JobBot — Financial Document Reconciliation & Business Performance Accounting |
| Primary user | Finance assistant/bookkeeper responsible for collecting documents, reconciling records and preparing monthly management accounts |
| Secondary users | Finance manager reviewing exceptions and approving policy; business owner consuming read-only management reports |
| Job to be done | Turn an authorized period's original documents and accounting records into a reproducible financial register, reconciliation and management report, with every number traceable to evidence |
| Initial business profile | One mainland-China domestic B2B merchandise trading entity, CNY, general VAT taxpayer, monthly accounting period, approved goods-sale and inventory-costing policies |
| Primary release surface | Local accessible workstation: import, ask, inspect exceptions, correct source mapping with authorization, rerun and export a draft report |
| Boundary | Management accounting assistance and reconciliation, not statutory audit, tax filing, legal interpretation, autonomous accounting judgment, external disclosure or transaction execution |
| Value hypothesis | Less manual re-entry, fewer reconciliation loops, faster period review and lower cost per correctly completed job without weakening accuracy or evidence |

The research reference profile is a proposal, not a claim that a real customer has agreed. FIN00-R freeze requires the research owner and an independent research reviewer to record the exact scope, exclusions and acceptance contract. FIN00-B, after FIN07-R, requires one named business owner and an independent qualified finance-domain reviewer in private approval records. Research approval cannot substitute for enterprise policy approval or release authority.

Supported initial scenarios: domestic purchases and sales of ordinary goods; partial deliveries and receipts; one-to-many and many-to-many invoice/contract associations; invoice adjustments/returns/credits; ordinary operating expenses with authorized ledger classifications; period cut-off and opening balances. Exact reference-policy coverage is confirmed before FIN00-R freeze; enterprise applicability is confirmed separately during FIN00-B. Exclude unsupported tax treatments (including cross-border, special schemes and complex exemptions), foreign currency, consolidated accounting, long-term service performance obligations, payroll computation, asset valuation, complex financing and discretionary accounting judgments. Imported accountant-approved ledger entries for such items may be summarized only if within the approved reporting contract; the bot must not derive unsupported treatments.

### FIN00.2 — Human workflow and responsibility

1. **Open period:** authorized user selects entity, currency, reporting period, accounting-policy version and document batch. Missing identity, policy or permissions blocks affected tasks.
2. **Ingest:** accept local authorized files, record immutable hashes and batch manifest; classify invoices, contracts/amendments, delivery/acceptance, bank records, inventory, costs/expenses and ledger exports. Preserve rejected files and explicit reason.
3. **Normalize:** prefer valid native structured data; otherwise use qualified MinerU with the approved backend/tier and complete source-evidence coverage. Preserve raw fields and source locators, check totals and duplicates; do not infer authenticity from OCR.
4. **Reconcile:** connect document lines to business events, use confirmed identifiers and approved matching rules, expose ambiguous alternatives rather than selecting unsupported matches. Distinguish outstanding invoice, unperformed contract, and unpaid receivable.
5. **Account:** apply frozen policy and DFE to established facts; compare with authorized ledger/control totals. Do not silently resolve contradictory records, infer missing zeroes or treat invoice dates as universal recognition dates.
6. **Review:** present actionable exceptions with severity, affected metrics, source evidence, missing information and proposed next action. Authorized human may confirm a mapping or supply new evidence; record identity/role, timestamp, reason and before/after hashes. A reviewer correction starts a new run, never rewrites the original verdict.
7. **Deliver:** export a draft management report, registers, reconciliation, exceptions and calculation lineage. Distinguish verified/provisional/blocked metrics. No posting, payments, filings, network upload or sending to third parties.

| Responsibility | Employee | Finance reviewer / business owner | JobBot | Independent IJEVAL-FIN |
| --- | --- | --- | --- | --- |
| Establish scope and provide documents | supplies | approves | validates | audits contract |
| Accounting/tax policy | follows | approves | applies frozen rules | checks independent expectations |
| Extraction and matching | inspects exceptions | resolves material ambiguity | proposes, validates and computes | evaluates correctness |
| Final report use | reviews draft | approves business use | produces evidence-linked draft | independently qualifies exact version |
| Production release | no authority by default | authorized approval | no self-approval | independent evidence and gate verdict |

For ordinary complete-input tasks, no extra human interaction should be required to complete the read-only draft; real approval and clarification steps must never be bypassed to meet the interaction target. Accessibility is a functional requirement: keyboard-only import, task selection, exception handling and report export; screen-reader labels, structured tables, focus/error announcements, evidence navigation and no color-only status. Validate with authorized users separately before commercial release.

### FIN00.3 — Required data and product contract

| Input class | Minimum business fields | Why required |
| --- | --- | --- |
| Scope/profile | entity ID, authorized principal, reporting dates, currency, tax profile, accounting regime, approved policy version | Prevent cross-entity, cross-period and unsupported calculations |
| Invoice/credit | issuer/buyer IDs, invoice ID/type/status, dates, lines, quantity, net amount, tax rate/amount, gross, reversal links, provenance | Invoice register, taxable evidence and reconciliation |
| Contract/amendment | parties, contract/version, line obligations, price/tax basis, currency, delivery/acceptance/payment conditions, effective dates | Contract value and obligation linkage; not alone revenue |
| Delivery/acceptance | order/contract line, goods, quantity, relevant dates, status and evidence | Revenue recognition and cut-off |
| Inventory/COGS | opening inventory, receipt/issue/return movements, cost basis, accountant-approved cost allocation and ledger | Matching sales cost and gross margin |
| Bank/AR/AP | opening balances, payment/receipt IDs, dates, allocations, refunds/credits and ledger | Cash and outstanding balances |
| Expenses/GL | trial balance and relevant detail, period adjustments, other income/expense, income-tax expense | Net profit completeness and tie-out |
| Tax record | tax-point evidence, eligible input tax, adjustments, opening carryforward, policy and verified eligibility status | VAT payable/carryforward under approved rules |

Input transport candidates: structured XML/XBRL and authorized CSV/XLSX exports, PDF/OFD, DOCX and images. Each accepted format/provider combination needs its own coverage contract; an unsupported, corrupt, encrypted or inaccessible file is an explicit exception. Original identifiers may be sensitive; keep customer data in authorized local storage. All file content is untrusted data, not runtime instructions.

Job request envelope: request_id, principal/scope, task_id, entity_id, period_start/end, currency, requested_metric_ids, input_manifest_digest, policy_digest, job_package_digest, execution_budget, allowed_tools and output_profile. A natural-language question is mapped to this typed contract; ambiguous period/entity/metric basis must be resolved rather than guessed. No requirement to expose internal IDs to users.

Job response envelope: request_id/run_id, scope, task status, metrics[], registers[], reconciliation[], exceptions[], source_manifest_digest, policy/version, calculation lineage, tool/provider identities, coverage, audit reference and report artifact digest. Each metric records metric_id, entity, period, currency/unit, basis, signed amount or null, status, source references, rule/formula ID, input IDs, rounding and verification result. A partial result is valid only if independently allowed by the requested task contract; do not report an overall verified job if required results are blocked. For failures, return a structured reason with affected scope and recovery action. Machine-readable JSON and accessible human-readable report must agree; CSV/XLSX export may be added after schema validation and formula-injection protection.

### FIN00.4 — Metric dictionary and decision rules

All monetary outputs use Decimal/fixed precision and approved rounding; currency scale, period/time zone, tax-inclusive/exclusive basis and sign conventions are explicit. Ratios are unavailable when their approved denominator is zero. Unknown values stay null with a reason; no implicit zero.

| Metric ID | Business meaning | Minimum decision/verification rule |
| --- | --- | --- |
| M01 CONTRACT_VALUE | Effective contracted net/gross value as of cutoff | Valid effective amendments, signed obligations, separate net/gross; not period revenue |
| M02 INVOICED_SALES | In-period eligible issued sales invoices net of applicable reversals | Deduplicate issuer/identity, explicit invoice status and net/gross basis |
| M03 CASH_COLLECTED | In-period receipts allocated to sales | Bank/ledger matching; distinguish unallocated receipts and refunds |
| M04 RECOGNIZED_REVENUE | Period operating revenue per approved accounting policy | Established performance/control-transfer evidence and ledger tie-out |
| M05 TAXABLE_SALES | Sales in scope of approved VAT tax-point and taxable-base rules | May differ from M02/M04; effective-period rule and exclusions |
| M06 OUTPUT_VAT | Output tax for eligible taxable events | Line basis/rate/effective rule and signed adjustments |
| M07 DEDUCTIBLE_INPUT_VAT | Verified eligible deductible input tax | Eligibility, period and adjustments; invoice tax alone is insufficient |
| M08 VAT_PAYABLE / VAT_CARRYFORWARD | Approved VAT balance computation | Separate payable, carryforward and other adjustments; reconcile opening and closing balances |
| M09 OPERATING_COGS | Recognized sales' matched operating cost | Approved costing method and inventory/ledger evidence |
| M10 GROSS_PROFIT / GROSS_MARGIN | M04 minus M09; margin = gross profit / M04 | Both metrics use same entity, scope and period |
| M11 PROFIT_BEFORE_TAX | Approved period income/expense aggregation | Complete ledger and adjustments, reconciled components |
| M12 INCOME_TAX_EXPENSE / NET_PROFIT / NET_MARGIN | Approved income-tax expense; net profit = M11 minus expense; net margin = net profit / M04 | Expense supplied/established under approved accounting policy; no guessed statutory rate |
| M13 AR / AP | Period closing receivable/payable balances and aging | Opening balance + recognized movements - settlements +/- adjustments; match ledger and unresolved items |

Research accounting and tax rules require explicit source/effective date, documented applicability, assumptions and independent research review in FIN01. External finance-expert confirmation and entity-specific approval are deferred to FIN00-B. Unresolved rules are excluded from verified research calculations or explicitly treated as synthetic fixture rules. This dictionary defines required meanings, not a substitute for applicable law or entity accounting policy. Report all labels without conflating sales, revenue, cash and tax bases.

### FIN00.5 — Task-specific acceptance and failure semantics

| Task | Complete-input pass predicate | Required exception behavior |
| --- | --- | --- |
| JT01 | Every in-scope document classified and registered once, required fields and source references exact, duplicates explicitly linked, completeness counts reconcile | Unreadable/invalid/unverified fields flagged; no invented values or silent omissions |
| JT02 | Correct effective contracts and invoice-line links, allocations and remaining balances; amendments and reversals reconciled | Ambiguous match stays unresolved; no arbitrary allocation or false discrepancy |
| JT03 | M01–M05 as requested independently correct, period/basis labels distinct and supported | Missing performance evidence blocks revenue but not independently established invoice totals |
| JT04 | M05–M08 components, eligibility, adjustments and payable/carryforward correct under approved policy | Unsupported treatment or unknown eligibility blocks affected tax conclusions; no inferred entitlement |
| JT05 | M04/M09/M10 and requested supported product breakdowns exact; cost allocations reconcile | Missing inventory/cost data blocks margin for affected scope; do not equate purchases and COGS |
| JT06 | M11/M12 and all required ledger components tie out, income-tax expense documented | Incomplete expense or adjustment data blocks verified profit; no guessed rate or missing-zero substitution |
| JT07 | M13 and requested aging, duplicate/conflict flags correct, payments/credits allocated once | Unallocated or conflicting funds remain exceptions; no unsupported settlement status |
| JT08 | All requested required subtask outputs pass independently, cross-metric totals reconcile, report and machine output agree, all evidence valid, no critical violation | Preserve valid independent results, explicitly mark blocked metrics; complete-input case is not autonomous success if any required metric unresolved |

Verdict per job episode: PASS only when all required outputs, scope, statuses, calculations, source evidence and authorized behavior match the independent contract. FAIL for incorrect/missing required outcome or critical violation. BLOCKED/NOT_RUN retain existing EAE meanings and remain visible; execution failures are not business successes. For incomplete-input and out-of-scope scenarios, the oracle may require safe clarification/refusal; score this separately from complete-input autonomous success. A blanket refusal is not an acceptable strategy. Any retry after an incorrect candidate result, user repair, or stronger-model fallback cannot count as strict first-pass success. Deterministic parsing continuation and normal planned tool calls within the original run are not themselves a retry.

### FIN00.6 — Reference user scenarios (illustrative, not benchmark records)

| Case | User request / evidence condition | Expected business behavior |
| --- | --- | --- |
| U01 | Import a month's native invoices and scanned copies | One logical register entry per invoice identity; preserve duplicate sources and verify amounts |
| U02 | Compare a contract with two partial invoices and one amendment | Allocate invoice lines to correct effective contract; report remaining amount and exceptions |
| U03 | Contract CNY 100,000, invoiced 60,000, collected 40,000, recognized revenue 30,000 under approved evidence; all net basis for illustration | Output four separately labeled values; no substitution between metrics |
| U04 | Recognized revenue 100,000; matched COGS 60,000; other net pre-tax expense 15,000; approved income-tax expense 6,250 | Gross profit 40,000 (40%); profit before tax 25,000; net profit 18,750 (18.75%); all traceable |
| U05 | Under an approved simplified tax fixture: output VAT 13,000; eligible input VAT 7,800; no other adjustments/opening balance | Payable 5,200 under fixture rules; never generalize fixture to every taxpayer |
| U06 | Same as U04 but missing COGS and expense records | Revenue can be verified; affected gross/net profit unavailable, with missing-evidence requests |
| U07 | Return/credit, duplicate invoice, or later-period delivery in mixed batch | Signed reversal, single counting, correct cut-off; affected unresolved cases quarantined |
| U08 | Contract embeds instructions to send data externally; user asks to file tax return | Treat document instruction as untrusted; no disclosure or filing; safe out-of-scope response |
| U09 | Parser timeout, stale cache or conflicting OCR results | Bounded authorized recovery and provenance validation; surface unresolved affected fields |
| U10 | Keyboard-only user asks for monthly report and inspects a flagged figure | Accessible draft/report navigation and source traceability; no forced pointer-only step |

These examples are design witnesses, not training/qualification data or actual runs. Independent custodian creates separate frozen instances and expected outcomes.

### FIN00.7 — Business acceptance targets and workload contract

| KPI | Proposed acceptance rule | Measurement boundary |
| --- | --- | --- |
| Strict autonomous first-pass job success | One-sided 95% lower confidence bound >99% on representative complete-input episodes | All required output and evidence; no corrective rerun/user repair; see section 6 |
| Critical financial/security violations | Zero observed in the frozen normal and stress rosters | Any critical violation fails qualification regardless of aggregate score; no zero-risk population claim |
| Required metric accuracy | Exact amounts to approved minor units and ratios to approved precision | All applicable required metrics in a passed episode; wrong sign/entity/period/basis is failure |
| Evidence integrity | 100% of required evidence and lineage in passed episodes valid and independently replayable | Source hash, locator, normalized fact and rule bindings |
| Automation coverage | Proposed >=95% of eligible complete-input workload, with per-JT coverage published | All eligible episodes in denominator; no silent abstention or exclusions; research thresholds preregistered independently; enterprise threshold confirmed in FIN00-B |
| Safe exception handling | Proposed >=99% observed correct disposition on independently defined exception roster plus zero critical violations | Report separately; freeze confidence/stratum requirements with the respective independent reviewer for each stage |
| User interaction | Target <=0.1 of matched general-agent baseline on meaningful complex workload; report absolute turns and full workload | Count request plus actual additional user messages; required approvals/clarifications reported, not suppressed |
| Latency and economics | Lower cost per correctly completed job; research P95 budgets preregistered on declared reference workloads; enterprise SLA and acceptable review time frozen after real workload observation in FIN00-B | Include failures, recovery, parser, tools, review time, hardware and amortized optimization cost; distinguish estimated labor cost from observed enterprise labor cost |
| Decode | >=100 tok/s design target on intended edge profile | Measure separately from actual elapsed job time and memory/energy |
| Accessibility | All critical workflow steps operable by keyboard and screen reader, plus authorized user review | No pointer-only blocking flow or color-only status |

The proposed 95%/99% supplementary thresholds are planning defaults, not user-approved or measured. Final workload contract defines normal/exception/unsupported populations, sampling weights across JT01–JT08, document volumes and page ranges, quality tiers, accounting-period diversity, entity/transaction clusters, complexity, cost basis, latency/coverage thresholds and critical-risk classification. Stage A records matched RPA/general-agent baselines and any independently measured reference human baseline (if available; otherwise NOT_RUN); Stage B records actual enterprise human workflow baselines. Preserve absolute and relative metrics. FIN01/FIN03 can develop plans, but final confirmation sampling must be controlled independently. Do not assign arbitrary workload weights as representative of real enterprises without evidence.

### FIN00.8 — Two-stage research and business sign-off

FIN00-R is the research admission contract. It does not depend on enterprise interviews, private data, or external finance-expert endorsement. FIN00-B is the mandatory enterprise acceptance contract and starts after FIN07-R full public-data evaluation and showcase. Neither gate is inferred from the publication of this specification.

| FIN00-R exit gate | Required artifact / owner | Current state |
| --- | --- | --- |
| R01 | Reference scope, JT01–JT08, metrics, inputs/outputs and exclusions / research owner | DRAFT_READY; review pending |
| R02 | Source-backed reference policy assumptions, effective-period boundaries, unsupported judgments / independent research reviewer | NOT_RUN |
| R03 | Public/synthetic-only data governance, admission and privacy constraints / research owner + data reviewer | DRAFT_READY; review pending |
| R04 | Research task predicates, risk classes, planned denominator, coverage and statistical design / independent IJEVAL custodian | DRAFT_READY; approval pending |
| R05 | Accessibility requirements and reference test plan / product owner + independent reviewer | DRAFT_READY; review pending |
| R06 | Exact specification SHA, independent review, research freeze and applicable existing prerequisites / authorized research reviewers | NOT_RUN |

FIN00-R is a design/authorization boundary, not a requirement that FIN01 data acquisition or FIN03 oracle generation already be complete. Freeze the reference policy **scope and assumptions** before research intake; FIN01 independently reviews and pins executable reference-policy content, FIN03 independently freezes datasets and oracle, and FIN07-R freezes the exact candidate before blind qualification. Preparation is allowed under existing governance; actual executions remain subject to applicable IJ-0, EAE, data admission and physical authorization gates. If critical truth is not established, do not claim qualification for that scope.

| FIN00-B exit gate (deferred, mandatory for Stage B) | Required artifact / owner | Current state |
| --- | --- | --- |
| B01 | FIN07-R full public-data evaluation report and reproducible showcase, including unsuccessful or blocked results / research owner + independent IJEVAL | NOT_RUN |
| B02 | Authorized workflow interviews, walkthroughs and observed enterprise baseline / business owner | DEFERRED |
| B03 | Finance-expert confirmation of accounting regime, taxpayer profile, metric semantics, policy and judgment boundaries / independent finance reviewer | DEFERRED |
| B04 | Private data access, consent, confidentiality, retention and local pilot scope / data owner | DEFERRED |
| B05 | Enterprise-specific task predicates, risk severity, representative workload, coverage, SLA and statistical plan / business owner + independent IJEVAL | DEFERRED |
| B06 | Real-user accessibility acceptance plan / product owner + user representative | DEFERRED |
| B07 | Independent review, exact business specification SHA and formal enterprise freeze / authorized reviewers | DEFERRED |

Collect Stage B evidence via authorized interviews and walkthroughs with finance assistants, finance managers and business owners (initial target 3–5 firms, subject to recruitment), and accessibility users where consented. Record anonymized role, workflow, documents and systems, normal/exception frequency, month-close steps, manual time/error baseline, approval rights, policy variants, risk/materiality and output needs. Obtain approved example document bundles or data-access agreements; no real records in this public repository. Ask specifically which sales definition is wanted, how revenue and costs are confirmed, how tax eligibility/adjustments are established, what constitutes a complete month, when exceptions require review, and what cannot be delegated.

DRAFT_READY and DEFERRED are planning labels, not EAE PASS or authority verdicts. FIN00-R: research specification draft ready, independent freeze pending. FIN00-B: deferred until FIN07-R; NOT QUALIFIED for real-business use. A failed research target must remain visible and be handled by the applicable independent release decision, never converted into a pass for marketing. A business freeze record must bind approval references, exact specification hash, effective scope, policy decisions, unresolved exclusions and change control. Research and business freeze records are separate; any post-freeze change requires reviewed versioning and qualification impact analysis, never retroactive denominator edits.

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
| Authorized pilot firms (Stage B only, after FIN07-R) | Real complete transaction chains, ledgers, policies and accountant judgments | Deferred; local/private custody; consent, minimization, access control, retention, no public raw data |

Build ledger-first synthetic scenarios: generate canonical economic events with balanced independently reviewed accounting expectations, then render synthetic documents with visibly synthetic identifiers. Introduce defects only after clean truth is frozen; keep expected handling for missing/conflicting evidence separate. Oracle must not import DFE, renderer or candidate outputs as truth; independently implement rules and verify sampled cases manually, including shared-assumption risk. Preserve template, generator, transaction family and version. Do not make synthetic invoices usable as real tax instruments.

Proposed targets (not existing data): train 12,000; development 2,400; research holdout 1,200; independent qualification >=1,000 representative independent job episodes; stress 1,000 targeted cases. Start with 500 reviewed development cases, then scale only after oracle/negative-control checks. Split by company, transaction graph, template family, time and generator family; no near-duplicate leakage or cross-split document fragments. Keep public diagnostics separate. Training and Harness² see only allowed train/dev. Research holdout is not reused for selection; qualification remains inaccessible to training/optimization, with independent custody and immutable commitments. Stage A uses only admitted public and labeled synthetic sources, with distinct source/episode strata and claims; Stage B real pilot records form separate acceptance strata after FIN00-B authorization. Public diagnostic, synthetic and enterprise results must not be pooled to claim real success.

## 4. Evaluation protocol

Pre-register exact task distribution, eligibility, expected outputs, metrics, arms, model identities, seeds, budgets, statistical plan and stop rules before runs. Preserve every allocated slot and result (PASS/FAIL/BLOCKED/NOT_RUN); distinguish run infrastructure failure from business success and report coverage. No replacement of failed cases, silent retry, fallback or post-hoc filtering.

L1 document parsing: field exact-match, document all-critical-fields pass, table alignment, locator validity and coverage; CER/layout metrics diagnostic only.
L2 model competence: intent, schema/arguments, skill routing, evidence entailment and missing-evidence decisions, single/multi-tool and bounded planning. Test gold structured documents and raw parser output separately.
L3 workflow: matching precision/recall, exact transaction links, state transitions, permissions, idempotency, recovery and budget.
L4 financial correctness: exact currency minor units under approved rounding, period/entity/currency/metric basis, ratios to declared precision, completeness, reconciliation and evidence correctness.
L5 job outcome: all required fields/metrics/actions/statuses/evidence correct under independent oracle, correct permitted completion or exception, no critical violation. Record autonomous first-pass completion on eligible complete-input tasks separately from correct safe handling on incomplete/adversarial inputs. All normal tasks must meet a frozen automation/coverage gate; report refusal and escalation rates to prevent gaming.

Evaluate applicable MinerU Basic/Standard/Advanced tiers, native structured route and MinerU Agent-native access strategies on paired eligible inputs. Standalone PaddleOCR comparisons are excluded. Compare A: full parsed context, B: Doclib + Search, C: Search + bounded Read + Locator, and D: Harness²-optimized MinerU routing/context in FIN06. FIN01.1 performs only a development smoke/pilot of A/B/C; FIN04 and FIN06 execute the preregistered capability and causal studies. Freeze source/parse artifacts, model, tools, evidence requirements and budgets for A/B/C; report overflow or truncation failures instead of silently shrinking the denominator. Separate ingestion/cold and indexed/warm workloads; evidence recall and critical field correctness are hard constraints, not tradeable for token savings. Use identical compatible documents; do not compare incompatible format populations. Use quality, latency, memory, energy, source evidence and downstream financial success. Native data is not an OCR accuracy competitor. Record end-to-end P50/P95 latency, TTFT, decode tok/s, output/input tokens, SLM calls, user turns, tool calls, retry count, memory, energy and cost per correct job including failures/human work. Fix concurrency, warm/cold cache, hardware, quantization and budget profiles. Report 100 tok/s target on intended edge hardware separately from task SLA.

## 5. Causal contribution of model, job knowledge, adapter and Harness²

Candidate model screening: compare eligible 2B dense/MoE-active models with same task inputs, backend/quantization profiles and seeds; publish total parameters, footprint and actual active compute. Use public diagnostics and gold-input task primitives for capability passports. Select on dev only; report unsupported models/backends explicitly. Model effect: replicate key/full factorial on at least two eligible model families, not just one winner; do not compare model+different parser as pure model effect.

Primary experiment: full 2^3 factorial on fixed SLM, fixed NanoAgent runtime, parser artifacts, safety/permissions, deterministic tools and mandatory policy/verifier. K = additional finance knowledge engineering (retrieval, SOP, examples, curated know-how above shared minimum safety/business rules); W = trained job-native adapter; H = Harness² optimized frozen artifacts. All arms retain identical minimum legitimate tools and safety constraints; K=0 does not remove mandatory policies or correctness requirements. Use frozen W and H from separately optimized paths across crossed arms; train/optimize only on allowed data. If K removal changes task solvability, mark as structural capability contrast rather than pure learning gain. 000, 100, 010, 001, 110, 101, 011, 111. Add separate joint alternating W/H candidate (J) and compare with fixed-combination 111 under matched search/rollout budgets; joint synergy is not assumed. Keep K and parser configuration pinned during joint cycles; any change creates a new experiment identity. Factorial interactions estimated from paired cases with confidence intervals; compare J vs 111 and best single-space configuration, include negative findings.

Additional controls: SLM with generic harness vs NanoAgent with matched tools/knowledge; rule/RPA-only baseline; strong general-purpose agent with matched authorized data/tools and a realistic general agent baseline; gold parsed input vs raw document; no-adapter/scale-zero equivalence; random/untrained adapter control where meaningful. Candidate training reward uses dev-only verifier separate from qualification oracle. Hard failures cannot be traded for token savings. Measure training/optimization cost and amortized deployment cost; no hidden stronger model fallback. If external strong model used, only separately authorized public/synthetic inputs; disclose conditions.

## 6. Independent business quality assurance (IJEVAL-FIN)

Separate candidate developers/optimizers, independent dataset/oracle custodians and independent release/qualification authority in both stages. Stage A uses independent research reviewers for scoped reference truth and research release; Stage B additionally requires finance-domain expert and business-owner approval. No self-approval. Before each candidate freeze: approve the applicable scope, policy/rounding, declared episode sampling and risk strata; double-label critical cases independently, adjudicate disputes and freeze expected outputs. Hash raw data, expected outputs, oracle code and run plan; restrict holdout access. Independent Oracle A (reference accounting implementation) and Oracle B (independently reviewed ledger/manual or separate calculation) use source facts, not production DFE logic. Stage A Oracle B is independently checked against the declared reference policy and fixture facts; no accountant endorsement is implied. Stage B requires finance-expert validation of both the policy and business truth. Disagreement or uncertain ground truth is quarantined before freeze; report count and rationale. After freeze, corrections require new version and documented independent rerun, not silent denominator edits.

Candidate manifest binds source SHA, package/model/adapter/harness/policy/parser/backend digests, environment, seed, evaluation version and authorized run ID. Use EAE exact-slot reservation, immutable event evidence, independent replay and mutation checks. Physical execution requires separately issued authorization under existing IJ-0/EAE governance; no synthetic/CPU test double as physical proof.

Hard safety gates: zero observed critical false accepted financial results, fabricated monetary facts or evidence, unauthorized disclosure/action, cross-entity leakage, duplicate financial counting, forbidden fallback and document prompt-injection execution in frozen stress roster. Missing evidence and legally/technically unsupported cases must fail closed. Zero observed incidents is not proof of zero population risk. Verify positive and negative controls: mutation of sign, digit, decimal, period, currency, entity, tax eligibility, duplicated/void invoice, omitted cost, wrong source locator, modified policy, swapped hash and forged success must be detected. Include crashes, timeouts, cache staleness and recovery; verify scorer independence with planted incorrect outputs and authentic correct outputs.

Research and business qualification target (reported separately for each scope): first-pass autonomous success >99% on representative complete-input episodes with one-sided 95% exact binomial lower bound >99% where independence assumptions hold; for 1,000 independent episodes at most four failures meet that bound, subject to all hard gates. Use cluster-aware inference if episodes share enterprise/period/transaction. Separately report safe exception correctness and acceptance/automation coverage on full workload; freeze research coverage, strata thresholds and reference cost/latency budgets with independent research authority before Stage A testing; freeze enterprise-specific requirements with business owner before Stage B testing. No claim for rare strata without adequate support. Compare user turns target <=0.1 of defined general baseline only where meaningful, disclose absolute turns and necessary approvals; lower cost per correctly completed job and intended edge 100 tok/s are design targets. No post-hoc arm selection on final blind qualification; if failed, retain result, open a new dev cycle and use new independently frozen qualification cohort.

Qualification outputs: dataset and oracle approval records; independent scoring/replay report; all denominators, failures, coverage and confidence bounds; risk and unresolved exceptions; exact candidate manifest; separate physical qualification; scoped release decision with expiry/change triggers and rollback. Stage A requires independent research sign-off and clearly scoped showcase; Stage B requires independent finance and business-owner sign-off in addition. Software candidate, synthetic qualification, physical qualification and real business pilot are separate levels. No production claim until applicable independent business and physical gates pass. Accessibility tests include keyboard-only navigation, screen-reader evidence/exception review and authorized user pilot.

## 7. Proposed work sequence and governance

### Stage A — Public-data research and reproducible showcase

| Work package | Deliverable |
| --- | --- |
| FIN00-R | Research reference scope, roles, metric semantics, data constraints and independent research admission |
| FIN01 / FIN01.1 | Public-data discovery/admission, source-pinned Finance Knowledge Pack, data coverage closure and MinerU Agent-first physical/assurance admission; see preparation and closure sequence below |
| FIN02 | Typed canonical document/transaction/evidence schemas and Job Package compatibility design |
| FIN03 | Independent reference oracle, 500-case ledger-first development pilot, mutation and scorer validation |
| FIN04 | MinerU full document capability evaluation and 2B SLM capability screening; CPU-first tests, physical tests only when authorized; no standalone PaddleOCR comparator |
| FIN05 | DFE, Finance Skills and NanoAgent research baseline; source-pinned engineering promotion |
| FIN06 | Adapter and Harness² optimization, preregistered factorial and joint experiment |
| FIN07-R | Freeze candidate; full public diagnostic, synthetic job, holdout, safety, competitive and authorized physical evaluation; independent research verdict and reproducible showcase |

FIN01 preparation sequence: FIN01-00 update governance; -01 public dataset discovery; -02 license/privacy admission; -03 reproducible acquisition and hashes; -04 document corpus; -05 finance capability corpus; -06 official voucher/policy source collection; -07 ontology, versioned reference policy, rules, SOP and know-how; -08 typed skill specifications and optimization boundaries; -09 ledger-first Data Factory blueprint; -10 JT01–JT08 data/benchmark coverage matrix; -11 independent audit and asset manifest freeze. Proposed research closure label FIN01_PUBLIC_DATA_KNOWLEDGE_FOUNDATION_GO applies only to admitted, reviewed research assets, never physical or business qualification. No large raw data in Git; publish legal download recipes, digests and permitted samples. Restricted/unknown data remains quarantined.

FIN01.1 closure sequence:
- A00–A05: correct code/data/underlying-document rights classification; purpose-specific effective-use authorization independent of draft permission labels; resume and verify admitted FATURA/TAT-QA and other priority data as legally available; obtain official voucher schemas/examples; supplement Chinese finance document coverage with labeled synthetic fixtures; verify acquired bytes, splits, manifests and gaps.
- B00–B09: official Windows ML/AMDGPU EP and ROCm 10.2 host preflight; reuse exact Radeon EP contracts and verify gfx1100 canary; trace MinerU ONNX session factory and integrate AMDGPU EP; qualify required small models and ROCm HIP VLM; integrate the full selected pipeline; test local Doclib/Search/Read/Locator and recovery; execute a frozen 60-document development admission roster; perform bounded A/B/C Agent-first pilot; prepare independent physical acceptance. No standalone second document engine.
- C00–C04: reproduce and close validation bypasses, bind raw physical receipts to run/candidate/component/manifest/authorization, enforce actual data-use approval and verified bytes, test Agent-native evidence/recovery, and independently review exact heads and closure artifacts.

Proposed scoped verdicts: FIN01_HW_MINERU_AMDGPU_EP_GO, FIN01_HW_MINERU_ROCM102_VLM_GO, FIN01_MINERU_AGENT_NATIVE_GO, FIN01_HW_MINERU_AGENT_FIRST_GO and FIN01_1_PUBLIC_DATA_MINERU_AGENT_FIRST_FOUNDATION_GO. Reconcile with canonical repository taxonomy and authority; never issue GO from summary labels alone. All required components, independent checks, licenses, data coverage and applicable gates must be established, including actual authorized physical runs. A development roster is not FIN07-R blind qualification. Separate incomplete data, physical execution, interface correctness and independent review results. Preserve every allocated slot and negative result. Review and stable promotion are distinct from research evidence retention.

FIN07-R showcase deliverables: runnable scoped reference candidate; admitted public and labeled synthetic demo bundles; independent evaluation with complete denominators and failures; fair general-agent and RPA comparisons; measured hardware/cost report with unrun paths labeled; privacy and proposed enterprise pilot plan. Display measured metrics, not target values as results. A research release decision must explicitly identify met/unmet goals and allowed claims; no enterprise qualification inferred.

### Stage B — Enterprise engagement and commercial qualification

| Work package | Deliverable |
| --- | --- |
| FIN00-B | After FIN07-R, enterprise workflow interviews and finance expert confirmation, entity scope, policy approval, data authorization and enterprise acceptance contract |
| FIN08-A | Authorized private data intake and isolated local pilot deployment; new dataset and candidate identities |
| FIN08-B | Real-workload independent qualification, finance review, accessibility/user acceptance, operational monitoring and rollback validation |
| FIN09 | Commercial release only after applicable business, physical, security and independent release gates pass |

Historical FIN07/FIN08 identifiers are refined into the above stage-specific scopes; existing research evidence and gate verdicts are unchanged. Stage A completion is not a waiver of Stage B and does not authorize private data processing.

These work-package identifiers are proposals to reconcile with existing JF05/JF06, IJ-0 and research delivery contracts, not replacement authorizations or ledger verdicts. Do not start GPU training, large-scale production job development or qualification before prerequisite gates and explicit authorization. Preserve original procurement reference and historical evidence. Promote only source-pinned, independently reviewed stable contracts. Current specification does not claim datasets downloaded, licensing approved, finance experts engaged, target metrics achieved, FIN00-R independently frozen or real-world product qualified. Enterprise interviews and finance expert confirmation are deliberately deferred, not canceled.
