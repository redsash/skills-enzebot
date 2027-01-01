# Harness Hooks, Exit Prompts & Optional CLI Enhancers

Configure automatic recall, zero-token save nudges, unlogged session bookmarking on exit, and optional semantic code tools.

> [!IMPORTANT]
> All `hooks.json`, `settings.json`, `crontab`, Discord env file, and shell wrapper snippets below are **optional human-operator configuration references**. Do not modify `~/.gemini/config/hooks.json`, `~/.gemini/settings.json`, `crontab`, Discord env files, or `~/.bashrc`/`~/.zshrc` automatically unless the user explicitly asks to install them.

---

## 1. Antigravity (`agy`) Lifecycle Hooks

Antigravity discovers hooks in `~/.gemini/config/hooks.json` (global) or `.agents/hooks.json` (workspace). Update the path to `eng_log.py` to match your installed skill location.

- **`SessionStart` (`agy-start`)**: Adaptive recall scoped strictly to the current repo/project name. Also records initial session `HEAD` in `state/session_heads.json` so single-turn sessions that commit before the first `Stop` retain exact commit ranges. Injects compact actionable items (ungraduated repo guardrails, recent dead-end traps, latest belief/finding deltas, and fresh `<21d` open threads) rather than verbatim historical prose. Tracks injection counts and git drift in `state/recall_state.json`; once an entry reaches `--max-repeats` (default `5`) and is `>=14d` old or `>=10` commits behind `HEAD`, it cools down to a compact drift pointer instead of repeating indefinitely. Automatically deduplicates rules already present in `.agents/rules/engineering-log-guardrails.md`, `engineering-log-glob-*.md`, and (for the default store) global managed rule files. Pass `--no-state` for read-only inspection or `--include-global-rules` to append up to 3 unpromoted `scope: "global"` rules under `[engineering-log] Global guardrails:`.
- **`Stop` (`agy-stop`)**: Zero-token passive capture. Always emits `{"decision": "allow"}` and skips when `continuationActive` is true, `ENGINEERING_LOG_HOOK_SKIP=1`, or the prompt begins with `[engineering-log-distill]` or `[AGY_CONVERSATIONS_DIGEST]`. Streams `transcriptPath` to bookmark substantive sessions (`steps >= --min-steps`, default `10`, or `user_turns >= 3`, `error_count >= 2`, dirty worktree, or changed `HEAD`) into `pending/` with a frozen `git_snapshot` for distillation.
- **`PostInvocation` (`agy-nudge`)**: Fires once a session reaches `--min-steps 30` (if not already logged). Uses `metadata.user_markdown` with an empty `systemMessage` (`""`) so the reminder renders inline at **zero LLM token cost**.
- **Workflow Artifacts (`artifact-bookmark`)**: Non-interactive workflows can enqueue structured review dossiers into `pending/` by piping `{"cwd": "...", "artifact_path": "...", "id": "...", "source": "...", "title": "...", "project": "..."}` into `eng_log.py hook --mode artifact-bookmark`.

```json
{
  "engineering-log-recall": {
    "SessionStart": [
      {
        "type": "command",
        "command": "python3 ~/.gemini/config/skills/engineering-log/scripts/eng_log.py hook --mode agy-start",
        "timeout": 10
      }
    ]
  },
  "engineering-log-capture": {
    "Stop": [
      {
        "type": "command",
        "command": "python3 ~/.gemini/config/skills/engineering-log/scripts/eng_log.py hook --mode agy-stop --min-steps 10",
        "timeout": 5
      }
    ]
  },
  "engineering-log-nudge": {
    "PostInvocation": [
      {
        "type": "command",
        "command": "python3 ~/.gemini/config/skills/engineering-log/scripts/eng_log.py hook --mode agy-nudge --min-steps 30",
        "timeout": 5
      }
    ]
  }
}
```

### Recursion Guard (`ENGINEERING_LOG_HOOK_SKIP`)
`distill` sets `ENGINEERING_LOG_HOOK_SKIP=1` and prefixes its headless prompt with `[engineering-log-distill]`. Every hook mode except `pending-list` exits immediately when `ENGINEERING_LOG_HOOK_SKIP` is truthy or the prompt begins with `[engineering-log-distill]` or `[AGY_CONVERSATIONS_DIGEST]`, so distillation and digest runs never re-bookmark or re-inject themselves.

### Nightly Headless Distillation & Auto-Managed Rules
Schedule a budget-capped cron job to drain `pending/` bookmarks, close completed `open_threads`, graduate eligible rules into Antigravity `trigger: model_decision` files (`.agents/rules/engineering-log-guardrails.md` and `~/.gemini/config/rules/engineering-log-global-guardrails.md`) and `trigger: glob` files (`engineering-log-glob-*.md` / `engineering-log-global-glob-*.md`), and prune rules whose source entries are superseded or ephemeral. Global (`~/`) rule files sync only when that directory already exists — the CLI never creates a fresh global config tree by default; opt in with `--global-rules-dir DIR`, and every `$HOME` write is reported in the `global_home_writes` output field. By default (`--backend auto`, override via `--backend auto|omlx|agy` or `$ENGINEERING_LOG_DISTILL_BACKEND`), `distill` probes local oMLX first (`--omlx-url`, `--omlx-model`, `$ENGINEERING_LOG_OMLX_MODEL`) using strict `json_schema` + schema validation at zero cloud token cost, and automatically falls back to headless `agy -p` (with ephemeral conversation cleanup via `agy conversations clean --yes <id>`) whenever oMLX is unavailable or fails validation.

