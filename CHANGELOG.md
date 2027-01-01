# Changelog

All notable changes to `skills-enzebot` are documented in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [2027-01-01] — Security Hardening vs. Snyk Audit (E004 / W011 / W013)

Defense-in-depth follow-ups to the `d7d5977` remediation, driven by the skills.sh Snyk audit page (audited 2026-12-19 against a stale pre-fix snapshot). **E004 (CRITICAL, source-concealment wording)** was already resolved in `d7d5977` — the repo needs a skills.sh republish + re-audit to clear the badge. This entry adds script-level hardening for the two MEDIUM findings.

### Added
- `engineering-log/scripts/eng_log.py` — `_sanitize_untrusted_text()`, `_sanitize_untrusted_path()`, `_sanitize_untrusted_multiline()`, and `_sanitize_untrusted_value()` helpers (ANSI CSI/OSC escape sequence, C0/C1 control-character, Unicode bidi/tag control stripping, whitespace normalization, and length caps) applied to harvested repo/branch names, commit subjects, changed-file paths, `sem`/`inspect` fields, and `distill` raw `git log` evidence in `harvest_git_info()`, `harvest_code_semantics()`, `_build_git_context_from_stub()`, and `_compile_distill_evidence()` (W011).
- Harvested blocks now carry provenance markers: `git.provenance == "untrusted-git-metadata"` and `code_semantics.{sem,inspect}.provenance == "untrusted-code-semantics"`, so downstream agents can distinguish third-party metadata from agent-authored content (W011).
- `sync-rules` output field `global_home_writes` listing every managed rule file actually created, updated, or pruned under resolved `$HOME` (`dry_run=False`) (W013).
- `tests/test_repo.py` — `TestSecurityHardening`: concealment-lint variant and `references/` coverage, untrusted-git-metadata/distill/`inspect` sanitization + provenance assertions against ANSI CSI/bidi/tag payloads, and `HOME`-isolated `sync-rules` tests covering the missing-dir skip gate as well as `--dry-run`, create, and prune tracking in `global_home_writes`.

### Changed
- **`engineering-log`**: `sync-rules` (and `distill --sync-rules`) now sync global (`~/.gemini/config/rules`) guardrails **only when that directory already exists**; a fresh global config tree requires the explicit `--global-rules-dir DIR` opt-in. Skips are reported as `skipped_global_dir_missing` file actions (W013).
- **`skill-architect`**: Extended `CONCEALMENT_PHRASE_RE` in `scripts/validate_skill.py` to catch concealment variants beyond the original "black box" phrasing ("instead of/without reading|inspecting|examining source", "do not|never read|inspect|examine source|script", "treat … as opaque") across `SKILL.md`, `references/*.md`, and `examples/*.md` so E004-class regressions stay CI-blocked.
- **`engineering-log` docs**: `SKILL.md` (Untrusted Input gotcha now documents script-level sanitization + provenance; sync-rules mode documents the global-dir gate and `global_home_writes`), `references/harness-hooks.md` (nightly distillation section documents the global gate).

---

## [2026-12-28] — Research-Driven Skill Improvements (`arXiv:2611.08615v2`)

