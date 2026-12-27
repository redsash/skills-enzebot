# Changelog

All notable changes to `skills-enzebot` are documented in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [2026-12-27] — Engineering Log Hardening & Multi-Machine Rule Sync

Hardened `engineering-log`'s closed self-learning loop (`agy-start` → `agy-stop` → `distill` → `sync-rules`), aligned all subcommands with `skill-architect`'s `--help`-first contract, and prevented unsynced machines from clobbering each other's committed repo guardrails.

### Added
- **Multi-machine rule preservation (`sync-rules`)**: Preserves bullets in auto-managed rule files whose `source` entry ID is absent from the local store unless `--prune-unknown-sources` is explicitly passed.
- **End-to-end `trigger: glob` graduation**: Graduates `rule_candidates[].globs` into normalized comma-separated Antigravity `trigger: glob` files (`engineering-log-glob-*.md` / `engineering-log-global-glob-*.md`) with `--max-rules` (default `25`), `22,000`-byte cap, overflow accounting, stale file pruning, and `agy-start` deduplication.
- **Session HEAD tracking & git snapshot isolation**: `agy-start` records initial `HEAD` in `state/session_heads.json`; `agy-stop`, `artifact-bookmark`, and `session-end` freeze `git_snapshot` so nightly `distill` never contaminates entries with next-morning repo state.
- **On-demand `distill --id` & richer evidence**: Added repeatable `--id <CONV_ID>` (defaulting `--min-age-minutes` to `0`), mutual `[AGY_CONVERSATIONS_DIGEST]` skip guard, ephemeral `agy -p` cleanup via `agy conversations clean --yes`, `transcript_full.jsonl` upgrades with tool/file summaries, existing guardrail deduplication context, and optional `agy-conversations` `store.json` annotation enrichment.
- **Evals & regression tests**: Added eval #6 in `engineering-log/evals/evals.json` and 5 regression tests in `tests/test_repo.py` (including foreign-source preservation).

### Changed
- **`engineering-log/scripts/eng_log.py`**: Fixed `distill` `"processed"` count for multiple `append_only` stubs and added `Examples:` epilogs to `init`, `rebuild-index`, `validate`, and `hook`.
- **`engineering-log/SKILL.md`, `references/schema.md`, `references/harness-hooks.md`**: Documented `session_heads.json`, `trigger: glob` rules, `--max-rules`, `--prune-unknown-sources`, `--id`, ephemeral cleanup, and `store.json` enrichment.

---

## [2026-12-27] — Research-Driven Skill Improvements (`arXiv:2612.11008v1`)