For on-demand distillation of a single pending bookmark (e.g., from `agy-conversations`), pass repeatable `--id <conv_id>` (which defaults `--min-age-minutes` to `0` and allows re-running previously skipped/failed stubs). For `kind: "session"`, `distill` also enriches its scrubbed evidence packet with user `notes`, `tags`, `next` items, and cached `digest` entries from `~/.gemini/config/agy-conversations/store.json` (override with `$AGY_CONVERSATIONS_STORE`) when present.

Example crontab entry:

```cron
# Engineering Log Nightly Distillation & Rule Graduation (6:15 AM ET)
15 6 * * * /usr/bin/python3 ~/.agents/skills/engineering-log/scripts/eng_log.py distill --max-sessions 5 --min-age-minutes 30 --sync-rules --promote-ledger --notify-discord --discord-env ~/.config/engineering-log/discord.env >> ~/.local/log/engineering-log-distill.log 2>&1
```

Discord notifications support Bot API v10 (`DISCORD_BOT_TOKEN` + `DISCORD_CHANNEL_ID` via `--discord-env /path/to/env`, `DISCORD_ENV_PATH`, or `~/.config/engineering-log/discord.env`) and webhook fallback (`--discord-webhook` or `DISCORD_WEBHOOK_URL`). Idle nights stay silent unless `--notify-idle` is passed; verify connectivity anytime with `eng_log.py distill --test-notify [--dry-run]`.

Managed rule files include an `AUTO-MANAGED BY engineering-log` marker; `sync-rules` leaves unmanaged files untouched and deletes empty managed files cleanly.

### Optional "Save Dialog" Shell Wrapper for `agy`
Antigravity does not currently expose a `SessionEnd` or `/quit` hook event. To get a lightweight save prompt whenever an interactive `agy` session exits, add a shell function to `~/.bashrc` or `~/.zshrc`:

```bash
agy-logged() {
  command agy "$@"
  local rc=$?
  printf "\nSave an /engineering-log entry for this session? [y/N] "
  read -r reply
  if [[ "$reply" =~ ^[Yy]$ ]]; then
    command agy -p "/engineering-log" --cwd "$PWD"
  fi
  return $rc
}
```

*(Or run `eng_log.py hook --mode session-end` directly when you want to bookmark an unlogged session into `~/engineering-log/pending/` for distillation later.)*

---

## 2. Gemini CLI & Claude Code (`SessionEnd` Bookmarking)

Harnesses that emit a `SessionEnd` event (such as **Gemini CLI** in `~/.gemini/settings.json`, triggered on `/quit`, `/clear`, or `Ctrl+D`, or **Claude Code** `SessionEnd`) can automatically bookmark unlogged sessions into `pending/` without blocking exit:

```json
{
  "hooks": {
    "SessionEnd": [
      {
        "hooks": [
          {
            "name": "engineering-log-bookmark",
            "type": "command",
            "command": "python3 ~/.gemini/config/skills/engineering-log/scripts/eng_log.py hook --mode session-end",
            "timeout": 5000
          }
        ]
      }
    ]
  }
}
```

Whenever `eng_log.py context` or `agy-start` detects files in `pending/`, surface them so you can distill high-value sessions from their saved `transcript_path` or dismiss stale bookmarks.

---

## 3. Optional CLI Enhancers ("Batteries Included")

`eng_log.py` requires **only Python 3.8+ stdlib** and degrades cleanly in non-git or brainstorming directories (`git.is_git = false`, `code_semantics = null`). When installed on `PATH`, `context` and `stats` automatically activate extra capabilities:

| Tool | Purpose | Invocation Used | Install / Source |
| :--- | :--- | :--- | :--- |
| **`git`** | Repo, branch, commit SHA, diff stats, recent commits, inferred languages | `git status`, `git diff --numstat`, `git log` | System package manager |
| **`sem`** *(Ataraxy Labs)* | Tree-sitter entity-level semantic diff (functions, classes, methods changed) | `sem diff --format json` (or `--commit HEAD`) | [ataraxy-labs/sem](https://github.com/ataraxy-labs/sem) |
| **`inspect`** *(Ataraxy Labs)* | Structural risk scoring, change classification, transitive blast radius | `inspect diff --format json` | [Ataraxy-Labs/inspect](https://github.com/Ataraxy-Labs/inspect) |
| **`duckdb`** | Fast zero-ETL SQL analytics across `ledgers/**/*.jsonl` | `duckdb -dark-mode -c "..."` | [duckdb.org](https://duckdb.org) |

### Verifying Installed Enhancers
Run `context` against any workspace to inspect detected tools:
```bash
python3 scripts/eng_log.py context --cwd .
```
Check the `"tools"` map in the JSON output (`{"git": true, "sem": false, "inspect": false, "duckdb": true}`).
