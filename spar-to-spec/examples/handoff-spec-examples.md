# Worked Examples: Divergence & Sized Handoff Specs

Concrete illustrations showing genuine Phase 1 divergence, a lean Solo Agent handoff spec, and an Orchestrator handoff spec with locked seam contracts for bounded local oMLX or parallel workers.

---

## Example 1: Phase 1 Divergent Expansion (Raw Idea Pitch)

**User pitch:** *"I want an app that tracks all my terminal snippets and lets me recall them fast."*

**Reframed problem:**
You want zero-friction recall of proven shell commands—including their context and parameters—without breaking keyboard flow or memorizing exact flags.

**Default assumptions in the pitch to push against:**
- Recall happens via explicit on-demand *search* ("pull") rather than proactive pattern elimination.
- Snippets are *single standalone commands* rather than stateful sequences.
- Tracking requires a *custom always-running app* rather than existing shell files or history.

**Distinct shapes across typicality:**

1. **Boring / minimal baseline — Shell-native history curation (off-the-shelf)**
   - *Core bet:* Existing fuzzy history search (e.g., `atuin` or `fzf` + tagged comment prefixes `#tag`) solves 90% of recall with zero custom code.
   - *Main trade-off:* Poor parameter templating and no structured notes beyond inline shell comments.

2. **Orthogonal framing — Git-tracked Markdown cookbook + thin CLI picker**
   - *Breaks:* Custom app/daemon assumption (plain versioned Markdown files are the database).
   - *Core bet:* Snippets live as plain, versioned Markdown files with fenced command blocks; a tiny CLI parses them into a fuzzy selector and substitutes placeholders.
   - *Main trade-off:* Manual curation friction is higher than automatic history capture.

3. **Orthogonal framing — Passive shell-hook harvester + local index**
   - *Breaks:* Manual tracking assumption (captures working commands automatically at exit `0`).
   - *Core bet:* A preexec/precmd hook captures commands that exited `0` (plus CWD and git repo), deduplicates them into a local SQLite index, and ranks recall by repo affinity.
   - *Main trade-off:* Requires hook installation and careful secret redaction before writing to disk.

4. **Wildcard (<10% typicality) — Compiler-style "alias synthesis" daemon**
   - *Breaks:* On-demand *search* assumption (pushes synthesized 1-word aliases instead of retrieving past text).
   - *Core bet:* Instead of searching past commands, a periodic pass clusters repeated multi-flag patterns from shell history and proposes 1-word shell functions for your approval—turning recall into muscle memory.
   - *Main trade-off:* Helps frequent workflows strongly, but misses rare "once-a-quarter" recovery commands.

5. **Wildcard (<10% typicality) — Executable README / session-replay cards**
   - *Breaks:* *Single-command* assumption (treats verified multi-step procedures as the unit of recall).
   - *Core bet:* Store short *sequences* of commands alongside expected output regexes so you can both recall and dry-run multi-step runbooks with safety prompts between steps.
   - *Main trade-off:* Overkill for single one-liners; adds schema overhead for step verification.

*Prompt back to user:* Which 2–3 branches spark interest—or would you like to combine the passive harvester with git-tracked templates?

---

## Example 2: Lean Solo Agent Handoff Spec

*Scenario:* User converged on a single-user CLI that validates local Markdown snippet files and substitutes `{{var}}` placeholders before copying to the clipboard. Low surface area, tightly coupled, low ambiguity. **Notice that Seam Contracts & Ownership Boundaries is omitted intentionally.**

