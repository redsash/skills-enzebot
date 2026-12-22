---
trigger: model_decision
description: "Auto-graduated engineering guardrails for skills-enzebot from engineering-log covering agent-meta, software-engineering, operations-reliability, python, bash, markdown. Apply when editing, debugging, or auditing matching workflows."
---

<!-- AUTO-MANAGED BY engineering-log (eng_log.py sync-rules). Do not hand-edit; update via /engineering-log or append. -->

# Learned Guardrails: `skills-enzebot`

> Synced from `~/engineering-log` (1 active rules; superseded/ephemeral rules are pruned automatically).

- **Assert explicit section headers (e.g. 'examples:') rather than loose substrings in CLI --help contract tests** — Loose substring matches like 'example' falsely pass on unrelated flags such as --with-examples. _(source: `20261125-0212-045b`, verified/evergreen, seen 1x)_
