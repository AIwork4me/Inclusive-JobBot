# Inclusive JobBot

**Purpose-built Edge AI for Accessible Employment.**

Inclusive JobBot aims to enable employees, including people with accessibility needs, to perform defined professional tasks with small, locally deployed language models. Each JobBot combines model intelligence, specialized job knowledge and skills, and deterministic execution. The model proposes; deterministic business rules, schema validation, permission checks and human confirmation decide.

## Architecture principles

> Optimization may be exploratory. Production execution must be deterministic and controlled. Product quality must be demonstrated by an independent assurance system.

Scientific research and stable engineering follow separate delivery lanes. Research explores hypotheses, learns from failures and preserves reproducible evidence, including negative results. Stable engineering consumes explicitly promoted, versioned artifacts through independently reviewed contracts, reproducible tests and release gates. Research success, software CI, physical qualification and business acceptance are distinct milestones; none grants the authority of another.

Production execution uses frozen, qualified components. Model outputs remain proposals rather than authority to change business state. Permissions, approvals, transaction boundaries, verification, bounded recovery and fail-closed behavior are enforced outside the model. Deterministic execution refers to these controls and state transitions, not a guarantee that every model output is identical.

See [Research-to-engineering delivery policy](docs/consolidation/ENGINEERING_GOVERNANCE.md) and [AGENTS.md](AGENTS.md) for the applicable governance, evidence and authorization rules.

## Target architecture: 5 + 2 + 1

Five core technologies, two cross-cutting systems and one productization platform form the modular architecture for purpose-built JobBots.

| Layer | Component | Responsibility |
| --- | --- | --- |
| Core 1 | **2B-class SLM** | Language understanding, bounded reasoning and action proposals. Candidates include dense models of approximately 2B parameters and MoE models with approximately 2B active parameters; total weight footprint and deployment cost are evaluated separately. |
| Core 2 | **Harness Adapter** | Weight-space specialization of model behavior for a defined job and harness: skill selection, tool use, structured arguments, recovery and stopping decisions. |
| Core 3 | **Job Knowledge & Skills** | Versioned professional knowledge, expert know-how, SOPs, business policies, executable skills, tool contracts and job-specific acceptance criteria. |
| Core 4 | **NanoAgent** | Deterministic agentic runtime: state, workflow, gateway, permissions, approvals, execution budgets, idempotency, checkpointing, recovery and result verification. |
| Core 5 | **Harness²** | Offline harness-space optimization using execution evidence to improve prompts, context, skills and workflows within approved constraints. |
| Cross-cutting 1 | **IJEVAL** | Independent evaluation, evidence integrity, causal comparisons, regression testing and qualification against frozen acceptance criteria. |
| Cross-cutting 2 | **Hardware Backend** | Model execution and hardware portability across qualified GPU, NPU and CPU targets, with explicit backend identity, quantization and performance validation. |
| Platform | **JobBot Factory** | Job specification, versioned Job Packages, joint optimization orchestration, component integration, packaging, deployment, upgrade and rollback. |

These components are organized across three operational planes rather than a sequential five-layer inference stack:

- **Offline optimization:** Harness Adapter training in weight space and Harness² optimization in harness space, coordinated through controlled experiments and joint candidate selection.
- **Online execution:** a frozen SLM and compatible adapter, a versioned Job Package, NanoAgent, a qualified hardware backend and authorized business tools.
- **Assurance and delivery:** IJEVAL independently evaluates candidates; JobBot Factory assembles and delivers versions only under the applicable release and qualification gates.

```mermaid
flowchart TD
    subgraph O["Offline optimization"]
        J["Joint optimization controller"]
        W["Weight space: Harness Adapter"]
        H["Harness space: Harness²"]
        J --> W
        J --> H
    end
    subgraph E["Online execution"]
        U["Accessible user interface / application"]
        N["NanoAgent runtime"]
        M["2B-class SLM + qualified adapter"]
        K["Job Package: knowledge, skills, policies and harness"]
        B["Hardware backend"]
        T["Authorized business tools"]
        U --> N
        N --> M
        N --> K
        M --> B
        N --> T
    end
    subgraph A["Assurance and delivery"]
        Q["IJEVAL: independent qualification"]
        F["JobBot Factory: versioned product delivery"]
        Q -->|"Qualification evidence"| F
    end
    W -->|"Candidate adapter"| Q
    H -->|"Candidate harness"| Q
    N -->|"Execution evidence"| Q
    N -.->|"Authorized research traces"| J
    F -->|"Approved release artifacts"| M
    F -->|"Approved release artifacts"| K
```

The optimizer may propose changes to model adapters and harness artifacts, but it must not grant itself release authority, modify production permissions or bypass independent qualification. Frequently changing business facts and policies belong in governed job assets rather than being embedded solely in model weights. Production runtime remains local under the existing repository rules; any offline research involving external services requires appropriate authorization and data protection.

## Research direction: JF-1.1

**First Qualified JobBot via Joint Weight-Space & Harness-Space Optimization** is the proposed next research-to-product milestone. Its purpose is to establish whether a 2B-class model, a specialized adapter, job knowledge, NanoAgent and an optimized harness can jointly outperform general-purpose agents on a defined job.

The research design separates baseline, runtime specialization, job knowledge, weight-space optimization, harness-space optimization and joint optimization through controlled ablations. The resulting candidate must be compared with capable general-purpose agents under comparable task, tool and knowledge conditions, and independently qualified on held-out tasks. Training and candidate selection must not consume the final qualification set.

Commercial design targets, **not achieved or qualified results**, are:

| Metric | Target |
| --- | --- |
| First-pass end-to-end job success | Greater than 99% within a defined job scope, supported by independent statistical qualification |
| User interaction turns | At most one-tenth of a comparable general-purpose agent on an appropriately scoped task distribution, with necessary clarification and approval preserved |
| Model scale | Approximately 2B dense or active parameters, subject to total memory and deployment constraints |
| Decode throughput | 100 tokens/s or higher on the intended edge hardware, measured separately from end-to-end task latency |
| Business economics | Lower cost per correctly completed job, accounting for inference, tools, retries, human intervention and hardware |

A qualified reference JobBot is a step toward real-world pilots, edge hardware qualification and repeatable cross-job delivery. The current procurement reference is synthetic; it does not establish real employee or enterprise validation.

## Current implementation and qualification status

The original IJ-0 reference stack uses llama.cpp `llama-server` on Windows AMD Radeon (gfx1151), Google Antigravity Python SDK and SHA256-verified OpenBMB MiniCPM5-2B weights from ModelScope.

The JobBot Factory engineering foundation has been integrated through [PR #30](https://github.com/AIwork4me/Inclusive-JobBot/pull/30). The architecture above defines the target system and does not imply that every component is implemented, trained, physically qualified or commercially accepted. The existing IJ-0 prerequisite and authorization gates remain in force. See [JF-1.0 foundation tracking](https://github.com/AIwork4me/Inclusive-JobBot/issues/21) and [JF closure tracking](https://github.com/AIwork4me/Inclusive-JobBot/issues/27) for open gates and remaining work.

Nothing in this repository is a claim of production readiness, of real employee validation, or of DEEPX DX-M2 hardware results.

See [AGENTS.md](AGENTS.md) for the working rules, [HANDOFF.md](HANDOFF.md) for the current state, and [reports/](reports/) for evidence-backed reports.

## License

Apache-2.0 for original code in this repository. Third-party components keep their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