```markdown
# Handoff Spec: Clipmark Snippet Runner

## Intent & Outcome
A tiny single-binary/script CLI that reads a folder of human-edited Markdown snippet files, lets the user fuzzy-pick one, fills `{{var}}` placeholders interactively, and copies the rendered command to the clipboard without executing it. This framing won because plain Markdown keeps snippets portable, diffable, and editable in any editor with zero daemon or database overhead.

## Recommended Execution Topology
Solo Agent — Compact single-module CLI with tightly coupled parsing, prompting, and clipboard output that one capable agent can design, implement, and test in a single loop.

## Core Behaviors & User/System Flows
- Reading a snippets directory parses every `*.md` file; each fenced shell block preceded by a Markdown heading becomes one selectable snippet entry with its heading title and body.
- Selecting a snippet extracts distinct `{{name}}` tokens in order of appearance, prompts the user on stdin for each non-empty value, and replaces every matching token verbatim.
- Output copies the rendered command to the system clipboard (falling back to stdout when no clipboard tool exists) and exits `0`.
- Missing directory or malformed YAML/header exits non-zero with a 1-line stderr message identifying the offending path.
- Never executes the rendered shell command automatically.

## Hard Invariants
- Purely local and offline: zero network calls, zero telemetry, zero background daemons.
- Source Markdown files are strictly read-only; the tool never mutates user snippet files.
- Unresolved `{{var}}` tokens never reach the clipboard silently (abort with exit code `1` on empty/cancelled prompt).

## Explicit Non-Goals
- Automatic shell history capture, hook injection, or secret scrubbing.
- Cloud sync, encryption vaults, or GUI/TUI dashboards.
- Multi-step execution or output assertions.

## Rejected Alternatives
- Rejected SQLite-backed daemon in favor of plain Markdown files because users already version Markdown with git and do not need background processes.
- Rejected auto-executing selected commands in favor of clipboard-only output because executing templated commands risks irreversible mistakes from typoed variables.

## Open Degrees of Freedom
- Language/runtime choice matching the target repo's existing toolchain.
- Exact fuzzy-matching library or stdin picker implementation.
- Flag naming beyond a clear `--help` and directory override option.

## Objective Done Criteria
- Running `--help` prints usage and exits `0`.
- Automated tests cover: heading+fence extraction, multi-token `{{var}}` substitution, abort on missing variable, and missing-directory non-zero exit.
- End-to-end run against a sample fixture folder renders the expected command to stdout/clipboard without mutating the fixture files.
```

---

## Example 3: Orchestrator (Planner + Local oMLX Executor) Handoff Spec

*Scenario:* User converged on a local-first note ingestion pipeline with three separable subsystems: (1) file watcher + parser emitting canonical JSON records, (2) SQLite FTS/embedding store with idempotent upserts, and (3) read-only query CLI. Moderate-to-high surface area, clear module seams suitable for a planner delegating bounded tasks to faster or local oMLX models.

