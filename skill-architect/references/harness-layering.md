# Antigravity Harness Layering, Invocation & Model Tiers

Decision rubrics for deciding **whether** a capability should be a skill (versus another Antigravity / Gemini CLI primitive), **how** it should be invoked, and **which** model/effort tier it needs.

---

## 1. Gate 0: Should This Be a Skill?

Before scaffolding a new skill, check whether a native harness primitive is a better fit. Skills shine for **reusable, on-demand domain procedures, epistemic lenses, and verification harnesses**—not always-on repo policy or generic orchestration.

| Need / Signal | Right Primitive | Why Not a Skill? |
| :--- | :--- | :--- |
| Always-on repo rules, coding standards, forbidden commands, architecture constraints | **Persistent Rule** (`AGENTS.md`, `GEMINI.md`, `.agents/rules/*.md`, e.g., `.agents/rules/code-design-principles.md`) | Rules load deterministically by directory scope (dedicated 20k-token budget, 24 KB/file) without relying on prompt-matching triggers. |
| Interactive planning, requirements alignment, or design interviews | **Native `/plan` or `/grill-me`** | Built into Antigravity CLI with structured planning UI and decision loops; duplicating this as a skill adds prompt bloat. |
| Long-running autonomous persistence ("keep working until verified") | **Native `/goal`** | Native harness manages continuation loops and completion discipline directly. |
| Deep multi-perspective reasoning or rigorous verification on a hard one-off task | **Native `/boost`** | Uses harness-level deep thinking and verification without carrying permanent startup trigger overhead. |
| Parallel multi-agent work on a shared board or scripted agent fan-out | **Native `/swarm`, `/teamwork`, or `run_workflow`** | Orchestration topology belongs to the harness. Skills compose *inside* workers rather than re-implementing multi-agent coordination. |
| Remembering a user correction or personal workflow preference across sessions | **Native `/learn`** (or rule update) | Persists preferences cleanly without adding a new triggerable skill to startup context. |
| Scheduled or delayed recurring execution | **Native `/schedule`** | Timer/cron lifecycle is managed by the runtime. |
| Context isolation, read-only exploration sandbox, or parallel delegation | **Subagent Persona** (`define_subagent` / `invoke_subagent`) | Subagents isolate context windows and permissions. Pair a subagent *with* a skill when it needs domain expertise (e.g., `deeply-investigate`). |
| Deterministic lifecycle automation (`SessionStart`, `SessionEnd`, pre/post-tool guards) | **Hook** (`hooks.json`) | Runs deterministically with zero LLM turns or token spend. |
| Pure deterministic transform, linter, or API call needing zero judgment | **Standalone CLI Script** or **MCP Server** | If `--help` + exit codes suffice with no domain heuristics, gotchas, or review criteria, keep it as a plain CLI tool. |
| **Reusable on-demand domain procedure, invariant spec, epistemic lens, or validated tool workflow** | **Agent Skill** (`.agents/skills/<name>/SKILL.md`) | Progressive disclosure loads only `name` + `description` at startup and brings in domain knowledge, gotchas, and deterministic validators only when relevant. |

### Composition Over Duplication
Skills should **compose with** Antigravity primitives rather than re-implement them:
- A `critique` or `explore` skill can instruct the agent to delegate heavy read-only work to a subagent *when supported by the harness* (with a sequential fallback for Gemini CLI).
- A `maintain` skill can pair a CLI engine in `scripts/` with optional `hooks.json` lifecycle triggers documented in `references/` (see `engineering-log`).
- Never bundle generic multi-step progress-tracking frameworks inside a skill—Antigravity's `update_steps` and `/plan` handle live checklists natively.

---

## 2. Invocation Posture (`metadata.invocation`)

Separate **how a skill triggers** (`metadata.invocation`) from **how it behaves once active** (`taxonomy.interaction`: `interactive` vs. `autonomous`).

| Value | Meaning | Best Used For | Description Guidance |
| :--- | :--- | :--- | :--- |
| **`auto`** | Agent routes to the skill automatically from user intent. | Low blast-radius, high-precision domain tasks where silent activation adds clear value (e.g., `human-readable`, `discord-webhook-script-writer`, `cad-floorplan-designer`). | Third-person capability + concrete trigger keywords + explicit `Do not use for...` non-triggers. |
| **`manual`** | Activated explicitly via `/skill-name` or direct user request; should not hijack routine turns. | High blast-radius actions, session-end capture, heavy cognitive frameworks, or opinionated lenses that alter tone/workflow (e.g., destructive ops, `/engineering-log`, `/perspectives`). | Begin trigger clause with `"Use only when explicitly invoked via /<skill-name> or when the user directly asks for..."` plus explicit non-triggers. |
| **`hybrid`** | Primary path is `/skill-name`, with narrow, unambiguous ambient triggers. | Meta-tooling and specialized workflows that users often invoke by name but occasionally describe verbatim (e.g., `skill-architect`, `quant-edge-auditor`). | List `/<skill-name>` alongside narrow, unmistakable trigger intents and explicit exclusions. |

---

## 3. Model & Effort Tier Guidance & Runtime Model Resolution

Record capability-based hints—not brittle model version strings—inside the Open Skills standard `metadata` map so manifests stay valid across Antigravity CLI, Gemini CLI, and future model generations:

```yaml
metadata:
  model-tier: "standard"   # fast | standard | deep | orchestrator
  effort: "medium"         # low | medium | high | xhigh
  invocation: "auto"       # auto | manual | hybrid
```

### Runtime Model Resolution Order

When a skill recommends a model tier or delegates work to subagents/CLI invocations, resolve the concrete model at runtime rather than hardcoding model IDs:

1. **Explicit User Instruction**: Always honor any model or effort level named by the user.
2. **Optional Local Inference First (Eligible Tasks Only)**: For `fast`-tier skills and bounded local subtasks (transcript/log/file summarization, single-pass prose cleanup, local semantic search, parallel boilerplate), check runtime availability once (e.g., `omlx` MCP `omlx_status` -> `available: true`, or CLI `--backend auto`). When available, offload locally using `file_paths`, `bypass_cache: true`, explicit schemas/invariants (never persona roleplay), and deterministic validation; when absent or invalid, fall back immediately to the matching Gemini/cloud tier without debugging a missing local server. Keep `deep` reasoning, multi-persona debate, adversarial falsification, spatial geometry, multi-file edits, and external web lookup on frontier cloud models.
3. **Zero-Cost Harness Introspection (0ms)**: Check portable subagent aliases (`inherit`, `flash_lite`, `flash`, `pro`) and concrete models already exposed in the active runtime's tool schema (or `swarm(action="models")` inside an active `/swarm`). Default to `inherit` unless delegating a clearly lighter or heavier stage.
4. **On-Demand CLI Discovery**: When launching a headless CLI run or recording/selecting a concrete account-available model ID, run the host CLI's discovery command if installed (e.g., `agy models` on Antigravity CLI) rather than guessing static model names, and pick the strongest available model matching the skill's `model-tier` + `effort`.
5. **Graceful Fallback**: If the harness does not expose model selection, proceed on the active session model and rely on deterministic scripts and verification gates.

### Capability Tier Profiles

| `model-tier` | Typical `effort` | Capability Profile | Ideal Skill Profile |
| :--- | :--- | :--- | :--- |
| **`fast`** | `low`–`medium` | Low-latency, high-throughput tier (`flash_lite` / `flash` or equivalent) | Scripted capture, deterministic harness runners, linting, single-pass prose cleanup (e.g., `human-readable`, `research-journaler`, scripted `engineering-log`). |
| **`standard`** | `medium` | Balanced coding and synthesis tier | Standard multi-step authoring, refactoring, CLI script generation, structured reviews (`discord-webhook-script-writer`). |
| **`deep`** | `high`–`xhigh` | Flagship deep-reasoning tier (`pro` or flagship runtime model) | Multi-step build-and-verify, adversarial critique, high-stakes deliberation, complex invariant satisfaction (`skill-architect`, `competing-hypothesis`, `perspectives`, `cad-floorplan-designer`). |
| **`orchestrator`** | `high` | Planner + executor pairing, or flagship model + subagents / `/swarm` | Multi-stage pipelines with parallel research/audit fan-out and synthesis (`deeply-investigate`, multi-stage `quant-edge-auditor`). |

### Multi-Tier Harness Calibration (Fast vs. Frontier Models)
- Skills targeting `fast` or shared across lightweight model runtimes must lean hardest on **deterministic scripts in `scripts/`**, **concrete output schemas**, and **hard exit criteria** so smaller models never improvise fragile shell pipelines or skip verification.
- Skills targeting `deep` or `orchestrator` should avoid verbose step-by-step reasoning scripts that constrain strong models; invest context budget in **non-obvious invariants, edge-case gotchas, and falsifiable verification gates**.
- **Persona Sensitivity Is Model-Dependent**: Persona reliability drops sharply on persona-insensitive or smaller models (including many local/quantized executors). Treat personas as optional enhancers on `deep` models and enforce core behavior via schemas, invariants, and scripts across all tiers.
- **Final-Synthesizer Leverage ($a_2$ Principle)**: In multi-agent or subagent skills, the final writer/synthesizer disproportionately drives output quality relative to upstream proposers. Invest tight anti-anchoring, invariant, and verification criteria on the final synthesizer seat rather than over-specifying upstream explorer personas.
- **Multi-Agent Scaling Bounds (Aggregation vs. Exploration)**: Private-information aggregation decays exponentially with team size ($P_{\mathrm{coord}}(N) \le \min(1, N q^{N-1})$, $2^{N-1}$ inbox states, $N(N-1)$ broadcast load), while parallel exploration must beat matched-budget solo best-of-$N$ and peaks at small-to-mid $N$ (~2–6) before saturating into negative token efficiency (see Jha et al., 2026, [arXiv:2611.08615](https://arxiv.org/abs/2611.08615)). Keep peer teams small and collapse tightly coupled synthesis to a single orchestrator.
- **Structured Protocol Primitives Over Free-Text Collaboration**: Unbootstrapped free-text *"collaborate and share updates"* prompts fail to beat solo agents. Skills composing with `/swarm` or parallel subagents should specify compact, structured handoff primitives—disjoint branch claims, coverage-verified dead-end reports, and concise push-first updates—rather than verbose collaboration prose.
- **Max-of-Team Outcome Alignment**: Structure multi-agent workflows around the best verified team artifact passing objective checks rather than per-agent consensus voting or competing individual credit (which induces public-goods silence and free-riding when private facts must be shared).
