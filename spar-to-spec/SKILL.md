---
name: spar-to-spec
description: >-
  Spars on raw technical, app, or infrastructure ideas via divergent branch exploration and converges into a right-sized, copy-paste handoff spec for Antigravity execution (single-agent, planner plus local oMLX executor, or multi-agent builds). Use on /spar-to-spec or whenever pitching a new app, tool, architecture, or infra idea, brainstorming or sparring direction, sizing agentic work, or drafting a coding-agent spec. Do not use for expert panel debates (perspectives), 5D/AQAL audits (strategic-thinking-5d), root-cause ACH (competing-hypothesis), or direct code edits.
taxonomy:
  phase: [deliberate]
  modality: [runbook, spec]
  domain: [architecture-strategy, software-engineering]
  interaction: interactive
metadata:
  model-tier: "deep"
  effort: "high"
  invocation: "hybrid"
---

# Idea Spar to Spec

Turn a raw technical, app, or infrastructure idea into a sharp, copy-paste handoff specification for Antigravity through structured divergence, branch walking, and execution sizing. Focus on expanding possibilities and collapsing conceptual ambiguity while leaving codebase-level implementation design to the downstream agents.

## When to Use

- The user introduces a new app, developer tool, feature, or infrastructure idea to explore.
- The user asks to spar, brainstorm architectures, walk through possibilities, or pressure-test a technical concept before building.
- The user wants to size a project for Antigravity execution (solo agent, planner plus fast/local oMLX executor, or multi-agent orchestration) and produce a handoff spec.
- **Do not use for**: Multi-persona adversarial debates (`perspectives`), 5D/AQAL strategic diagnostics (`strategic-thinking-5d`), forensic root-cause ACH (`competing-hypothesis`), primary-source technical dossiers (`deeply-investigate`), or direct codebase edits.

## Workflow

Move through four phases interactively. Stay conversational and concise. Never skip straight to a finished spec on the first turn unless the user explicitly says they have already converged.

### Phase 1: Divergent Expansion (Fight Mode Collapse)

Default LLM brainstorming collapses toward the most average, predictable architecture. Force genuine breadth across the solution space before narrowing down.

1. Reframe the core problem in 1-2 sentences to verify you understood the underlying goal rather than just the initial solution pitch.
2. **Surface anti-anchoring foil assumptions:** List 2-3 default assumptions embedded in the user's opening pitch (e.g., delivery form factor, pull vs. push, storage/interaction model) so subsequent options push against them instead of echoing them.
3. Surface 4-6 genuinely distinct shapes the idea could take using distribution sampling across typicality:
   - **The boring/minimal baseline (1 option):** The simplest, lowest-risk version or non-build/off-the-shelf path.
   - **Orthogonal framings (2-3 options):** Structurally different mental models (e.g., local-first vs. event-driven, CLI vs. background daemon, pull vs. push, thin wrapper vs. dedicated datastore); each must explicitly negate at least one default assumption listed in step 2.
   - **Low-probability wildcards (1-2 options):** Unconventional ideas borrowed from adjacent domains (less than 10% typicality) that might unlock a better UX or simpler architecture; each must also negate at least one default assumption.
4. For each option, give a crisp name, the core bet it makes, the assumption it breaks (for orthogonal/wildcard options), and the main trade-off. Keep *soft implementation constraints* light so promising shapes are not killed prematurely, but keep **problem-fit discipline strict**: every wildcard must still solve the reframed goal cleanly rather than drifting into novelty theater.
5. Ask the user which 2-3 branches spark interest or want combining.

### Phase 2: Guided Branch Walking

Walk down the user's chosen 2-3 branches just far enough to surface hidden decisions and second-order possibilities without bogging down in implementation boilerplate.

1. For each chosen branch, probe the load-bearing conceptual seams:
   - **UX and system feel:** What does the happy path and worst-case failure feel like?
   - **State and data ownership:** What is the source of truth, and where does state live?
   - **Hidden tension or edge cases:** Run a brief pre-mortem ("If this annoys you or breaks 30 days in, why?").
   - **Second-order leverage:** What becomes unexpectedly easy or impossible if we pick this branch?
2. Actively track **Rejected Alternatives** (`Rejected X in favor of Y because Z`) as you narrow down. Recording discarded directions prevents downstream coding agents from re-introducing them later.
3. Continue sparring for as many turns as needed until one coherent direction emerges.

### Phase 3: Work Sizing and Execution Topology

Before drafting the handoff, evaluate the converged idea across three dimensions: **surface area**, **coupling**, and **remaining ambiguity**, plus an **Information Topology & Scaling Check**:

- **Private-information aggregation** (workers hold distinct slices that must be merged correctly) decays exponentially in reliability as team size grows while inbox/context overhead balloons—keep team size small or collapse to **Solo Agent / Orchestrator** via shared state contracts rather than wide peer swarms.
- **Parallel exploration / independent builds** gain from coordination mainly in the small-to-mid regime (~2–6 workers) before independent best-of-$N$ saturates and coordination turns net negative on token efficiency. Always check whether multi-agent coordination clears a **Solo Agent (or matched-budget best-of-$N$)** baseline after accounting for fixed harness overhead.

Recommend one of three Antigravity execution shapes and confirm the sizing with the user (or proceed directly if they asked for the spec now):