```markdown
# Handoff Spec: Local Vault Indexer

## Intent & Outcome
A local ingestion pipeline and read-only search CLI that indexes Markdown notes and PDF text extracts into a rebuildable SQLite store so the user (and local agents) can retrieve passages by keyword or vector similarity without relying on cloud APIs. This framing won because separating ingestion, storage, and querying lets the index be wiped and rebuilt cleanly from immutable source files.

## Recommended Execution Topology
Orchestrator (Planner + Fast/Local Executor) — Three loosely coupled modules (ingester, store, query CLI) share narrow JSON/SQL contracts, allowing a planner to lock schemas once and delegate module implementations and tests to faster or local oMLX models.

## Core Behaviors & User/System Flows
- **Ingest:** Scans a user-configured vault root, skips files whose SHA-256 content hash matches the stored record, chunks changed files into bounded passages with stable chunk IDs, and upserts chunks transactionally.
- **Deletion reconciliation:** Passing a full-scan flag removes indexed records whose source paths no longer exist under the vault root.
- **Query:** Returns ranked passages with source path, heading/page anchor, snippet text, and relevance score in JSON (stdout) or compact human-readable mode; zero results exits `0` with an empty list.
- **Corrupt/unreadable input:** Logs a single warning per skipped file to stderr, records the failure in the summary count, and finishes processing remaining files; exits non-zero only on fatal store or configuration errors.

## Hard Invariants
- Source vault files are strictly read-only; the index database lives outside the vault root (or in an ignored state directory) and is 100% rebuildable from source files.
- Ingestion is idempotent: re-running on an unchanged vault performs zero embedding recomputations and zero duplicate chunk rows.
- Zero external network calls when configured for local-only mode.
- Diagnostic logs go strictly to stderr; machine-readable JSON goes strictly to stdout.

## Explicit Non-Goals
- Real-time OS file-watcher daemon for v1 (explicit CLI batch/incremental scan only).
- Bidirectional editing or writing tags/frontmatter back into source notes.
- Multi-user authentication, web UI, or cloud synchronization.

## Rejected Alternatives
- Rejected always-on background watcher daemon in favor of idempotent CLI scans because hash-gated scans finish quickly on demand without OS sleep/wake race conditions.
- Rejected storing metadata only in sidecar JSON files inside the vault in favor of an external rebuildable SQLite database because sidecars pollute git diffs and complicate atomic updates.

## Seam Contracts & Ownership Boundaries
- **Subsystem 1 — Ingester (owns parsing & chunking only; no DB writes):**
  - Input: vault root path + optional allowlist of extensions (`.md`, `.pdf`).
  - Output record schema (`ChunkRecord`): `{ "doc_path": str, "content_hash": str, "chunk_id": str, "anchor": str, "text": str, "token_est": int }`.
  - Guarantee: `chunk_id` is deterministic from `(doc_path, content_hash, chunk_index)`.
- **Subsystem 2 — Index Store (owns SQLite schema, migrations & transactions; no CLI arg parsing):**
  - Public operations: `get_doc_hash(doc_path) -> str | None`, `replace_doc_chunks(doc_path, content_hash, chunks) -> None`, `prune_missing(present_paths) -> int`, `search(query, mode, limit) -> list[SearchHit]`.
  - `SearchHit` schema: `{ "doc_path": str, "anchor": str, "snippet": str, "score": float, "chunk_id": str }`.
  - Embedding provider is injected behind a pure `embed(texts: list[str]) -> list[list[float]]` callable so tests run deterministically with a stub embedder.
- **Subsystem 3 — Query & Scan CLI (owns argument parsing, stdout/stderr formatting & exit codes; no raw SQL):**
  - Commands: `scan --vault <dir> --db <path> [--prune]`, `search --db <path> --query <text> [--mode fts|hybrid] [--json]`, both supporting `--help`.
- **Multi-Agent Coordination Rules (when executed in parallel):**
  - *Disjoint Partition Ownership:* Assign Subsystem 1, Subsystem 2, and Subsystem 3 to separate workers up front—no worker touches another subsystem's files or duplicates the first-listed module.
  - *Coverage-Scoped Dead-End Reporting:* Any worker declaring *"no PDF extractor available"* or *"no callers found"* must list exact commands/paths inspected and unchecked areas before peers drop a fallback path.
  - *Max-of-Team Verified Outcome:* Integration passes when the combined artifact clears the Objective Done Criteria tests below—workers do not redundantly re-implement or vote on each other's modules.

## Open Degrees of Freedom
- Specific chunk size and overlap heuristics within bounded token limits.
- Choice of PDF text extractor available in the target environment.
- SQLite FTS5 tokenizer settings and RRF/weighting formula for hybrid ranking.

## Objective Done Criteria
- Unit tests verify deterministic `chunk_id` generation, idempotent re-scan (0 duplicate rows, 0 re-embeds on unchanged files), deletion pruning, and corrupt-file skip reporting.
- End-to-end integration test scans a mixed `.md` + `.pdf` fixture vault with a deterministic stub embedder, queries in both `fts` and `hybrid` modes, validates stdout JSON strictly matches `SearchHit[]`, and confirms zero stderr noise on clean input.
- Re-deleting the SQLite DB and re-running `scan` reproduces identical search hits and chunk counts.
```
