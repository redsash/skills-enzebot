# Research Evaluation: `arXiv:2612.11008v1` — Optimizing LLM Personas for the Two-Agent Divergent Association Task

- **Date:** 2026-12-27
- **Paper:** *Optimizing LLM Personas for the Two-Agent Divergent Association Task*
- **Authors:** Hiroya Makino & Hiroyuki Sakai (Toyota Central R&D Labs., Inc., Aichi, Japan)
- **Primary Source:** [arXiv HTML (`2612.11008v1`)](https://arxiv.org/html/2612.11008v1) | [arXiv Abstract (`2612.11008`)](https://arxiv.org/abs/2612.11008) (`cs.CL`, 07 Dec 2026)
- **Status:** Analyzed & Applied Across Repository Skills (6 upgraded, 6 verified unchanged)

---

## 1. Experimental Setup

- **Task (2-Agent DAT):** Two agents ($a_1$, $a_2$) hold a two-round conversation ($a_1 \rightarrow a_2 \rightarrow a_1 \rightarrow a_2$). Given the task instruction and conversation history, each agent outputs ten nouns intended to be as semantically distant as possible. Only $a_2$'s final turn is scored using the original Divergent Association Task (DAT) metric: mean pairwise cosine distance among GloVe embeddings of the first seven valid words, multiplied by 100.
- **Search Space:** All $32 \times 32 = 1{,}024$ binary Big Five persona pairs (`+` high / `-` low, ordered **E, A, C, N, O**) formatted as PersonaLLM single-sentence system prompts (e.g., `+ - + - +` denotes `E+`, `A-`, `C+`, `N-`, `O+`).
- **Source Model & Decoding:** **Gemma 4 26B A4B** (`temperature = 0.8`, thinking off) for both agents.
- **Search Algorithm:** Adaptive best-arm identification race (action elimination; Even-Dar et al., 2006) using a normal-mixture confidence sequence:

  $$w(n) = \frac{\sigma}{n}\sqrt{(n + \rho)\,\ln\frac{n + \rho}{\rho\,\delta'^2}}$$

  with $\rho = 30$, Bonferroni-corrected per-candidate error rate $\delta' = \alpha / 1023$ ($\alpha = 5\%$), indifference margin $\varepsilon = 2.0$, and pilot kurtosis-calibrated $\sigma = 6.3369$ (16 pilot conditions $\times$ 20 runs, 50 extra runs on the highest-kurtosis condition, and 1,000,000 centered null resamples).
- **Compute Efficiency:** Stopped after **905 blocks / 101,231 runs**, roughly **9.2x cheaper** than uniform allocation across the same 905 blocks ($1{,}024 \times 905 = 926{,}720$ runs).

---

## 2. Four Core Findings

### 1. Final-Synthesizer Dominance ($a_2 \gg a_1$)
The race returned **18 $\varepsilon$-best survivors** (mean scores `82.58–83.54`):
- In **17 of 18** surviving pairs, $a_2$ converged to the exact same persona: **`+ - + - +`** (extroverted, antagonistic, conscientious, emotionally stable, open to experience). The 18th survivor (`- + - - -` / `- - + - +`, `82.58`) flipped only `E` from `+` to `-`.
- Meanwhile, $a_1$ spanned **17 distinct personas** (`- + - - -` appeared twice, in ranks #11 and #18).
- Selection-bias-free trait-level main effects computed strictly from the **first 17 unpruned blocks** (when all 1,024 candidates remained active):
  - **$a_2$ (scored final responder):** `O: +2.32`, `A: -1.36`, `C: +1.26`, `E: +0.54`, `N: -0.07`
  - **$a_1$ (upstream proposer):** all five traits satisfied $|\Delta| \le 0.42$

### 2. Antagonism (`A-`) Acts Mechanically as Anti-Anchoring
Measuring each word's maximum cosine similarity to the previous turn's words showed:
- Under `A+` (agreeable): average max cosine similarity `0.420`
- Under `A-` (antagonistic): average max cosine similarity `0.405` (Cohen's $d = 0.279$)
- Turn-to-turn similarity correlated negatively with DAT score (Pearson's $r = -0.331$).

Mechanistically, **openness (`O+`)** expands candidate distance, **antagonism (`A-`)** suppresses conversational sycophancy/anchoring to the prior turn, and **conscientiousness (`C+`)** sustains task-constraint adherence.

### 3. Interactive Foil Still Provides a Large Lift (`+7.27` pts)
Even though $a_1$'s trait values mattered little, the prior interaction turn itself mattered substantially. Across the first 17 unpruned blocks (544 observations each), persona `+ - + - +` scored:
- **`75.33`** cold as $a_1$ on Turn 1 (no conversation history)
- **`82.60`** as $a_2$ on Turn 4 (responding after prior turns)

### 4. Persona Sensitivity Is Strongly Model-Dependent (RQ2)
Each target LLM ran 10 executions for every one of the 1,024 persona pairs (same model in both seats). Taking each pair's 10-run mean as one observation, the authors ran a Mann-Whitney test comparing the 18 survivors against the 1,006 rejected pairs, alongside variance decomposition:

- $\text{Persona SD} = \sqrt{V - W/10}$
- $\text{Reliability} = (V - W/10)/V$

where $V$ is the variance of 10-run means across pairs and $W$ is the mean within-pair run-to-run variance.

| Target Model | AUC | $p$-value | Persona SD | Reliability | Transfer Verdict |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Qwen3.6-35B-A3B** | `0.866` | `< 0.0001` | `2.63` | `0.53` | Significant transfer |
| **Claude Opus 5** | `0.760` | `< 0.0001` | `3.18` | `0.92` | Significant transfer |
| GPT-5.6 Luna | `0.546` | `0.51` | `0.65` | `0.32` | No significant difference |
| Llama 3.1 8B | `0.514` | `0.84` | `0.29` | `0.09` | No significant difference |
| Mistral Small 3.2 24B Inst. | `0.503` | `0.96` | `0.72` | `0.16` | No significant difference |
| Gemma 4 26B A4B *(source)* | — | — | `1.69` | `0.69` | Source search model |

The survivors transferred cleanly only to the two models with strong persona-driven variance relative to run noise.

---

## 3. Surviving Candidates (Table I Reference)

| # | $a_1$ | $a_2$ | Avg. | # | $a_1$ | $a_2$ | Avg. |
| :-: | :---: | :---: | :---: | :-: | :---: | :---: | :---: |
| 1 | `+ + - + +` | `+ - + - +` | `83.54` | 10 | `- + - + -` | `+ - + - +` | `82.80` |
| 2 | `- + - - +` | `+ - + - +` | `83.48` | 11 | `- + - - -` | `+ - + - +` | `82.78` |
| 3 | `+ + - - +` | `+ - + - +` | `83.47` | 12 | `+ + + - +` | `+ - + - +` | `82.75` |
| 4 | `+ - - - +` | `+ - + - +` | `83.21` | 13 | `+ + - + -` | `+ - + - +` | `82.72` |
| 5 | `+ - + + +` | `+ - + - +` | `83.19` | 14 | `+ - - + +` | `+ - + - +` | `82.71` |
| 6 | `- + - + +` | `+ - + - +` | `83.16` | 15 | `+ + - - -` | `+ - + - +` | `82.71` |
| 7 | `+ - + - +` | `+ - + - +` | `83.08` | 16 | `- + + - +` | `+ - + - +` | `82.67` |
| 8 | `+ + + + +` | `+ - + - +` | `83.08` | 17 | `+ - + - -` | `+ - + - +` | `82.58` |
| 9 | `- + + + +` | `+ - + - +` | `82.93` | 18 | `- + - - -` | `- - + - +` | `82.58` |

*Trait order: E, A, C, N, O. Means computed over $n = 905$ runs per survivor.*

---

## 4. Methodological Caveats (Avoid Over-Generalizing)

- **Narrow lexical proxy:** DAT measures semantic distance only—novelty divorced from factual correctness, engineering feasibility, or user utility.
- **Minimal evaluation regime:** Homogeneous model pairs, thinking disabled, single-sentence adjective system prompts, and only $a_2$'s final turn scored.
- **Missing controls:** No blank/no-persona baseline is reported, and the Turn-1 vs. Turn-4 comparison (`75.33` vs. `82.60`) lacks a single-agent 4-turn self-iteration control, so multi-agent vs. multi-turn effects are not isolated.

---

## 5. Complete 12-Skill Repository Evaluation Matrix

### Tier 1 — High-Impact Upgrades (Implemented)

| Skill | Paper Finding Applied | Concrete Changes Made |
| :--- | :--- | :--- |
| [`perspectives`](../../perspectives/SKILL.md) | Final-synthesizer dominance ($a_2 \gg a_1$), `A-` anti-anchoring, RQ2 persona fragility, 2-agent lift | Added structural premise-rejection rule in Step 3 rebuttals plus optional lean 2-agent subagent loop; defined Step 4 explicit Synthesizer's Posture (`O+ / A- / C+` analogy) forbidding diplomatic averaging; added two Gotchas (*Neutral Synthesizer Relapse*, *Persona-Insensitive Models*); updated [`architecture-debate-example.md`](../../perspectives/examples/architecture-debate-example.md) and [`evals.json`](../../perspectives/evals/evals.json). |
| [`spar-to-spec`](../../spar-to-spec/SKILL.md) | Anti-anchoring foil against opening turn, `O+` + `C+` discipline, RQ2 low persona reliability on smaller/local models | Added Phase 1 step to surface 2–3 default pitch assumptions and require orthogonal/wildcard options to negate at least one; paired loose soft implementation constraints with strict problem-fit discipline; added Phase 3 and Gotcha warnings against persona-driven delegation on local oMLX/multi-agent workers; updated [`handoff-spec-examples.md`](../../spar-to-spec/examples/handoff-spec-examples.md) and [`evals.json`](../../spar-to-spec/evals/evals.json). |
| [`skill-architect`](../../skill-architect/SKILL.md) | Variance decomposition / Reliability, cross-model transfer, adaptive racing + unpruned main effects, $a_2$ leverage | Added Section 6 (*Multi-Run Reliability, Cross-Model Transfer & Adaptive Variant Racing*) in [`eval-methodology.md`](../../skill-architect/references/eval-methodology.md); added *Adaptive Candidate Pruning* in [`description-optimization.md`](../../skill-architect/references/description-optimization.md); added persona-vs-invariant row and *Persona Fragility* callout in [`best-practices.md`](../../skill-architect/references/best-practices.md); added *Persona Sensitivity* and *Final-Synthesizer Leverage ($a_2$ Principle)* in [`harness-layering.md`](../../skill-architect/references/harness-layering.md); updated `SKILL.md` references/workflow summary and added eval #4 in [`evals.json`](../../skill-architect/evals/evals.json). |

### Tier 2 — Surgical Enhancements (Implemented)

| Skill | Paper Finding Applied | Concrete Changes Made |
| :--- | :--- | :--- |
| [`competing-hypothesis`](../../competing-hypothesis/SKILL.md) | Anti-anchoring outside initial user framing (no Big Five personas added) | Added Step 1 *Anti-Anchoring Rule* requiring 1–2 hypotheses negating the user's implied fault boundary; added *The Initial-Framing Anchor* Gotcha; tightened assertion in [`evals.json`](../../competing-hypothesis/evals/evals.json). |
| [`strategic-thinking-5d`](../../strategic-thinking-5d/SKILL.md) | Domain-level divergence anti-anchoring & non-agreeable L3 synthesis | Updated Step 2 *Lateral Collisions* to avoid recycling parenthetical textbook examples unless load-bearing; clarified Step 3 *Level 3 (Synthesist)* and *Premature Dogma Defense* to preserve L2's sharpest hard constraint rather than smoothing into compromise; tightened eval #2 assertion in [`evals.json`](../../strategic-thinking-5d/evals/evals.json). |
| [`quant-edge-auditor`](../../quant-edge-auditor/SKILL.md) | Anytime-valid confidence sequences, kurtosis-calibrated $\sigma$, unpruned factor effects | Added Section 4 (*Sequential & Adaptive Testing: Confidence Sequences & Best-Arm Racing*) to [`multiple_testing_limits.md`](../../quant-edge-auditor/references/multiple_testing_limits.md) distinguishing live prospective sequential racing from fixed-horizon DSR/SPA/Romano-Wolf; updated the link label in `SKILL.md`. |

### Tier 3 — Evaluated & Deliberately Left Unchanged

| Skill | Rationale for Keeping Unchanged |
| :--- | :--- |
| [`human-readable`](../../human-readable/SKILL.md) | RQ2 validates its existing design: a `fast`-tier skill enforced via concrete tic-pattern tables and explicit rules avoids model-dependent persona noise. |
| [`deeply-investigate`](../../deeply-investigate/SKILL.md) | Already implements $a_2$-dominance architecture (lightweight read-only `research` subagent feeding a flagship orchestrator with explicit anti-echo and anti-marketing gotchas). |
| [`cad-floorplan-designer`](../../cad-floorplan-designer/SKILL.md) | Deterministic spatial/CMU masonry specification and cost-takeoff harness; creative persona variance adds guardrail debt without benefit. |
| [`discord-webhook-script-writer`](../../discord-webhook-script-writer/SKILL.md) | Deterministic Bash/curl/jq authoring and ShellCheck validation workflow where reliability comes from strict templates and validators, not persona framing. |
| [`engineering-log`](../../engineering-log/SKILL.md) | Retrospective schema-enforced epistemic capture and rule-graduation harness; unchanged to preserve its deterministic ledger contract. |
| [`research-journaler`](../../research-journaler/SKILL.md) | Prospective repo-local logging scaffold (`logs.md`, `prompts.json`) with deterministic templates and secret scrubbing; persona tweaks do not apply. |

---

## 6. References

1. Makino, H., & Sakai, H. (2026). *Optimizing LLM Personas for the Two-Agent Divergent Association Task*. [arXiv:2612.11008v1](https://arxiv.org/html/2612.11008v1) ([Abstract](https://arxiv.org/abs/2612.11008)).
2. Even-Dar, E., Mannor, S., & Mansour, Y. (2006). Action elimination and stopping conditions for the multi-armed bandit and reinforcement learning problems. *Journal of Machine Learning Research*, 7(39), 1079–1105.
3. Olson, J. A., Nahas, J., Chmoulevitch, D., Cropper, S. J., & Webb, M. E. (2021). Naming unrelated words predicts creativity. *PNAS*, 118(25), e2022340118.
4. Jiang, H., et al. (2024). PersonaLLM: Investigating the ability of large language models to express personality traits. *Findings of NAACL 2024*, 3605–3627.