Applied empirical multi-agent coordination, scaling, failure-mode, and matched-budget evaluation findings from **Jha et al. (UW / Ai2, Dec 2026)**, *$s^3$: Simple Scaling of Swarms via Cooperative Multi-agent RL* ([HTML](https://arxiv.org/html/2611.08615v2) | [Abstract](https://arxiv.org/abs/2611.08615)).

Full technical analysis, scaling tables, Appendix K trace findings, caveats, the 12-skill audit matrix, and the Gate 0 new-skill verdict live in [docs/research/2026-12-28-arxiv-2611-08615-s3-swarm-rl.md](./docs/research/2026-12-28-arxiv-2611-08615-s3-swarm-rl.md).

### Summary of Paper Findings & Caveats

1. **Two Scaling Regimes & Matched-Budget Bar:** Private-information aggregation decays exponentially with team size ($P_{\mathrm{coord}}(N) \le \min(1, N q^{N-1})$, $2^{N-1}$ inbox states, $N(N-1)$ deliveries), while parallel exploration must beat matched-budget solo best-of-$N$. At $N=4$, `s3` solves `93.2%` of aggregation problems vs. `34.9%` (`online SFT`) and `12.5%` (`individual reward`) and generalizes through $N=12$ (`>20–25×` at $N=8$). In exploration, `s3` (`89.6%`) cuts overlap nearly in half vs. `no communication` (`70.3%`, `+19.3 pp`), trails solo at $N=1$ (`-8.3 pp`), beats solo significantly post-Bonferroni at $N=6$ (`+7.29 pp`, `d_z=1.71`), and loses token efficiency at $N \ge 8$ (`-0.60` to `-0.78`).
2. **Push-First & Interruption Paralysis:** Under `s3`, read-before-send falls `20% → 0.4%` (`-7.6 pp` correlation with success); verbose first thoughts interrupted by notifications never send in `37–42%` of cases (`54%` under individual reward).
3. **Duplicate Claims & False Exhausted-Branch Poisoning:** Identical agents share ordering bias (`99.9%` Door #1); duplicate branch claims are the #1 negative predictor (`-10.4 pp`/SD). Exhausted reports at 100% coverage are `0%` false, whereas ≤50%-coverage reports are `13%` false (`65%` still claiming full inspection), appearing in `32%` of failed `s3` teams (`89% → 61%` drop).
4. **Public-Goods Silence, Post-Collection Errors & Contrastive Learning:** Individual reward causes silence in aggregation (`74%` of failures); `83%` of mature `s3` aggregation failures happen *after* full collection; literal prompt example `"forty-two"` caused `25%` of misstated values; contrastive team-relative RL (`93.2%`) crushes `online SFT` imitation (`34.9%`).
5. **Key Caveats:** Small models (`Qwen3-0.6B`/`1.7B`) on synthetic tasks, single training run per condition, Bonferroni caveat on $N=4$ exploration vs. solo (`+9.38 pp`, n.s. post-Bonf.), and weight RL vs. frozen-model context rot—only structural topology, protocol primitives, failure guards, and evaluation baselines transfer cleanly.

### Complete 12-Skill Evaluation Summary & Gate 0 Verdict

- **Tier 1 — Upgraded (3):** `spar-to-spec` (information topology sizing + multi-agent seam invariants), `skill-architect` (scaling bounds, structured protocols, example-value contamination, matched-budget solo best-of-$N$, contrastive trace extraction), `deeply-investigate` (disjoint parallel subagent partitioning, coverage-provenance on negative claims, synthesis reconciliation).
- **Tier 2 — Upgraded (3):** `competing-hypothesis` (coverage provenance on elimination claims / false exhausted-branch gotcha), `engineering-log` (`duplicate-work` + `handoff-loss` failure modes + contrastive `rule_candidates` distill guidance), `perspectives` (push-before-read escalation + max-of-team vs. panel-consensus phrasing).
- **Tier 3 — Deliberately Unchanged (6):** `quant-edge-auditor`, `strategic-thinking-5d`, `research-journaler`, `human-readable`, `cad-floorplan-designer`, `discord-webhook-script-writer`.
- **Gate 0 New-Skill Verdict:** No new skill added. Generic `swarm-coordinator` fails Gate 0 (native `/swarm`, `/teamwork`, `run_workflow` own orchestration); conditional future `swarm-telemetry-auditor` is deferred per Rule of Three.

### Added
- [`docs/research/2026-12-28-arxiv-2611-08615-s3-swarm-rl.md`](./docs/research/2026-12-28-arxiv-2611-08615-s3-swarm-rl.md) — Full `arXiv:2611.08615v2` dossier, scaling and Appendix K tables, caveats, 12-skill matrix, and Gate 0 verdict.
- `spar-to-spec/evals/evals.json` (eval #4), `skill-architect/evals/evals.json` (eval #5), `engineering-log/evals/evals.json` (eval #7).
- `tests/test_repo.py` — `test_multi_agent_failure_modes_and_contrastive_distill_prompt`.

### Changed
- **`spar-to-spec`**: Updated `SKILL.md` (Phase 3 Information Topology & Scaling Check, Phase 4 & Output Contract Multi-Agent anti-failure invariants, *Do not over-swarm* Gotcha) and `examples/handoff-spec-examples.md` (Example 3 Multi-Agent Coordination Rules).
- **`skill-architect`**: Updated `references/harness-layering.md`, `references/eval-methodology.md`, `references/best-practices.md`, and `SKILL.md`.
- **`deeply-investigate`**: Updated `SKILL.md` (disjoint partitioning, coverage provenance, reconciliation check, false dead-end gotcha), `examples/dossier-template.md`, and `evals/evals.json`.
- **`competing-hypothesis`**: Updated `SKILL.md` (coverage provenance on elimination claims and tightened Absence-of-Evidence gotcha) and `evals/evals.json`.
- **`engineering-log`**: Added `"duplicate-work"` and `"handoff-loss"` to `AGENT_FAILURE_MODES` and contrastive `rule_candidates` guidance in `scripts/eng_log.py` (`cmd_distill`), `references/schema.md`, and `SKILL.md`.
- **`perspectives`**: Added push-before-read guidance to Step 3 *Lean 2-Agent Escalation* and clarified max-of-team vs. panel-consensus phrasing in Step 4 of `SKILL.md`.
- **`README.md`**: Linked the `arXiv:2611.08615v2` research dossier under *Changelog & Research Notes*.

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