Applied empirical multi-agent persona, anti-anchoring, and adaptive sequential-evaluation findings from **Makino & Sakai (Toyota Central R&D Labs., Dec 2026)**, *Optimizing LLM Personas for the Two-Agent Divergent Association Task* ([HTML](https://arxiv.org/html/2612.11008v1) | [Abstract](https://arxiv.org/abs/2612.11008)).

Full technical analysis, experimental tables, caveats, and the 12-skill matrix live in [docs/research/2026-12-27-arxiv-2612-11008-persona-optimization.md](./docs/research/2026-12-27-arxiv-2612-11008-persona-optimization.md).

### Summary of Paper Findings & Caveats

1. **Final-Synthesizer Dominance ($a_2 \gg a_1$):** Searching all 1,024 binary Big Five persona pairs in a two-round 2-agent DAT ($a_1 \rightarrow a_2 \rightarrow a_1 \rightarrow a_2$, Gemma 4 26B A4B, 905 blocks / 101,231 runs) yielded 18 $\varepsilon$-best survivors (`82.58–83.54`). In **17/18** survivors, $a_2$ converged to `+ - + - +` (`E+ A- C+ N- O+`) while $a_1$ spanned 17 strings; unpruned 17-block main effects were `O: +2.32, A: -1.36, C: +1.26, E: +0.54, N: -0.07` for $a_2$ vs. $|\Delta| \le 0.42$ for all $a_1$ traits.
2. **Antagonism (`A-`) as Anti-Anchoring:** Under `A-`, max cosine similarity to prior-turn words fell from `0.420` (`A+`) to `0.405` ($d = 0.279$), correlating negatively with DAT score ($r = -0.331$). `O+` widens generation, `A-` breaks conversational sycophancy, and `C+` preserves task constraints.
3. **Interactive Foil Lift (`+7.27` pts):** `+ - + - +` scored `75.33` cold on Turn 1 vs. `82.60` on Turn 4 after prior turns (544 obs each).
4. **Model-Dependent Persona Sensitivity (RQ2):** Survivors transferred significantly only to persona-sensitive models—**Qwen3.6-35B-A3B** (`AUC=0.866`, $p<0.0001$, Rel `0.53`) and **Claude Opus 5** (`AUC=0.760`, $p<0.0001$, Rel `0.92`)—and showed no significant lift on GPT-5.6 Luna (`0.546`, Rel `0.32`), Llama 3.1 8B (`0.514`, Rel `0.09`), or Mistral Small 3.2 24B Inst. (`0.503`, Rel `0.16`).
5. **Key Caveats:** DAT measures lexical distance only (no truth/feasibility proxy); experiments used homogeneous models with thinking off and no blank-persona or single-agent 4-turn self-iteration control.

### Complete 12-Skill Evaluation Summary

- **Tier 1 — Upgraded (3):** `perspectives` (strongest structural fit), `spar-to-spec` (divergence + local oMLX sizing), `skill-architect` (eval methodology, persona fragility, and $a_2$ calibration across references).
- **Tier 2 — Upgraded (3):** `competing-hypothesis` (Step 1 anti-anchoring outside user fault boundary), `strategic-thinking-5d` (fresh 2D lateral domains + non-agreeable L3 synthesis), `quant-edge-auditor` (sequential confidence-sequence racing reference for live prospective testing).
- **Tier 3 — Deliberately Unchanged (6):** `human-readable` (validated by RQ2: rules/tables over personas), `deeply-investigate` (already implements $a_2$-dominance with anti-echo gotchas), plus deterministic authoring/logging harnesses `cad-floorplan-designer`, `discord-webhook-script-writer`, `engineering-log`, and `research-journaler`.

### Added
- [`docs/research/2026-12-27-arxiv-2612-11008-persona-optimization.md`](./docs/research/2026-12-27-arxiv-2612-11008-persona-optimization.md) — Full paper analysis, survivor and RQ2 tables, caveats, and 12-skill audit matrix.
- `CHANGELOG.md` — Repository changelog seeded with the `arXiv:2612.11008v1` evaluation and recent milestones.
- `skill-architect/evals/evals.json` — Added eval #4 auditing persona fragility, final-synthesizer structural invariants, multi-run reliability, and cross-model transfer.

### Changed
- **`perspectives`**:
  - [`perspectives/SKILL.md`](./perspectives/SKILL.md) — Required every Step 3 rebuttal to reject a named premise from the immediately preceding speaker; added optional lean 2-agent asymmetric loop escalation; defined explicit Step 4 Synthesizer's Posture (`O+ / A- / C+` analogy) forbidding diplomatic averaging; added *Neutral Synthesizer Relapse* and *Persona-Insensitive Models* gotchas.
  - [`perspectives/examples/architecture-debate-example.md`](./perspectives/examples/architecture-debate-example.md) — Rewrote rebuttals to reject named premises and added Elena's closing pushback on migration locks, preserving an explicit unresolved risk in synthesis.
  - [`perspectives/evals/evals.json`](./perspectives/evals/evals.json) — Updated assertions for premise rejection, non-averaged synthesis, and unresolved trade-offs.
- **`spar-to-spec`**:
  - [`spar-to-spec/SKILL.md`](./spar-to-spec/SKILL.md) — Added Phase 1 anti-anchoring step listing 2–3 default pitch assumptions that orthogonal/wildcard branches must negate; kept soft implementation constraints light while enforcing strict problem-fit discipline (`O+ / C+`); warned against persona-driven worker delegation on smaller/local oMLX models in Phase 3 and Gotchas.
  - [`spar-to-spec/examples/handoff-spec-examples.md`](./spar-to-spec/examples/handoff-spec-examples.md) — Added pitch default assumptions list and per-option *Breaks:* annotations in Example 1.
  - [`spar-to-spec/evals/evals.json`](./spar-to-spec/evals/evals.json) — Added assertions covering pitch assumption negation with problem fit (eval #1) and contract-driven rather than persona-driven oMLX delegation (eval #3).
- **`skill-architect`**:
  - [`skill-architect/references/eval-methodology.md`](./skill-architect/references/eval-methodology.md) — Added Section 6 covering signal-vs-noise variance decomposition (Signal SD & Reliability), cross-model transfer for `lens`/persona skills, and adaptive best-arm racing with unpruned main-effect estimation.
  - [`skill-architect/references/description-optimization.md`](./skill-architect/references/description-optimization.md) — Added *Adaptive Candidate Pruning* step inside the Optimization Loop.
  - [`skill-architect/references/best-practices.md`](./skill-architect/references/best-practices.md) — Contrasted roleplay persona adjectives against structural anti-anchoring/invariants and added a *Persona Fragility* callout.
  - [`skill-architect/references/harness-layering.md`](./skill-architect/references/harness-layering.md) — Added *Persona Sensitivity Is Model-Dependent* and *Final-Synthesizer Leverage ($a_2$ Principle)* under Multi-Tier Harness Calibration.
  - [`skill-architect/SKILL.md`](./skill-architect/SKILL.md) — Updated `eval-methodology.md` quick-reference summary and Workflow 4 quality-evals guidance.
- **`competing-hypothesis`**:
  - [`competing-hypothesis/SKILL.md`](./competing-hypothesis/SKILL.md) — Added Step 1 *Anti-Anchoring Rule* (1–2 hypotheses negating user-implied fault boundary) and *The Initial-Framing Anchor* gotcha.
  - [`competing-hypothesis/evals/evals.json`](./competing-hypothesis/evals/evals.json) — Updated eval #1 assertion to verify non-obvious anti-anchoring hypotheses.
- **`strategic-thinking-5d`**:
  - [`strategic-thinking-5d/SKILL.md`](./strategic-thinking-5d/SKILL.md) — Discouraged recycling textbook prompt examples in Step 2 *Lateral Collisions*; clarified Step 3 *Level 3 (Synthesist)* and *Premature Dogma Defense* to preserve L2's sharpest hard constraint instead of diplomatic compromise.
  - [`strategic-thinking-5d/evals/evals.json`](./strategic-thinking-5d/evals/evals.json) — Updated eval #2 assertion to verify L3 preserves L2's core contrarian constraint.
- **`quant-edge-auditor`**:
  - [`quant-edge-auditor/references/multiple_testing_limits.md`](./quant-edge-auditor/references/multiple_testing_limits.md) — Added Section 4 (*Sequential & Adaptive Testing: Confidence Sequences & Best-Arm Racing*) covering anytime-valid boundaries, kurtosis-calibrated $\sigma$, and unpruned initial-block main effects for live prospective testing.
  - [`quant-edge-auditor/SKILL.md`](./quant-edge-auditor/SKILL.md) — Updated reference link label to include Sequential Racing.
- **Repository Docs**:
  - [`README.md`](./README.md) — Added *Changelog & Research Notes* section linking to `CHANGELOG.md` and the `arXiv:2612.11008v1` dossier.

---

## Earlier Milestones

- **`66eb72b` — `feat(spar-to-spec)`:** Added `spar-to-spec` skill, worked handoff examples, and evals.
- **`133b641` — `feat(engineering-log)`:** Added adaptive recall, passive `Stop` capture, nightly `distill`, rule graduation, and Discord alerts.
- **`bf689d0` — `feat(install)`:** Added `install-local-links.sh` to symlink local skills globally.
- **`d7d5977` — `fix(security)`:** Remediated Snyk / Agent Trust Hub / Socket findings and adopted runtime model resolution.
- **`1e6b16b` — `test(ci)`:** Added persisted stdlib regression test suite (`tests/test_repo.py`) and GitHub Actions CI workflow enforcing strict 0-error/0-warning validation.
