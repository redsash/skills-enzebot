"""Persisted stdlib regression test suite for skills-enzebot."""

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def run_py(rel_script: str, args: list, stdin_text: str = None, cwd: Path = REPO_ROOT) -> subprocess.CompletedProcess:
    """Execute a repository Python script and return its CompletedProcess."""
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / rel_script)] + args,
        input=stdin_text,
        cwd=str(cwd),
        text=True,
        capture_output=True,
    )


class TestRepoSkillsValidation(unittest.TestCase):
    def test_validate_all_skills_zero_warnings(self):
        proc = run_py("skill-architect/scripts/validate_skill.py", ["--all", ".", "--json"])
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        report = json.loads(proc.stdout)
        self.assertTrue(report["valid"])
        self.assertEqual(report["total_skills"], 11)
        for item in report["results"]:
            name = item["details"].get("name", item["path"])
            self.assertEqual(item["errors"], [], f"{name} errors: {item['errors']}")
            self.assertEqual(item["warnings"], [], f"{name} warnings: {item['warnings']}")

    def test_all_skills_have_evals_and_canonical_trigger_queries(self):
        skill_dirs = sorted(p.parent for p in REPO_ROOT.glob("*/SKILL.md"))
        self.assertEqual(len(skill_dirs), 11)
        for sdir in skill_dirs:
            evals_path = sdir / "evals" / "evals.json"
            tq_path = sdir / "evals" / "trigger_queries.json"
            self.assertTrue(evals_path.is_file(), f"Missing {evals_path}")
            self.assertTrue(tq_path.is_file(), f"Missing {tq_path}")
            tq_data = json.loads(tq_path.read_text(encoding="utf-8"))
            self.assertIsInstance(tq_data, list, f"{tq_path} must be a top-level array")
            self.assertTrue(any(q.get("should_trigger") is True for q in tq_data), str(tq_path))
            self.assertTrue(any(q.get("should_trigger") is False for q in tq_data), str(tq_path))

    def test_mermaid_diagrams_valid(self):
        for sdir in sorted(p.parent for p in REPO_ROOT.glob("*/SKILL.md")):
            proc = run_py("skill-architect/scripts/lint_mermaid.py", [str(sdir)])
            self.assertEqual(proc.returncode, 0, f"{sdir.name}: {proc.stdout}\n{proc.stderr}")

    def test_validate_skill_negative_gates(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "test-bad-skill"
            (bad / "scripts").mkdir(parents=True)
            (bad / "evals").mkdir(parents=True)
            (bad / "SKILL.md").write_text(
                "---\n"
                "name: test-bad-skill\n"
                "description: >-\n"
                "  Audits widgets cleanly. Use when auditing widgets. Do not use for other things.\n"
                "taxonomy:\n"
                "  phase: [critique]\n"
                "  modality: [harness]\n"
                "  domain: [software-engineering]\n"
                "---\n\n# Bad Skill\nTreat scripts as black boxes rather than reading source.\nRun `python3 test-bad-skill/scripts/run.py --help`.\n",
                encoding="utf-8",
            )
            script_p = bad / "scripts" / "run.py"
            script_p.write_text(
                "#!/usr/bin/env python3\nimport argparse\nP = '/home/realperson/foo'\nCMD = 'npx -y foo'\n",
                encoding="utf-8",
            )
            script_p.chmod(0o755)
            (bad / "evals" / "evals.json").write_text(
                json.dumps({"skill_name": "test-bad-skill", "evals": [{"id": 1, "prompt": "Test", "files": ["evals/files/missing.csv"], "assertions": ["Pass"]}]}),
                encoding="utf-8",
            )
            (bad / "evals" / "trigger_queries.json").write_text(
                json.dumps({"skill_name": "test-bad-skill", "queries": [{"query": "test", "should_trigger": True}]}),
                encoding="utf-8",
            )
            proc = run_py("skill-architect/scripts/validate_skill.py", ["--no-collisions", "--json", str(bad)])
            self.assertEqual(proc.returncode, 1)
            res = json.loads(proc.stdout)
            errs = "\n".join(res["errors"])
            warns = "\n".join(res["warnings"])
            self.assertIn("Hardcoded absolute home path", errs)
            self.assertIn("missing fixture file", errs)
            self.assertIn("Missing 'metadata'", warns)
            self.assertIn("Repo-prefixed script path", warns)
            self.assertIn("top-level JSON array", warns)
            self.assertIn("discourages inspecting bundled script source", warns)
            self.assertIn("npx auto-install", warns)


class TestEngineeringLog(unittest.TestCase):
    def test_end_to_end_lifecycle(self):
        script = "engineering-log/scripts/eng_log.py"
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store"
            self.assertEqual(run_py(script, ["init", "--dir", str(store)]).returncode, 0)

            base_payload = {
                "title": "Root OAuth setup",
                "summary": "A" * 200,
                "project": "auth-gw",
                "session_shape": "build",
                "outcome": "resolved",
                "shelf_life": "evergreen",
                "actor": {"conversation_id": "conv-1"},
                "context": {"technologies": ["python", "oauth2"], "concepts": ["pkce"]},
                "rule_candidates": [
                    {"scope": "repo", "rule": "Never bypass refreshSingleFlight()", "rationale": "Token rotation"},
                    {"scope": "global", "rule": "Keep timeout > retry delay", "rationale": "Avoid retry storms"},
                ],
            }

            dry = run_py(script, ["write", "--dir", str(store), "--cwd", ".", "--dry-run", "--input", "-"], json.dumps(base_payload))
            self.assertEqual(dry.returncode, 0, dry.stderr)
            d_dry = json.loads(dry.stdout)
            self.assertTrue(d_dry["auto_harvested_git"])
            self.assertNotIn("markdown_preview", d_dry)

            dry_v = run_py(script, ["write", "--dir", str(store), "--cwd", ".", "--dry-run", "--verbose", "--input", "-"], json.dumps(base_payload))
            self.assertEqual(dry_v.returncode, 0, dry_v.stderr)
            self.assertIn("markdown_preview", json.loads(dry_v.stdout))

            bad_payload = dict(base_payload, belief_revisions=[{"assumed": "x"}])
            bad_proc = run_py(script, ["write", "--dir", str(store), "--dry-run", "--input", "-"], json.dumps(bad_payload))
            self.assertEqual(bad_proc.returncode, 1)
            self.assertIn("belief_revisions[0]", bad_proc.stderr)

            w1 = run_py(script, ["write", "--dir", str(store), "--input", "-"], json.dumps(base_payload))
            self.assertEqual(w1.returncode, 0, w1.stderr)
            e1 = json.loads(w1.stdout)["id"]

            dup = run_py(script, ["write", "--dir", str(store), "--input", "-"], json.dumps(base_payload))
            self.assertEqual(dup.returncode, 1)
            self.assertIn("already exists for conversation_id", dup.stderr)

            dup_payload = dict(base_payload, title="Duplicate conv followup", rule_candidates=[])
            allow_dup = run_py(script, ["write", "--dir", str(store), "--allow-duplicate", "--input", "-"], json.dumps(dup_payload))
            self.assertEqual(allow_dup.returncode, 0, allow_dup.stderr)

            # agy-start must NOT leak auth-gw into unrelated repo skills-enzebot
            hk_default = run_py(script, ["hook", "--dir", str(store), "--mode", "agy-start"], json.dumps({"cwd": str(REPO_ROOT)}))
            self.assertEqual(json.loads(hk_default.stdout), {})

            hk_global = run_py(
                script,
                ["hook", "--dir", str(store), "--mode", "agy-start", "--include-global-rules"],
                json.dumps({"cwd": str(REPO_ROOT)}),
            )
            msg = json.loads(hk_global.stdout)["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("Global guardrails:", msg)
            self.assertIn("Keep timeout > retry delay", msg)
            self.assertNotIn("Never bypass refreshSingleFlight()", msg)

            # Linked entries for bidirectional depth-2 graph traversal
            e2 = json.loads(
                run_py(
                    script,
                    ["write", "--dir", str(store), "--input", "-"],
                    json.dumps({
                        "title": "Fix refresh race",
                        "summary": "Serialized token refreshes.",
                        "project": "auth-gw",
                        "session_shape": "diagnostic",
                        "outcome": "resolved",
                        "links": [{"rel": "builds_on", "target_id": e1}],
                    }),
                ).stdout
            )["id"]
            e3 = json.loads(
                run_py(
                    script,
                    ["write", "--dir", str(store), "--input", "-"],
                    json.dumps({
                        "title": "Mobile refresh fix",
                        "summary": "Same race in mobile client.",
                        "project": "mobile-app",
                        "session_shape": "diagnostic",
                        "outcome": "resolved",
                        "links": [{"rel": "same_root_cause", "target_id": e2}],
                    }),
                ).stdout
            )["id"]

            gr = json.loads(run_py(script, ["graph", "--dir", str(store), "--id", e1, "--depth", "2"]).stdout)
            hops = {n["id"]: n["hop"] for n in gr["nodes"]}
            self.assertEqual(hops, {e1: 0, e2: 1, e3: 2})

            # Graduate repo rule via append
            app = run_py(
                script,
                ["append", "--dir", str(store), "--id", e1, "--input", "-"],
                json.dumps({"promoted_rules": ["Never bypass refreshSingleFlight()"]}),
            )
            self.assertEqual(app.returncode, 0, app.stderr)
            idx_txt = (store / "INDEX.md").read_text(encoding="utf-8")
            self.assertIn("## Graph Hubs & Concept Map", idx_txt)
            self.assertNotIn("A" * 141, idx_txt)
            self.assertNotIn("Never bypass refreshSingleFlight()", idx_txt)

            # Secret redaction check
            sec = json.loads(
                run_py(
                    script,
                    ["write", "--dir", str(store), "--input", "-"],
                    json.dumps({
                        "title": "Secret scrubbing test",
                        "summary": "Token ghp_AbCdEfGhIjKlMnOpQrStUvWxYz123456 leaked",
                        "project": "sec-test",
                        "session_shape": "diagnostic",
                        "outcome": "resolved",
                    }),
                ).stdout
            )
            self.assertGreaterEqual(sec["redactions_applied"], 1)

            # Overflow > 50 entries builds indexes/by-project/
            for i in range(47):
                r = run_py(
                    script,
                    ["write", "--dir", str(store), "--input", "-"],
                    json.dumps({
                        "title": f"Bulk {i}",
                        "summary": f"Bulk summary {i}",
                        "project": "bulk-proj",
                        "session_shape": "build",
                        "outcome": "resolved",
                    }),
                )
                self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Showing latest 50 of", (store / "INDEX.md").read_text(encoding="utf-8"))
            self.assertTrue((store / "indexes" / "by-project" / "bulk-proj.md").is_file())

            val = run_py(script, ["validate", "--dir", str(store)])
            self.assertEqual(val.returncode, 0, val.stdout)

    def _init_git_repo(self, repo_dir: Path) -> None:
        repo_dir.mkdir(parents=True, exist_ok=True)
        (repo_dir / ".agents").mkdir(exist_ok=True)
        subprocess.run(["git", "init", "-q"], cwd=str(repo_dir), check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(repo_dir), check=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=str(repo_dir), check=True)
        (repo_dir / "README.md").write_text("# Demo\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=str(repo_dir), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=str(repo_dir), check=True)

    def _backdate_entry_in_ledger(self, store: Path, entry_id: str, days_ago: int) -> None:
        from datetime import datetime, timedelta, timezone

        old_iso = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
        for lf in (store / "ledgers").glob("**/*.jsonl"):
            updated_lines = []
            for line in lf.read_text(encoding="utf-8").splitlines():
                rec = json.loads(line)
                if rec.get("id") == entry_id:
                    rec["created_at"] = old_iso
                updated_lines.append(json.dumps(rec))
            lf.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")

    def test_adaptive_recall_saturation_and_skip_guard(self):
        script = "engineering-log/scripts/eng_log.py"
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store"
            repo = Path(tmp) / "demo-repo"
            self._init_git_repo(repo)
            run_py(script, ["init", "--dir", str(store)])

            w = run_py(
                script,
                ["write", "--dir", str(store), "--cwd", str(repo), "--input", "-"],
                json.dumps({
                    "title": "Fix cache race",
                    "summary": "UNIQUE_OLD_SUMMARY_TEXT that should not repeat forever.",
                    "project": "demo-repo",
                    "session_shape": "diagnostic",
                    "outcome": "resolved",
                    "confidence": "verified",
                    "shelf_life": "evergreen",
                    "belief_revisions": [{
                        "assumed": "TTL expired early",
                        "contradicted_by": "Logs showed race",
                        "revised_model": "Use single-flight lock",
                    }],
                    "dead_ends": [{
                        "hypothesis": "Bump TTL",
                        "error_signature": "ERR_STALE_READ",
                        "why_failed": "Key was overwritten concurrently",
                    }],
                    "rule_candidates": [{
                        "scope": "repo",
                        "rule": "Always serialize refresh calls",
                        "rationale": "Avoids concurrent clobbering",
                    }],
                    "open_threads": ["Audit stale retry timer"],
                }),
            )
            self.assertEqual(w.returncode, 0, w.stderr)
            eid = json.loads(w.stdout)["id"]
            self._backdate_entry_in_ledger(store, eid, days_ago=20)
            hook_in = json.dumps({"cwd": str(repo)})

            # First two injections return actionable content (not verbatim summary prose)
            r1 = json.loads(run_py(script, ["hook", "--dir", str(store), "--mode", "agy-start", "--max-repeats", "2"], hook_in).stdout)
            m1 = r1["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("Guardrail", m1)
            self.assertIn("Always serialize refresh calls", m1)
            self.assertIn("Avoid", m1)
            self.assertIn("ERR_STALE_READ", m1)
            self.assertIn("Use single-flight lock", m1)
            self.assertNotIn("UNIQUE_OLD_SUMMARY_TEXT", m1)

            r2 = json.loads(run_py(script, ["hook", "--dir", str(store), "--mode", "agy-start", "--max-repeats", "2"], hook_in).stdout)
            self.assertIn("Use single-flight lock", r2["injectSteps"][0]["systemMessage"]["systemMessage"])

            # Third injection enters cooldown pointer (stops repeating belief/trap prose)
            r3 = json.loads(run_py(script, ["hook", "--dir", str(store), "--mode", "agy-start", "--max-repeats", "2"], hook_in).stdout)
            m3 = r3["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("cooldown", m3)
            self.assertNotIn("Use single-flight lock", m3)
            self.assertNotIn("ERR_STALE_READ", m3)

            # Addendum resets cooldown
            app = run_py(
                script,
                ["append", "--dir", str(store), "--id", eid, "--input", "-"],
                json.dumps({"note": "Confirmed fix under load."}),
            )
            self.assertEqual(app.returncode, 0, app.stderr)
            r4 = json.loads(run_py(script, ["hook", "--dir", str(store), "--mode", "agy-start", "--max-repeats", "2"], hook_in).stdout)
            m4 = r4["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("Use single-flight lock", m4)
            self.assertNotIn("cooldown", m4)

            # Recursion guards skip hook injection
            env_skip = dict(os.environ)
            env_skip["ENGINEERING_LOG_HOOK_SKIP"] = "1"
            p_env = subprocess.run(
                [sys.executable, str(REPO_ROOT / script), "hook", "--dir", str(store), "--mode", "agy-start"],
                input=hook_in,
                cwd=str(REPO_ROOT),
                env=env_skip,
                text=True,
                capture_output=True,
            )
            self.assertEqual(json.loads(p_env.stdout), {})
            p_pref = run_py(
                script,
                ["hook", "--dir", str(store), "--mode", "agy-start"],
                json.dumps({"cwd": str(repo), "lastUserInput": "[engineering-log-distill] summarize"}),
            )
            self.assertEqual(json.loads(p_pref.stdout), {})

    def test_stop_bookmark_and_artifact_bookmark(self):
        script = "engineering-log/scripts/eng_log.py"
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store"
            repo = Path(tmp) / "proj"
            self._init_git_repo(repo)
            run_py(script, ["init", "--dir", str(store)])

            # Trivial 2-step transcript must NOT be bookmarked
            trivial_tr = Path(tmp) / "trivial.jsonl"
            trivial_tr.write_text(
                json.dumps({"type": "USER_INPUT", "content": "<USER_REQUEST>hi</USER_REQUEST>"}) + "\n"
                + json.dumps({"type": "PLANNER_RESPONSE", "content": "hello"}) + "\n",
                encoding="utf-8",
            )
            p_triv = run_py(
                script,
                ["hook", "--dir", str(store), "--mode", "agy-stop", "--min-steps", "10"],
                json.dumps({
                    "conversationId": "conv-trivial",
                    "cwd": str(repo),
                    "transcriptPath": str(trivial_tr),
                    "terminationReason": "NO_TOOL_CALL",
                }),
            )
            self.assertEqual(json.loads(p_triv.stdout), {"decision": "allow"})
            self.assertEqual(json.loads(run_py(script, ["hook", "--dir", str(store), "--mode", "pending-list"]).stdout)["count"], 0)

            # Substantive transcript (with errors) IS bookmarked idempotently
            sub_tr = Path(tmp) / "substantive.jsonl"
            lines = [
                {"type": "USER_INPUT", "content": "<USER_REQUEST>Debug failing migration</USER_REQUEST>"},
                {"type": "GENERIC", "exit_code": 1, "content": "ERROR: column missing"},
                {"type": "GENERIC", "exit_code": 1, "content": "ERROR: migration aborted"},
                {"type": "PLANNER_RESPONSE", "content": "Fixed schema drift."},
            ]
            sub_tr.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
            p_sub1 = run_py(
                script,
                ["hook", "--dir", str(store), "--mode", "agy-stop", "--min-steps", "10"],
                json.dumps({
                    "conversationId": "conv-sub-1",
                    "cwd": str(repo),
                    "transcriptPath": str(sub_tr),
                    "terminationReason": "NO_TOOL_CALL",
                }),
            )
            self.assertEqual(json.loads(p_sub1.stdout), {"decision": "allow"})
            p_sub2 = run_py(
                script,
                ["hook", "--dir", str(store), "--mode", "agy-stop", "--min-steps", "10"],
                json.dumps({
                    "conversationId": "conv-sub-1",
                    "cwd": str(repo),
                    "transcriptPath": str(sub_tr),
                    "terminationReason": "NO_TOOL_CALL",
                }),
            )
            self.assertEqual(json.loads(p_sub2.stdout), {"decision": "allow"})
            pending = json.loads(run_py(script, ["hook", "--dir", str(store), "--mode", "pending-list"]).stdout)
            self.assertEqual(pending["count"], 1)
            self.assertEqual(pending["pending"][0]["signals"]["error_count"], 2)

            # Artifact bookmark
            art = Path(tmp) / "weekly_review.md"
            art.write_text("# Weekly Review\nAll clean.\n", encoding="utf-8")
            p_art = run_py(
                script,
                ["hook", "--dir", str(store), "--mode", "artifact-bookmark"],
                json.dumps({
                    "cwd": str(repo),
                    "artifact_path": str(art),
                    "id": "weekly-review-2026-w15",
                    "source": "weekly_quant_review",
                    "project": "proj",
                    "title": "Weekly Review W15",
                }),
            )
            self.assertEqual(p_art.returncode, 0, p_art.stderr)
            self.assertEqual(json.loads(p_art.stdout)["action"], "artifact-bookmark")
            pending2 = json.loads(run_py(script, ["hook", "--dir", str(store), "--mode", "pending-list"]).stdout)
            self.assertEqual(pending2["count"], 2)

    def test_sync_rules_graduation_idempotency_and_pruning(self):
        script = "engineering-log/scripts/eng_log.py"
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store"
            repo = Path(tmp) / "rule-repo"
            global_dir = Path(tmp) / "global-rules"
            self._init_git_repo(repo)
            run_py(script, ["init", "--dir", str(store)])

            e1 = json.loads(
                run_py(
                    script,
                    ["write", "--dir", str(store), "--cwd", str(repo), "--input", "-"],
                    json.dumps({
                        "title": "Verified guardrail",
                        "summary": "Verified evergreen rule plus hypothesis rule.",
                        "project": "rule-repo",
                        "session_shape": "build",
                        "outcome": "resolved",
                        "confidence": "verified",
                        "shelf_life": "evergreen",
                        "rule_candidates": [
                            {"scope": "repo", "rule": "Validate active:true before accepting quotes", "rationale": "Stale lookahead lines"},
                            {"scope": "global", "rule": "Never trust silent fallbacks", "rationale": "Hides failures"},
                        ],
                    }),
                ).stdout
            )["id"]
            # Hypothesis-only rule must NOT graduate
            run_py(
                script,
                ["write", "--dir", str(store), "--cwd", str(repo), "--input", "-"],
                json.dumps({
                    "title": "Unverified hunch",
                    "summary": "Still a hypothesis.",
                    "project": "rule-repo",
                    "session_shape": "brainstorm",
                    "outcome": "exploratory",
                    "confidence": "hypothesis",
                    "shelf_life": "version-bound",
                    "rule_candidates": [
                        {"scope": "repo", "rule": "Speculative cache tweak"},
                    ],
                }),
            )

            sr1 = json.loads(
                run_py(
                    script,
                    ["sync-rules", "--dir", str(store), "--global-rules-dir", str(global_dir), "--promote-ledger"],
                ).stdout
            )
            self.assertEqual(sr1["status"], "ok")
            repo_rule_file = repo / ".agents" / "rules" / "engineering-log-guardrails.md"
            global_rule_file = global_dir / "engineering-log-global-guardrails.md"
            self.assertTrue(repo_rule_file.is_file())
            self.assertTrue(global_rule_file.is_file())
            rr_txt = repo_rule_file.read_text(encoding="utf-8")
            self.assertIn("trigger: model_decision", rr_txt)
            self.assertIn("Validate active:true before accepting quotes", rr_txt)
            self.assertNotIn("Speculative cache tweak", rr_txt)
            self.assertIn("Never trust silent fallbacks", global_rule_file.read_text(encoding="utf-8"))

            # Idempotent re-run produces zero changes and zero extra addenda
            sr2 = json.loads(
                run_py(
                    script,
                    ["sync-rules", "--dir", str(store), "--global-rules-dir", str(global_dir), "--promote-ledger"],
                ).stdout
            )
            self.assertTrue(all(f["status"] == "unchanged" for f in sr2["files"]))
            self.assertEqual(sr2["promoted_addenda"], [])

            # agy-start deduplicates against graduated .agents/rules/engineering-log-guardrails.md
            hk = json.loads(run_py(script, ["hook", "--dir", str(store), "--mode", "agy-start", "--no-state"], json.dumps({"cwd": str(repo)})).stdout)
            hk_msg = hk["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertNotIn("Validate active:true before accepting quotes", hk_msg)

            # Superseding source entry prunes its graduated rules automatically
            run_py(
                script,
                ["write", "--dir", str(store), "--cwd", str(repo), "--input", "-"],
                json.dumps({
                    "title": "New architecture replaces old rule",
                    "summary": "Supersedes verified guardrail entry.",
                    "project": "rule-repo",
                    "session_shape": "pivot",
                    "outcome": "resolved",
                    "confidence": "verified",
                    "shelf_life": "evergreen",
                    "links": [{"rel": "supersedes", "target_id": e1}],
                }),
            )
            sr3 = json.loads(
                run_py(
                    script,
                    ["sync-rules", "--dir", str(store), "--global-rules-dir", str(global_dir), "--promote-ledger"],
                ).stdout
            )
            self.assertFalse(repo_rule_file.exists(), sr3)
            self.assertFalse(global_rule_file.exists(), sr3)

    def test_distill_with_mock_agy_and_thread_closing(self):
        script = "engineering-log/scripts/eng_log.py"
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store"
            repo = Path(tmp) / "distill-repo"
            self._init_git_repo(repo)
            run_py(script, ["init", "--dir", str(store)])

            e1 = json.loads(
                run_py(
                    script,
                    ["write", "--dir", str(store), "--cwd", str(repo), "--input", "-"],
                    json.dumps({
                        "title": "Initial feature setup",
                        "summary": "Scaffolded feature with one pending thread.",
                        "project": "distill-repo",
                        "session_shape": "build",
                        "outcome": "partial",
                        "confidence": "verified",
                        "shelf_life": "evergreen",
                        "open_threads": ["Finish edge-case retry verification"],
                    }),
                ).stdout
            )["id"]

            art = Path(tmp) / "review.md"
            art.write_text("# Review\nVerified retry handling and fixed timeout bug.\n", encoding="utf-8")
            run_py(
                script,
                ["hook", "--dir", str(store), "--mode", "artifact-bookmark"],
                json.dumps({
                    "cwd": str(repo),
                    "artifact_path": str(art),
                    "id": "distill-art-1",
                    "project": "distill-repo",
                }),
            )

            mock_agy = Path(tmp) / "mock_agy.py"
            mock_agy.write_text(
                "#!/usr/bin/env python3\n"
                "import json, os, sys\n"
                "assert os.environ.get('ENGINEERING_LOG_HOOK_SKIP') == '1', 'missing skip guard'\n"
                "out = {\n"
                "  'structured_output': {\n"
                "    'action': 'log_entry',\n"
                "    'entry': {\n"
                "      'title': 'Verify retry handling',\n"
                "      'summary': 'Confirmed retry backoff and added regression guard.',\n"
                "      'project': 'distill-repo',\n"
                "      'session_shape': 'diagnostic',\n"
                "      'outcome': 'resolved',\n"
                "      'confidence': 'verified',\n"
                "      'shelf_life': 'evergreen',\n"
                "      'rule_candidates': [{'scope': 'repo', 'rule': 'Cap retry backoff at 30s'}],\n"
                f"      'links': [{{'rel': 'builds_on', 'target_id': '{e1}'}}]\n"
                "    },\n"
                "    'follow_up_addenda': [{\n"
                f"      'target_id': '{e1}',\n"
                "      'note': 'Closed thread via nightly distillation.',\n"
                "      'closed_threads': ['Finish edge-case retry verification']\n"
                "    }]\n"
                "  }\n"
                "}\n"
                "print(json.dumps(out))\n",
                encoding="utf-8",
            )
            mock_agy.chmod(0o755)

            res = run_py(
                script,
                [
                    "distill",
                    "--dir", str(store),
                    "--agy-bin", str(mock_agy),
                    "--min-age-minutes", "0",
                    "--sync-rules",
                    "--no-global",
                    "--promote-ledger",
                ],
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            d_res = json.loads(res.stdout)
            self.assertEqual(len(d_res["logged"]), 1, d_res)
            self.assertEqual(len(d_res["appended"]), 1, d_res)
            self.assertEqual(d_res["failed"], [], d_res)

            # Pending stub removed, processed_convs.json recorded, old thread closed, rule graduated
            self.assertEqual(json.loads(run_py(script, ["hook", "--dir", str(store), "--mode", "pending-list"]).stdout)["count"], 0)
            proc_state = json.loads((store / "state" / "processed_convs.json").read_text(encoding="utf-8"))
            self.assertIn("distill-art-1", proc_state["processed"])
            self.assertNotIn("Finish edge-case retry verification", (store / "INDEX.md").read_text(encoding="utf-8"))
            self.assertIn("Cap retry backoff at 30s", (repo / ".agents" / "rules" / "engineering-log-guardrails.md").read_text(encoding="utf-8"))

            val = run_py(script, ["validate", "--dir", str(store)])
            self.assertEqual(val.returncode, 0, val.stdout)

    def test_distill_discord_formatting_and_delivery(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        script = "engineering-log/scripts/eng_log.py"
        received = []

        class _Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                body = self.rfile.read(length).decode("utf-8")
                received.append({
                    "path": self.path,
                    "auth": self.headers.get("Authorization"),
                    "body": json.loads(body),
                })
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"id":"1"}')

            def log_message(self, fmt, *args):
                return

        server = HTTPServer(("127.0.0.1", 0), _Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                store = Path(tmp) / "store"
                run_py(script, ["init", "--dir", str(store)])

                # 1. Idle suppression vs --notify-idle (--dry-run)
                idle_sup = run_py(
                    script,
                    ["distill", "--dir", str(store), "--dry-run", "--notify-discord"],
                )
                self.assertEqual(idle_sup.returncode, 0, idle_sup.stderr)
                self.assertEqual(
                    json.loads(idle_sup.stdout)["discord_notification"]["reason"],
                    "idle_suppressed",
                )
                idle_send = run_py(
                    script,
                    ["distill", "--dir", str(store), "--dry-run", "--notify-discord", "--notify-idle"],
                )
                self.assertEqual(idle_send.returncode, 0, idle_send.stderr)
                preview = json.loads(idle_send.stdout)["discord_notification"]["preview"]
                self.assertIn("Idle", preview)
                self.assertLessEqual(len(preview), 1900)

                # 2. Bot API v10 transport with env file + local endpoint override
                fake_token = "bot_test_token_1234567890"
                env_file = Path(tmp) / "discord.env"
                env_file.write_text(
                    f"# test env\nDISCORD_BOT_TOKEN='{fake_token}'\nDISCORD_CHANNEL_ID=9876543210\nWAN_WD_TZ=America/New_York\n",
                    encoding="utf-8",
                )
                bot_env = dict(os.environ)
                bot_env["ENGINEERING_LOG_DISCORD_API_BASE"] = f"http://127.0.0.1:{port}"
                p_bot = subprocess.run(
                    [
                        sys.executable,
                        str(REPO_ROOT / script),
                        "distill",
                        "--test-notify",
                        "--discord-env",
                        str(env_file),
                    ],
                    cwd=str(REPO_ROOT),
                    env=bot_env,
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(p_bot.returncode, 0, p_bot.stderr)
                bot_res = json.loads(p_bot.stdout)
                self.assertTrue(bot_res["discord_notification"]["sent"])
                self.assertEqual(bot_res["discord_notification"]["transport"], "bot")
                self.assertEqual(bot_res["discord_notification"]["http_status"], 200)
                self.assertNotIn(fake_token, p_bot.stdout + p_bot.stderr)
                self.assertEqual(received[-1]["path"], "/channels/9876543210/messages")
                self.assertEqual(received[-1]["auth"], f"Bot {fake_token}")
                self.assertEqual(received[-1]["body"]["allowed_mentions"], {"parse": []})

                # 3. Webhook transport + secret scrubbing in failure report
                art = Path(tmp) / "bad.md"
                art.write_text("oops", encoding="utf-8")
                run_py(
                    script,
                    ["hook", "--dir", str(store), "--mode", "artifact-bookmark"],
                    json.dumps({"cwd": str(tmp), "artifact_path": str(art), "id": "bad-1", "project": "p"}),
                )
                fail_agy = Path(tmp) / "fail_agy.py"
                leaked = "ghp_AbCdEfGhIjKlMnOpQrStUvWxYz123456"
                fail_agy.write_text(
                    "#!/usr/bin/env python3\nimport sys\n"
                    f"sys.stderr.write('boom token={leaked} ' + 'x' * 300)\n"
                    "sys.exit(1)\n",
                    encoding="utf-8",
                )
                fail_agy.chmod(0o755)
                missing_env = Path(tmp) / "missing.env"
                wh_url = f"http://127.0.0.1:{port}/webhook/test"
                p_wh = run_py(
                    script,
                    [
                        "distill",
                        "--dir", str(store),
                        "--agy-bin", str(fail_agy),
                        "--min-age-minutes", "0",
                        "--notify-discord",
                        "--discord-env", str(missing_env),
                        "--discord-webhook", wh_url,
                    ],
                )
                self.assertEqual(p_wh.returncode, 0, p_wh.stderr)
                wh_res = json.loads(p_wh.stdout)
                self.assertTrue(wh_res["discord_notification"]["sent"])
                self.assertEqual(wh_res["discord_notification"]["transport"], "webhook")
                self.assertEqual(received[-1]["path"], "/webhook/test")
                self.assertIsNone(received[-1]["auth"])
                content = received[-1]["body"]["content"]
                self.assertNotIn(leaked, content)
                self.assertIn("REDACTED", content)
                self.assertIn("Failed", content)
                self.assertLessEqual(len(content), 1900)
        finally:
            server.shutdown()
            server.server_close()


class TestResearchJournaler(unittest.TestCase):
    def test_dry_run_templates_and_scrubbing(self):
        script = "research-journaler/scripts/log_research.py"
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            dry_init = json.loads(run_py(script, ["init-repo", "--base-dir", str(base), "--dry-run"]).stdout)
            self.assertTrue(dry_init["dry_run"])
            self.assertFalse((base / "docs").exists())

            run_py(script, ["init-repo", "--base-dir", str(base)])
            self.assertTrue((base / "docs" / "templates" / "prompt-library-template.json").is_file())
            self.assertFalse((base / "docs" / "templates" / "prompt-library-template.md").exists())

            dry_entry = json.loads(run_py(script, ["new-entry", "--base-dir", str(base), "--topic", "spike", "--dry-run"]).stdout)
            self.assertFalse((base / dry_entry["entry_path"]).exists())

            entry = json.loads(run_py(script, ["new-entry", "--base-dir", str(base), "--topic", "spike"]).stdout)
            dry_prompt = json.loads(
                run_py(script, ["add-prompt", "--base-dir", str(base), "--topic", "spike", "--prompt", "Dry ghp_1234567890abcdef123456", "--dry-run"]).stdout
            )
            self.assertEqual(dry_prompt["redactions_applied"], 1)
            self.assertEqual(len(json.loads((base / entry["prompts_path"]).read_text(encoding="utf-8"))["prompts"]), 0)

            real_prompt = json.loads(
                run_py(script, ["add-prompt", "--base-dir", str(base), "--topic", "spike", "--prompt", "Run ghp_1234567890abcdef123456"]).stdout
            )
            self.assertEqual(real_prompt["redactions_applied"], 1)
            prompts_txt = (base / entry["prompts_path"]).read_text(encoding="utf-8")
            self.assertNotIn("ghp_1234567890abcdef123456", prompts_txt)
            self.assertIn("[REDACTED:github_token]", prompts_txt)

            listed = json.loads(run_py(script, ["list", "--base-dir", str(base)]).stdout)
            self.assertEqual(len(listed["entries"]), 1)


class TestQuantEdgeAuditor(unittest.TestCase):
    def test_leakage_and_run_exit_propagation(self):
        fixture = "quant-edge-auditor/evals/files/sample_bets.csv"
        p_leak = run_py("quant-edge-auditor/scripts/asof_leakage_verifier.py", [fixture, "--json"])
        self.assertEqual(p_leak.returncode, 1)
        d_leak = json.loads(p_leak.stdout)
        self.assertEqual(d_leak["violation_count"], 2)
        self.assertFalse(d_leak["closing_odds_match_stats"]["retroactive_odds_leakage"])

        with tempfile.TemporaryDirectory() as tmp:
            retro = Path(tmp) / "retro.csv"
            with open(retro, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["game_id", "knowledge_time", "prediction_time", "event_start_time", "placed_odds", "closing_odds"])
                for i in range(6):
                    w.writerow([f"g{i}", "2026-09-10T12:00:00Z", "2026-09-10T14:00:00Z", "2026-09-10T20:00:00Z", "1.91", "1.91"])
            p_retro = run_py("quant-edge-auditor/scripts/asof_leakage_verifier.py", [str(retro), "--json"])
            self.assertEqual(p_retro.returncode, 1)
            self.assertTrue(json.loads(p_retro.stdout)["closing_odds_match_stats"]["retroactive_odds_leakage"])

        p_run = run_py("quant-edge-auditor/scripts/run.py", [fixture, "--trials", "25", "--odds", "-450", "+350", "--json"])
        self.assertEqual(p_run.returncode, 1)
        d_run = json.loads(p_run.stdout)
        self.assertFalse(d_run["overall_passed"])
        self.assertEqual(d_run["overall_verdict"], "REJECTED_LEAKAGE")

    def test_calibration_devig_and_bootstrap(self):
        fixture = "quant-edge-auditor/evals/files/sample_bets.csv"
        p_cal = run_py("quant-edge-auditor/scripts/brier_murphy_decomp.py", [fixture, "--json"])
        self.assertEqual(p_cal.returncode, 0, p_cal.stderr)
        self.assertIn("overall_brier_score", json.loads(p_cal.stdout))

        p_dev = run_py("quant-edge-auditor/scripts/devig_market.py", ["-450", "+350", "--method", "all", "--json"])
        self.assertEqual(p_dev.returncode, 0, p_dev.stderr)
        dev = json.loads(p_dev.stdout)["devigged"]
        for m in ("shin", "power", "log_odds", "proportional"):
            self.assertAlmostEqual(sum(dev[m]["true_probabilities"]), 1.0, places=3)
        self.assertGreater(dev["log_odds"]["true_probabilities"][0], dev["proportional"]["true_probabilities"][0])

        args = [fixture, "--trials", "25", "--sims", "150", "--seed", "42", "--json"]
        b1 = run_py("quant-edge-auditor/scripts/bootstrap_stress_test.py", args)
        b2 = run_py("quant-edge-auditor/scripts/bootstrap_stress_test.py", args)
        self.assertEqual(b1.returncode, 0, b1.stderr)
        self.assertEqual(b1.stdout, b2.stdout)
        overfit = json.loads(b1.stdout)["overfitting_and_significance"]
        self.assertIn("sample_skewness", overfit)
        self.assertIn("sample_kurtosis", overfit)


class TestDiscordWebhookValidator(unittest.TestCase):
    def test_ci_deploy_example_validation(self):
        md = (REPO_ROOT / "discord-webhook-script-writer" / "examples" / "ci-cd-deploy-notify.md").read_text(encoding="utf-8")
        match = re.search(r"```bash\n(.*?)\n```", md, re.S)
        self.assertIsNotNone(match)
        with tempfile.TemporaryDirectory() as tmp:
            sh_path = Path(tmp) / "ci-deploy-notify.sh"
            sh_path.write_text(match.group(1) + "\n", encoding="utf-8")
            proc = run_py(
                "discord-webhook-script-writer/scripts/validate_script.py",
                [str(sh_path), "--sample-args", "--status success", "--json"],
            )
            res = json.loads(proc.stdout)
            self.assertTrue(res["structure"]["passed"])
            self.assertEqual(res["dry_run"]["returncode"], 0)
            self.assertTrue(res["dry_run"]["schema_validation"]["valid"])
            if res["shellcheck"]["tool_available"]:
                self.assertEqual(proc.returncode, 0, proc.stdout)
                self.assertTrue(res["overall_passed"])


    def test_dry_run_scrubs_real_webhook_env_and_redacts_output(self):
        examples_dir = REPO_ROOT / "discord-webhook-script-writer" / "examples"
        sample_args_map = {
            "ci-cd-deploy-notify.md": "--status success",
            "cron-backup-notify.md": "--name pg --status success",
            "cron-server-monitor.md": None,
            "file-uploader-notify.md": "--file {dummy}",
            "generic-embed-alert.md": "--title Test --message Hello",
        }
        secret = "SUPER_SECRET_TOKEN_123"
        env = os.environ.copy()
        env["DISCORD_WEBHOOK_URL"] = f"https://discord.com/api/webhooks/999999999/{secret}"

        with tempfile.TemporaryDirectory() as tmp:
            dummy = Path(tmp) / "dummy.log"
            dummy.write_text("ok\n", encoding="utf-8")
            for ex_name, raw_args in sample_args_map.items():
                md = (examples_dir / ex_name).read_text(encoding="utf-8")
                match = re.search(r"```bash\n(.*?)\n```", md, re.S)
                self.assertIsNotNone(match, ex_name)
                sh_src = match.group(1) + "\n"
                self.assertIn("[REDACTED]", sh_src, ex_name)
                sh_path = Path(tmp) / (Path(ex_name).stem + ".sh")
                sh_path.write_text(sh_src, encoding="utf-8")

                args = [sys.executable, str(REPO_ROOT / "discord-webhook-script-writer/scripts/validate_script.py"), str(sh_path), "--json"]
                if raw_args:
                    args += ["--sample-args", raw_args.format(dummy=dummy)]
                proc = subprocess.run(args, cwd=str(REPO_ROOT), text=True, capture_output=True, env=env)
                self.assertNotIn(secret, proc.stdout, ex_name)
                self.assertNotIn(secret, proc.stderr, ex_name)

                res = json.loads(proc.stdout)
                self.assertTrue(res["structure"]["passed"], ex_name)
                if res["shellcheck"]["tool_available"]:
                    self.assertTrue(res["shellcheck"]["passed"], f"{ex_name}: {res['shellcheck']}")
                if raw_args is not None:
                    self.assertEqual(res["dry_run"]["returncode"], 0, f"{ex_name}: {proc.stdout}")
                    self.assertTrue(res["dry_run"]["schema_validation"]["valid"], ex_name)
                    self.assertIn("[REDACTED]", res["dry_run"]["stdout"], ex_name)
                    self.assertNotIn("mock-token-for-dry-run", res["dry_run"]["stdout"], ex_name)
                    if res["shellcheck"]["tool_available"]:
                        self.assertEqual(proc.returncode, 0, f"{ex_name}: {proc.stdout}")


class TestCadFloorplanDesigner(unittest.TestCase):
    def test_unified_spec_across_scripts(self):
        cad_scripts_dir = str(REPO_ROOT / "cad-floorplan-designer" / "scripts")
        if cad_scripts_dir not in sys.path:
            sys.path.insert(0, cad_scripts_dir)
        from audit_spatial_ux import DEMO_LAYOUT
        from render_floorplan_svg import DEFAULT_LAYOUT_SPEC

        with tempfile.TemporaryDirectory() as tmp:
            for idx, layout in enumerate((DEMO_LAYOUT, DEFAULT_LAYOUT_SPEC)):
                spec_path = Path(tmp) / f"spec_{idx}.json"
                svg_path = Path(tmp) / f"plan_{idx}.svg"
                spec_path.write_text(json.dumps(layout), encoding="utf-8")

                p_aud = run_py("cad-floorplan-designer/scripts/audit_spatial_ux.py", ["--spec", str(spec_path), "--json"])
                self.assertEqual(p_aud.returncode, 0, p_aud.stderr)
                self.assertTrue(json.loads(p_aud.stdout)["is_valid"])

                p_cost = run_py("cad-floorplan-designer/scripts/estimate_construction_cost.py", ["--spec", str(spec_path), "--json"])
                self.assertEqual(p_cost.returncode, 0, p_cost.stderr)
                self.assertGreater(json.loads(p_cost.stdout)["confidence_range"]["expected_median_usd"], 0)

                p_svg = run_py("cad-floorplan-designer/scripts/render_floorplan_svg.py", ["--spec", str(spec_path), "-o", str(svg_path)])
                self.assertEqual(p_svg.returncode, 0, p_svg.stderr)
                svg_txt = svg_path.read_text(encoding="utf-8")
                self.assertIn("<svg", svg_txt)
                self.assertIn('<g id="circulation-paths">', svg_txt)

    def test_validate_cmu_grid_strict(self):
        bad = run_py("cad-floorplan-designer/scripts/validate_cmu_grid.py", ["--check-spans", "24' 5\"", "--strict", "--json"])
        self.assertEqual(bad.returncode, 1)
        good = run_py("cad-floorplan-designer/scripts/validate_cmu_grid.py", ["--check-spans", "24' 0\"", "--strict", "--json"])
        self.assertEqual(good.returncode, 0)


if __name__ == "__main__":
    unittest.main()