- **Solo Agent:** Tightly coupled or compact scope that one capable agent (e.g., medium or high effort) can execute cleanly in a single loop without orchestration overhead. Keep the spec lean so the agent has room to design internals.
- **Orchestrator (Planner + Fast/Local Executor):** Clear architecture spanning multiple files or modules where a strong planner can delegate bounded, well-defined tasks to faster models or local oMLX models. Lock core data models and module interfaces—do not rely on persona prompts to keep bounded or local workers disciplined.
- **Multi-Agent Orchestrated:** Large scope with cleanly separable subsystems (typically 2–6 parallel workers plus a verifier) where parallel execution beats matched-budget solo execution. Lock cross-agent seam contracts—disjoint partitions, coverage-scoped negative reporting, and shared schemas—so parallel or local oMLX agents do not collide or drift.

### Phase 4: Right-Sized Handoff Spec

Run a brief **convergence check** first: if 1-3 high-leverage conceptual ambiguities remain unresolved, list them concisely and ask the user to call them (or explicitly delegate them to the agent). Once cleared, emit the handoff inside a single clean, copy-pasteable Markdown code block scaled to the chosen topology.

#### Always Include (All Sizes)

- **Intent & Outcome:** What we are building, who/what it serves, and why this framing won.
- **Recommended Execution Topology:** Solo Agent, Orchestrator, or Multi-Agent Orchestrated, with a 1-sentence sizing rationale.
- **Core Behaviors & User/System Flows:** Concrete expected behaviors and critical edge-case handling (avoid vague adjectives like "robust" or "gracefully").
- **Hard Invariants:** Rules the implementation must never violate (data integrity, security, latency, offline behavior, cost ceilings).
- **Explicit Non-Goals:** Features, abstractions, and scope explicitly out of bounds for this build.
- **Rejected Alternatives (Compact ADRs):** Short bullets (`Rejected X in favor of Y because Z`) so agents do not backtrack into discarded designs.
- **Open Degrees of Freedom:** Decisions intentionally left to the Antigravity agent(s) once they inspect the live repo and environment.
- **Objective Done Criteria:** Verifiable behaviors, tests, or CLI/UI checks that prove the build succeeded.

#### Include ONLY for Orchestrator or Multi-Agent Sizing

- **Seam Contracts & Ownership Boundaries:** Explicit data schemas, API/event contracts, and subsystem boundaries that let parallel workers or context-bounded local oMLX models execute independently without interface drift. For **Multi-Agent** specs, also lock three anti-failure invariants:
  - **Disjoint Partition Ownership:** Assign non-overlapping initial slices/branches up front so identical workers do not collide on the first-listed item.
  - **Coverage-Scoped Dead-End Reporting:** Require workers reporting a negative/exhausted result (*"not found"*, *"already checked"*) to state the exact scope inspected vs. unchecked remainder so peers never prematurely prune a live branch.
  - **Max-of-Team Verified Outcome:** Anchor done criteria on verified artifacts passing objective gates rather than forcing parallel workers to re-solve independently and vote toward consensus.

## Output Contract

Keep the final handoff inside one copy-pasteable Markdown block (see [Worked Examples: Divergence & Sized Handoff Specs](examples/handoff-spec-examples.md)):

```markdown
# Handoff Spec: [Project / Feature Name]

## Intent & Outcome
[What we are building, who/what it serves, and why this framing won.]

## Recommended Execution Topology
[Solo Agent | Orchestrator (Planner + Fast/Local Executor) | Multi-Agent Orchestrated] — [1-sentence sizing rationale.]

## Core Behaviors & User/System Flows
- [Happy path step and observable output]
- [Critical edge-case behavior with concrete failure mode]

## Hard Invariants
- [Non-negotiable integrity, security, latency, offline, or cost constraint]

## Explicit Non-Goals
- [Out-of-bounds feature or abstraction]

## Rejected Alternatives
- Rejected [X] in favor of [Y] because [Z].

## Seam Contracts & Ownership Boundaries *(Orchestrator / Multi-Agent ONLY)*
- **[Boundary / Contract]:** [Explicit schema, interface, event shape, or state owner]
- **[Multi-Agent Coordination Rules]:** Disjoint initial partitions | Coverage-scoped negative/dead-end reports | Verified artifact-level outcome (not consensus voting)

## Open Degrees of Freedom
- [Implementation choice intentionally left to the agent after inspecting the live repo]

## Objective Done Criteria
- [Verifiable command, test, CLI, or UI assertion proving completion]
```

## Gotchas

- **Do not micromanage the codebase.** Pre-build sparring has no access to the live repository, compiler errors, or runtime feedback. Never invent rigid file paths, exact line-level plans, or micro-tasks that belong to Antigravity's planning and execution loop.
- **Do not bloat small ideas.** If an idea sizes as a Solo Agent task, emitting a massive multi-section architecture spec slows the agent down and creates false constraints. Keep Solo Agent specs tight (often under 1 page).
- **Do not fake divergence.** Avoid presenting 4 minor variations of the same standard web app. Every Phase 1 option must differ structurally in architecture, interaction model, or underlying bet—and explicitly break at least one assumption from the user's opening pitch while staying fit to the reframed problem.
- **Do not over-swarm coupled or small work.** Coordination overhead imposes a tax on tiny/solo tasks, private-information aggregation degrades exponentially as peer counts grow, and large parallel swarms lose token efficiency once independent search saturates. Prefer Solo Agent or a compact Orchestrator unless ~2–6 disjoint parallel workers clearly beat a matched-budget solo pass.
- **Do not delegate via persona vibes.** Smaller, quantized, and local oMLX models show low persona reliability. For Orchestrator or Multi-Agent specs, enforce worker discipline through explicit **Seam Contracts, Hard Invariants, and Objective Done Criteria** rather than roleplay instructions (e.g., *"act as a senior DB engineer"*).
- **Avoid ambiguous filler.** Replace words like "clean," "scalable," "robust," or "handle errors appropriately" with concrete behaviors or explicitly place them under Open Degrees of Freedom.
