#!/usr/bin/env python3
"""Dynamic Antigravity workflow for running a full local Paper2Project pass
across all studies in `research-hub`.

Designed for `run_workflow` (which provides `phase`, `log`, `agent`, `pipeline`,
`WORKSPACES`, `args`, and top-level `await`). Keep all helpers self-contained
here because `run_workflow` does not import sibling modules from Cwd.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration & Constants
# ---------------------------------------------------------------------------

ARGS = globals().get("args") or {}
WORKSPACES_TUPLE = globals().get("WORKSPACES") or ()


def _resolve_hub_dir() -> Path:
    if ARGS.get("hub_dir"):
        return Path(str(ARGS["hub_dir"])).resolve()
    cwd = Path.cwd().resolve()
    if (cwd / "RESEARCH_POLICY.md").is_file() and (cwd / "catalog/entities.json").is_file():
        return cwd
    for ws in WORKSPACES_TUPLE:
        w = Path(ws).resolve()
        if (w / "RESEARCH_POLICY.md").is_file() and (w / "catalog/entities.json").is_file():
            return w
        if (w / "research-hub/RESEARCH_POLICY.md").is_file():
            return (w / "research-hub").resolve()
    raise FileNotFoundError("Set hub_dir to the research-hub checkout")


HUB_DIR = _resolve_hub_dir()

RUN_DATE = str(ARGS.get("date", "2026-12-13"))
WORKSPACE_DIR = Path(ARGS.get("workspace_dir", Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share") / "paper2project-hub-20261213"))
P2P_DIR = Path(ARGS.get("paper2project_dir", str(HUB_DIR.parent / "paper2project"))).resolve()
REGISTRY_DIR = Path(ARGS.get("registry_dir", str(HUB_DIR.parent / "project-registry"))).resolve()
SKILLS_DIR = Path(ARGS.get("agent_skills_dir", str(HUB_DIR.parent / "agent-skills"))).resolve()

FILTER_STUDY_IDS = ARGS.get("study_ids")
BATCH_START = int(ARGS.get("batch_start", 0))
BATCH_LIMIT = ARGS.get("batch_limit")
RESUME = bool(ARGS.get("resume", True))
REUSE_DISCOVER = bool(ARGS.get("reuse_discover", False))
UPDATE_BACKLINKS = bool(ARGS.get("update_backlinks", True))

DISCOVER_MODEL = ARGS.get("discover_model", "flash")
ANALYST_MODEL = ARGS.get("analyst_model", None)
REVIEWER_MODEL = ARGS.get("reviewer_model", None)

ANALYST_AUTHOR = "p2p-analyst-agent"
REVIEWER_NAME = "p2p-independent-reviewer"

P2P_STATUSES = [
    "ANALYSIS_ONLY",
    "NOT_APPLICABLE",
    "EXPERIMENT_BLOCKED",
    "EXPERIMENT_FAILED",
    "REPRODUCED_BENEFIT_UNPROVEN",
    "BENEFIT_PENDING_REVIEW",
    "BENEFIT_CRITERIA_MET",
    "BENEFIT_DEMONSTRATED",
    "NEEDS_PROJECT_EVIDENCE",
    "MIXED_EVIDENCE",
    "STALE",
    "STALE_EVIDENCE",
    "EXPERIMENT_INCOMPLETE",
    "APPLICABILITY_PENDING_REVIEW",
    "ANALYSIS_REVIEW_REQUIRED",
]

NEGATIVE_ASSESSMENT_DECISIONS = {
    "NO_CONFIRMED_FIT",
    "NO_CURRENT_FIT",
    "REFERENCE_NO_TARGET",
    "DOCUMENTED_NO_FIT",
}

CURATED_FALLBACK_SHORTLISTS = {
    "kvtether": ["dsh-runtime", "HermesAgent", "Wiki_PG"],
    "random-attention": ["dsh", "bitvec-dsh", "deepseek-harness"],
    "avalanchebench": ["Wiki_PG", "sequential-rca", "AKUZ"],
    "adaptive-prompt-injection-swarms": ["dsh-runtime", "Harness", "agent-skills"],
    "github-actions-log-secret-scanning": ["agent-config", "dsh-paper2agent", "TelegramBot"],
    "mobileprobe": ["Harness", "dsh-runtime"],
    "tufazip": ["dsh-runtime", "TencentDB-Agent-Memory", "Wiki_PG"],
    "socktop": ["Wiki_PG", "akuz-schema-inventory", "HermesAgent"],
    "vaultui": ["agent-config", "Harness"],
    "depthline": ["dsh-runtime", "Harness"],
    "sentinel-x": ["sequential-rca", "dsh-runtime"],
    "9ns": ["free-router", "agent-config"],
    "bigtext": ["akuzlogparser", "Wiki_PG"],
    "lemonsees": ["Harness", "agent-config"],
    "skilldeck": ["agent-skills", "agent-config"],
    "awesome-codex-subagents": ["agent-skills", "agent-config"],
}

LOCAL_SOURCE_CHECKOUTS = {
    "gshell": {
        "runnable": True,
        "source_path": str(HUB_DIR.parent / "gshell-audit-20261127/source"),
        "input_path": str(HUB_DIR.parent / "gshell-audit-20261127/engine-input"),
        "revision": "4b5ca398a37af94fd36993a59dad4b4e99f8ea7c",
        "license": "MIT",
        "recommended_image": "docker.io/library/debian:latest",
        "kind": "reproduction",
        "baseline_argv": ["sh", "/input/run-arm.sh", "download"],
        "candidate_argv": ["sh", "/input/run-arm.sh", "sync-unchanged"],
        "expected_metrics": [
            {"name": "repeats", "path": "repeats", "comparison": "exact", "expected": {"baseline": 3, "candidate": 3}},
            {"name": "reported_bytes", "path": "reported_bytes", "comparison": "exact", "expected": {"baseline": 1048576, "candidate": 0}},
            {"name": "skipped", "path": "skipped", "comparison": "exact", "expected": {"baseline": 0, "candidate": 1}},
            {"name": "full_payload_reads", "path": "full_payload_reads", "comparison": "exact", "expected": {"baseline": 1, "candidate": 1}},
        ],
        "reference_method": "Deterministic 1 MiB synthetic SFTP transfer fixture across 3 repeats: baseline download transfers and reports 1048576 bytes (0 skipped); candidate sync-unchanged reports 0 bytes and 1 skip while still reading >= 3*1048576 SFTP bytes over the wire for remote hashing.",
        "notes": "Precompiled audit.test + run-arm.sh over pinned gshell source; measures SFTP unchanged sync vs full download (reproduction only, full payload read in both arms).",
    },
    "kvset": {
        "runnable": True,
        "source_path": str(HUB_DIR.parent / "dsh-paper2agent/experiments/kvset/repo/kv_cache_capacity_estimator"),
        "input_path": str(HUB_DIR.parent / "paper2project/examples/kvset-demo/traces"),
        "revision": "fab8ac99017e4ca6f22c811ee874b72a2e1a7296",
        "license": "MIT root LICENSE; Apache-2.0 source notices",
        "recommended_image": "localhost/dsh-paper2agent-kvset:pilot",
        "kind": "project_benefit",
        "baseline_argv": ["sh", "-c", "python3 src/token_ids_replay.py /input/baseline.jsonl --kv-bytes-per-token 10 --page-size 1 --capacities 60B --warm-up-percent 0 --out-format json > /output/result.json"],
        "candidate_argv": ["sh", "-c", "python3 src/token_ids_replay.py /input/candidate.jsonl --kv-bytes-per-token 10 --page-size 1 --capacities 60B --warm-up-percent 0 --out-format json > /output/result.json"],
        "expected_metrics": [
            {"name": "prefix_page_hits", "path": "results.0.page_hits", "comparison": "exact", "expected": {"baseline": 0, "candidate": 2}},
            {"name": "page_misses", "path": "results.0.page_misses", "comparison": "exact", "expected": {"baseline": 6, "candidate": 4}},
        ],
        "benefit": {"metric": "prefix_page_hits", "direction": "increase", "min_delta": 2, "guards": [{"metric": "page_misses", "op": "le", "value": 4}]},
        "reference_method": "Hand calculation for page-granular LRU prefix cache at 60B capacity (6 pages, 10B/token, page_size=1): baseline disjoint requests yield 0 page_hits and 6 page_misses; candidate shared-prefix requests yield 2 page_hits and 4 page_misses.",
        "notes": "Original KV cache capacity estimator repo + synthetic prefix ordering traces; supports full reference-bound project_benefit check.",
    },
    "paper2agent": {
        "runnable": False,
        "source_path": str(HUB_DIR.parent / "dsh-paper2agent/sources/upstream-paper2agent"),
        "input_path": None,
        "revision": "8c2d059",
        "license": "MIT",
        "recommended_image": "docker.io/library/python:3.15-slim",
        "kind": "reproduction",
        "notes": "Upstream Paper2Agent checkout (docs/prompts/scripts); requires external agent API / MCP tools not self-contained in offline Podman.",
    },
    "tencent-teamai-cli": {
        "runnable": False,
        "source_path": str(HUB_DIR.parent / "teamai-cli"),
        "input_path": None,
        "revision": None,
        "license": "Check LICENSE in checkout",
        "recommended_image": "docker.io/library/node:22",
        "kind": "reproduction",
        "notes": "Local TeamAI CLI fork checkout; no pinned offline Podman baseline-vs-candidate fixture/dependencies bundled.",
    },
}

# ---------------------------------------------------------------------------
# JSON Schemas for Workflow Agents
# ---------------------------------------------------------------------------

DISCOVER_SCHEMA = {
    "type": "object",
    "required": ["studies"],
    "properties": {
        "studies": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["study_id", "card_path", "catalog_study_path", "discovery_status", "priority"],
                "properties": {
                    "study_id": {"type": "string"},
                    "card_path": {"type": "string"},
                    "catalog_study_path": {"type": "string"},
                    "discovery_status": {"type": "string"},
                    "priority": {"type": "integer"},
                },
            },
        }
    },
}

ANALYST_SCHEMA = {
    "type": "object",
    "required": [
        "summary",
        "assessed_projects",
        "frozen_plan_summary_ru",
        "independent_reference_summary_ru",
        "acceptance_criteria_ru",
        "source_license",
        "source_revision",
    ],
    "properties": {
        "summary": {"type": "string"},
        "assessed_projects": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "project_id",
                    "relevance",
                    "rationale",
                    "missing_evidence",
                    "citations",
                    "claim_class",
                    "public_rationale_ru",
                    "limitations_ru",
                    "next_test_ru",
                ],
                "properties": {
                    "project_id": {"type": "string"},
                    "relevance": {"type": "string", "enum": ["candidate", "not_applicable", "needs_evidence"]},
                    "rationale": {"type": "string"},
                    "missing_evidence": {"type": "array", "items": {"type": "string"}},
                    "citations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["document_id", "start", "end", "quote", "claim"],
                            "properties": {
                                "document_id": {"type": "string"},
                                "start": {"type": "integer"},
                                "end": {"type": "integer"},
                                "quote": {"type": "string"},
                                "claim": {"type": "string"},
                            },
                        },
                    },
                    "claim_class": {"type": "string", "enum": ["VERIFIED", "AUTHOR_STATED", "HYPOTHESIS", "UNKNOWN"]},
                    "public_rationale_ru": {"type": "string"},
                    "limitations_ru": {"type": "string"},
                    "next_test_ru": {"type": "string"},
                },
            },
        },
        "blocker_reason": {"type": ["string", "null"]},
        "frozen_plan_summary_ru": {"type": "string"},
        "independent_reference_summary_ru": {"type": "string"},
        "acceptance_criteria_ru": {"type": "string"},
        "source_license": {"type": "string"},
        "source_revision": {"type": "string"},
    },
}

REVIEWER_SCHEMA = {
    "type": "object",
    "required": ["per_project", "overall_status", "reviewer_summary_ru"],
    "properties": {
        "per_project": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "project_id",
                    "review_decision",
                    "verify_experiment",
                    "paper2project_status",
                    "reviewer_notes_ru",
                    "add_backlink",
                ],
                "properties": {
                    "project_id": {"type": "string"},
                    "review_decision": {"type": "string", "enum": ["pass", "revise"]},
                    "verify_experiment": {"type": "boolean"},
                    "paper2project_status": {"type": "string"},
                    "reviewer_notes_ru": {"type": "string"},
                    "add_backlink": {"type": "boolean"},
                },
            },
        },
        "overall_status": {"type": "string"},
        "reviewer_summary_ru": {"type": "string"},
    },
}

# ---------------------------------------------------------------------------
# Generic Helpers
# ---------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path) -> dict | list:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: object, *, indent: int = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8")
    tmp.replace(path)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text.rstrip() + "\n", encoding="utf-8")
    tmp.replace(path)


def run_cmd(argv: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None, timeout: int = 120) -> subprocess.CompletedProcess:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(argv, cwd=str(cwd) if cwd else None, env=merged_env, capture_output=True, text=True, timeout=timeout)


def git_head(repo: Path) -> str:
    res = run_cmd(["git", "-C", str(repo), "rev-parse", "HEAD"])
    if res.returncode != 0:
        raise RuntimeError(f"git rev-parse HEAD failed in {repo}: {res.stderr}")
    return res.stdout.strip()


def resolve_p2p_cli() -> tuple[list[str], dict[str, str]]:
    venv_bin = P2P_DIR / ".venv/bin/paper2project"
    if venv_bin.exists() and os.access(venv_bin, os.X_OK):
        return [str(venv_bin)], {}
    return [sys.executable, "-m", "paper2project"], {"PYTHONPATH": str(P2P_DIR / "src")}


def sanitize_public_text(text: str) -> str:
    """Strip host paths, control characters, and pipe chars for Markdown tables."""
    cleaned = str(text or "").replace("\r", " ").replace("\n", " ")
    cleaned = re.sub(r"/var/home/[^\s`'\"),;]+", "<local-path>", cleaned)
    cleaned = re.sub(r"/home/[^\s`'\"),;]+", "<local-path>", cleaned)
    cleaned = cleaned.replace("|", "/")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def sanitize_public_prose(text: str) -> str:
    """Strip host paths from multi-line prose without collapsing newlines."""
    cleaned = str(text or "")
    cleaned = re.sub(r"/var/home/[^\s`'\"),;]+", "<local-path>", cleaned)
    cleaned = re.sub(r"/home/[^\s`'\"),;]+", "<local-path>", cleaned)
    return cleaned.strip()


def extract_public_project_summary(project_md: Path) -> tuple[str, str]:
    """Extract only safe high-level title + one-line description from PROJECT.md."""
    lines = project_md.read_text(encoding="utf-8", errors="replace").splitlines()
    title = project_md.parent.name
    purpose = ""
    for line in lines[:30]:
        s = line.strip()
        if s.startswith("# ") and title == project_md.parent.name:
            title = s[2:].strip()
        elif s and not s.startswith("#") and not s.startswith("-") and not s.startswith("|") and not purpose:
            purpose = sanitize_public_text(s)[:180]
    return title, purpose


def select_shortlist(
    study_id: str,
    study: dict,
    entities: dict,
    queue_map: dict,
    all_pids: list[str],
) -> list[str]:
    """Select 1..3 target project_ids deterministically for a paper2project job."""
    valid_pids = set(all_pids)
    selected: list[str] = []

    def add_pid(pid: str) -> None:
        if pid in valid_pids and pid not in selected and len(selected) < 3:
            selected.append(pid)

    # 1. Queue local_candidate_targets
    q_row = queue_map.get(study_id, {})
    for target in q_row.get("local_candidate_targets") or []:
        if isinstance(target, dict) and target.get("project"):
            add_pid(target["project"])

    # 2. Existing current assessments ordered by positive priority
    priority_rank = {
        "SHORTLIST": 0,
        "DOCUMENTED_CANDIDATE": 1,
        "CONDITIONAL_NEEDS_EVIDENCE": 2,
        "RESEARCH_CANDIDATE_TARGET_NOT_MEASURED": 3,
        "ARCHITECTURAL_REFERENCE_CANDIDATE": 4,
        "CONTROL_PLANE_REFERENCE": 5,
        "PROFILE_CANDIDATE_NOT_VALIDATED": 6,
        "CONDITIONAL_NEEDS_SOURCE_CODE": 7,
        "NEEDS_EVIDENCE": 8,
        "DEFERRED": 9,
    }
    cur_ids = {ca["assessment_id"] for ca in entities["current_assessments"] if ca["study_id"] == study_id}
    pos_rows = [
        a for a in entities["assessments"]
        if a["id"] in cur_ids and a["decision"] not in NEGATIVE_ASSESSMENT_DECISIONS
    ]
    pos_rows.sort(key=lambda a: (priority_rank.get(a["decision"], 50), a["project_id"]))
    for row in pos_rows:
        add_pid(row["project_id"])

    # 3. Curated shortlist for NO_DOCUMENTED_ASSESSMENT studies
    if not selected and study_id in CURATED_FALLBACK_SHORTLISTS:
        for pid in CURATED_FALLBACK_SHORTLISTS[study_id]:
            add_pid(pid)

    # 4. Card text mention scan
    if not selected:
        card_text = (HUB_DIR / study["card"]).read_text(encoding="utf-8", errors="replace")
        for pid in sorted(valid_pids, key=len, reverse=True):
            if re.search(rf"(?<![A-Za-z0-9_-]){re.escape(pid)}(?![A-Za-z0-9_-])", card_text):
                add_pid(pid)

    # 5. Deterministic domain fallback so job always has >=1 project
    if not selected:
        blob = (study["title"] + " " + study_id).lower()
        if any(k in blob for k in ("postgres", "sql", "db", "schema", "query", "dba")):
            for pid in ("Wiki_PG", "akuz-schema-inventory", "sequential-rca"):
                add_pid(pid)
        elif any(k in blob for k in ("skill", "prompt", "review", "eval", "bench")):
            for pid in ("agent-skills", "agent-config", "dsh-paper2agent"):
                add_pid(pid)
        else:
            for pid in ("dsh-runtime", "agent-config", "Harness"):
                add_pid(pid)

    return selected[:3]


def prepare_research_bundle(study_id: str, study: dict, bundle_dir: Path) -> list[str]:
    """Create a symlink-free directory with the study card and prior single-study reviews."""
    if bundle_dir.exists():
        shutil.rmtree(bundle_dir)
    bundle_dir.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []

    card_src = HUB_DIR / study["card"]
    shutil.copyfile(card_src, bundle_dir / "card.md")
    copied.append(study["card"])

    rev_dir = HUB_DIR / "reviews" / study_id
    if rev_dir.is_dir():
        candidates = sorted(
            p for p in rev_dir.iterdir()
            if p.is_file() and not p.is_symlink() and p.suffix == ".md" and p.name != f"{RUN_DATE}-paper2project.md"
        )
        # Keep up to 3 most recent single-study reviews to stay well inside 16 MiB & prompt limits
        for p in candidates[-3:]:
            dest_name = f"review-{p.name}"
            shutil.copyfile(p, bundle_dir / dest_name)
            copied.append(f"reviews/{study_id}/{p.name}")
    return copied


def build_job_context_file(app, job_id: str, out_path: Path, max_lines_per_doc: int = 350) -> dict:
    """Export line-numbered job documents into a readable JSON artifact for the analyst."""
    docs = app.docs(job_id)
    exported_docs = {}
    for doc_id, meta in sorted(docs.items()):
        lines = app.store.blob(meta["text"]).decode("utf-8", errors="replace").splitlines()
        numbered = [f"{i + 1}: {line}" for i, line in enumerate(lines[:max_lines_per_doc])]
        exported_docs[doc_id] = {
            "owner": meta["owner"],
            "owner_kind": meta["owner_kind"],
            "total_lines": len(lines),
            "shown_lines": len(numbered),
            "truncated": len(lines) > max_lines_per_doc,
            "numbered_text": "\n".join(numbered),
        }
    payload = {"job_id": job_id, "documents": exported_docs}
    write_json(out_path, payload)
    return payload


def build_inline_context_text(app, job_id: str) -> str:
    """Render compact line-numbered document excerpts for inline Analyst prompts."""
    docs = app.docs(job_id)
    chunks: list[str] = []
    for doc_id, meta in sorted(docs.items()):
        lines = app.store.blob(meta["text"]).decode("utf-8", errors="replace").splitlines()
        head_limit = 120 if meta["owner_kind"] == "research" else 90
        tail_limit = 25 if meta["owner_kind"] == "project" else 0
        chunks.append(f"=== DOCUMENT `{doc_id}` (owner={meta['owner']}, kind={meta['owner_kind']}, total_lines={len(lines)}) ===")
        if len(lines) <= head_limit + tail_limit:
            selected_indices = list(range(len(lines)))
        else:
            selected_indices = list(range(head_limit)) + [-1] + list(range(len(lines) - tail_limit, len(lines)))
        for idx in selected_indices:
            if idx == -1:
                chunks.append("... [omitted middle lines] ...")
            else:
                chunks.append(f"{idx + 1}: {lines[idx]}")
        chunks.append("")
    return "\n".join(chunks)


def align_citations(app, job_id: str, assessments: list[dict]) -> list[dict]:
    """Verify and deterministically align verbatim single-line citation ranges."""
    from paper2project.findings import quote_matches

    docs = app.docs(job_id)
    doc_lines: dict[str, list[str]] = {
        doc_id: app.store.blob(meta["text"]).decode("utf-8", errors="replace").splitlines()
        for doc_id, meta in docs.items()
    }
    aligned: list[dict] = []
    for item in assessments:
        pid = item["project_id"]
        new_citations: list[dict] = []
        for cit in item.get("citations", []):
            doc_id = cit.get("document_id", "")
            if doc_id not in doc_lines:
                # Try resolving shorthand document ID
                cand = [d for d, m in docs.items() if m["owner"] == pid or d.endswith(f":{doc_id}")]
                if len(cand) == 1:
                    doc_id = cand[0]
            lines = doc_lines.get(doc_id)
            if not lines:
                new_citations.append(cit)
                continue
            start = cit.get("start", 1)
            end = cit.get("end", start)
            quote = str(cit.get("quote", ""))
            if not quote_matches(lines, start, end, quote):
                cleaned_q = re.sub(r"^\d+:\s", "", quote).strip()
                if "\n" not in cleaned_q and len(cleaned_q) >= 8:
                    match_idx = next((i + 1 for i, l in enumerate(lines) if cleaned_q in l), None)
                    if match_idx is not None:
                        start = end = match_idx
                        quote = cleaned_q
            if "\n" not in quote and len(quote.strip()) < 8 and 1 <= start <= len(lines):
                quote = lines[start - 1]
                end = start
            fixed = {
                "document_id": doc_id,
                "start": int(start),
                "end": int(end),
                "quote": quote,
            }
            if cit.get("claim"):
                fixed["claim"] = str(cit["claim"]).strip() or "Supported passage"
            new_citations.append(fixed)
        aligned.append({
            "project_id": pid,
            "relevance": item["relevance"],
            "rationale": item["rationale"],
            "missing_evidence": item.get("missing_evidence", []),
            "citations": new_citations,
        })
    return aligned


def prepare_local_reference(sid: str, cfg: dict) -> tuple[Path, str]:
    """Compute source/input tree digests and write the Independent Reference JSON before execution."""
    from paper2project.execution import tree_hash

    src_tree = tree_hash(cfg["source_path"])
    inp_tree = tree_hash(cfg["input_path"]) if cfg.get("input_path") else None
    ref_obj = {
        "schema": 1,
        "method": cfg["reference_method"],
        "source_tree": src_tree["sha256"],
        "input_tree": inp_tree["sha256"] if inp_tree else None,
        "expected": {m["name"]: m["expected"] for m in cfg["expected_metrics"]},
    }
    ref_path = WORKSPACE_DIR / "references" / f"{sid}-ref.json"
    write_json(ref_path, ref_obj)
    return ref_path, sha256_file(ref_path)


def run_verified_local_experiment(app, job_id: str, sid: str, target_p2p_pid: str, cfg: dict) -> dict:
    """Register and execute an offline rootless Podman experiment via Paper2Project."""
    plan = {
        "kind": cfg["kind"],
        "project_id": target_p2p_pid,
        "image": cfg["recommended_image"],
        "source": {
            "path": cfg["source_path"],
            "revision": cfg["revision"],
            "license": cfg["license"],
        },
        "arms": {
            "baseline": cfg["baseline_argv"],
            "candidate": cfg["candidate_argv"],
        },
        "metrics": cfg["expected_metrics"],
        "limits": {"timeout": 120, "memory_mb": 1024, "cpus": 2, "pids": 128},
    }
    if cfg.get("input_path"):
        plan["input"] = {"path": cfg["input_path"]}
    if cfg["kind"] == "project_benefit":
        plan["benefit"] = cfg["benefit"]
        plan["reference"] = f"{sid}-ref.json"

    plan_path = WORKSPACE_DIR / "plans" / f"{sid}.json"
    write_json(plan_path, plan)
    exp = app.add_experiment(job_id, plan)
    run_res = app.run_experiment(job_id, exp["id"])
    return {"experiment": exp, "run": run_res, "plan_path": str(plan_path)}


def extract_run_receipts(app, job_id: str) -> list[dict]:
    """Collect full sealed experiment run metadata and SHA-256 digests from App store."""
    job = app.store.get("job", job_id)
    exps = [e for e in app.store.list("experiment") if e["job_id"] == job_id]
    runs_all = [r for r in app.store.list("run", insertion_order=True) if r["job_id"] == job_id]
    out = []
    for exp in exps:
        plan = app.store.json(exp["plan"])
        exp_runs = [r for r in runs_all if r["experiment_id"] == exp["id"]]
        run_items = []
        for r in exp_runs:
            arms_summary = {}
            for arm_name, rec in (r.get("arms") or {}).items():
                result_obj = app.store.json(rec["result"]) if rec.get("result") else None
                arms_summary[arm_name] = {
                    "exit_code": rec.get("exit_code"),
                    "timed_out": rec.get("timed_out"),
                    "error": rec.get("error"),
                    "seconds": rec.get("seconds"),
                    "result_json": result_obj,
                    "result_sha256": rec.get("result_sha256"),
                    "stdout_sha256": rec.get("stdout_sha256"),
                    "stderr_sha256": rec.get("stderr_sha256"),
                    "output_files": rec.get("output_files"),
                }
            run_items.append({
                "run_id": r["id"],
                "status": r.get("status"),
                "reason": r.get("reason"),
                "image_id": r.get("image_id"),
                "started_at": r.get("started_at"),
                "finished_at": r.get("finished_at"),
                "reproduced": r.get("reproduced"),
                "benefit": r.get("benefit"),
                "checks": r.get("checks"),
                "sealed_sha256": r.get("sealed"),
                "arms": arms_summary,
            })
        out.append({
            "experiment_id": exp["id"],
            "project_id": exp["project_id"],
            "kind": exp["kind"],
            "plan_sha256": exp["plan"],
            "image": plan.get("image"),
            "source_revision": (plan.get("source") or {}).get("revision"),
            "source_license": (plan.get("source") or {}).get("license"),
            "head_matches": bool(exp.get("head_matches")),
            "source_tree": exp.get("source_tree"),
            "input_tree": exp.get("input_tree"),
            "reference_sha256": exp.get("reference_sha256"),
            "current_analysis": exp.get("analysis") == job.get("analysis"),
            "runs": run_items,
        })
    return out


def compute_overall_status(report_projects: list[dict], experiment_ran: bool, blocker_reason: str | None) -> str:
    decisions = [p["decision"] for p in report_projects]
    precedence = [
        "BENEFIT_DEMONSTRATED",
        "BENEFIT_CRITERIA_MET",
        "BENEFIT_PENDING_REVIEW",
        "REPRODUCED_BENEFIT_UNPROVEN",
        "EXPERIMENT_FAILED",
        "MIXED_EVIDENCE",
        "EXPERIMENT_BLOCKED",
        "EXPERIMENT_INCOMPLETE",
        "STALE_EVIDENCE",
        "STALE",
        "ANALYSIS_REVIEW_REQUIRED",
        "APPLICABILITY_CONFLICT",
        "EXPERIMENT_NOT_RUN",
        "ANALYSIS_ONLY",
        "NEEDS_PROJECT_EVIDENCE",
        "APPLICABILITY_PENDING_REVIEW",
        "NOT_APPLICABLE",
    ]
    for status in precedence:
        if status in decisions:
            return status
    if decisions:
        return decisions[0]
    return "EXPERIMENT_BLOCKED" if (blocker_reason and not experiment_ran) else "ANALYSIS_ONLY"


def source_decision_and_evidence(p2p_decision: str) -> tuple[str, str, str]:
    """Return (source_decision, evidence, entity_model_decision) strictly compliant with entity-model.mjs."""
    if p2p_decision == "NOT_APPLICABLE":
        return "NO_DIRECT_FIT", "PAPER2PROJECT_NOT_APPLICABLE", "DOCUMENTED_NO_FIT"
    if p2p_decision in {"ANALYSIS_ONLY", "NEEDS_PROJECT_EVIDENCE", "EXPERIMENT_BLOCKED", "APPLICABILITY_PENDING_REVIEW"}:
        tag = f"PAPER2PROJECT_{p2p_decision}"
        return f"DEFERRED / {tag}", tag, "DEFERRED"
    tag = f"PAPER2PROJECT_{p2p_decision}"
    return tag, tag, "DOCUMENTED_CANDIDATE"


def upsert_structure_doc(structure: dict, *, to: str, title: str, kind: str, date: str) -> None:
    docs = structure["documents"]
    for doc in docs:
        if doc.get("to") == to:
            doc["title"] = title
            doc["kind"] = kind
            doc["date"] = date
            return
    docs.append({"from": None, "to": to, "title": title, "kind": kind, "date": date})


def update_catalog_files(
    *,
    study_id: str,
    study_title: str,
    review_rel_path: str,
    review_lines: list[str],
    table_line_by_pid: dict[str, tuple[int, str, str, str, str, str, str, str]],
    result_rel_path: str,
    overall_status: str,
    experiment_ran: bool,
    experiment_receipts: list[dict],
    reviewer_summary_ru: str,
    blocker_reason: str | None,
) -> None:
    """Update catalog/structure.json and catalog/entities.json without mutating historical records."""
    structure_path = HUB_DIR / "catalog/structure.json"
    entities_path = HUB_DIR / "catalog/entities.json"
    structure = read_json(structure_path)
    entities = read_json(entities_path)

    # 1. Update structure.json
    upsert_structure_doc(
        structure,
        to=review_rel_path,
        title=f"{study_title} — Paper2Project ({RUN_DATE})",
        kind="review",
        date=RUN_DATE,
    )
    upsert_structure_doc(
        structure,
        to=result_rel_path,
        title=f"{study_title} — Paper2Project result ({RUN_DATE})",
        kind="data",
        date=RUN_DATE,
    )

    # 2. Update entities.json (append/update ONLY our new 2026-12-13 review/experiment/assessments)
    study_rec = next(s for s in entities["studies"] if s["id"] == study_id)
    version_ids = [v["id"] for v in entities["versions"] if v["study_id"] == study_id]

    cur_rev = next((r for r in entities["reviews"] if r["id"] == study_rec["current_review_id"]), None)
    inherited_coverage = cur_rev["source_coverage"] if cur_rev else "PARTIAL_SOURCE_REVIEW"

    review_id = f"{study_id}-{RUN_DATE.replace('-', '')}-paper2project"
    limitations_text = sanitize_public_text(reviewer_summary_ru)
    if blocker_reason and not experiment_ran:
        limitations_text = f"{limitations_text} Blocker: {sanitize_public_text(blocker_reason)}."
    if not limitations_text:
        limitations_text = "Paper2Project local pass; see review document for frozen snapshot scope and limitations."

    new_review = {
        "id": review_id,
        "study_ids": [study_id],
        "version_ids": version_ids,
        "date": RUN_DATE,
        "document": review_rel_path,
        "source_coverage": inherited_coverage,
        "limitations": limitations_text,
        "supersedes": None,
    }
    entities["reviews"] = [r for r in entities["reviews"] if r["id"] != review_id] + [new_review]

    # Add Experiment entity if an offline Podman experiment executed
    if experiment_ran and experiment_receipts:
        exp_id = f"{study_id}-{RUN_DATE.replace('-', '')}-paper2project-lab"
        latest_run = None
        for er in experiment_receipts:
            if er.get("runs"):
                latest_run = er["runs"][-1]
        run_status = (latest_run or {}).get("status", "OBSERVED")
        mapped_result = {
            "PASS": "PASS",
            "FAIL": "FAIL",
            "BLOCKED": "BLOCKED",
        }.get(run_status, "OBSERVED")
        if mapped_result == "PASS" and overall_status == "REPRODUCED_BENEFIT_UNPROVEN":
            mapped_result = "PASS"
        new_exp = {
            "id": exp_id,
            "study_ids": [study_id],
            "review_id": review_id,
            "environment": "ISOLATED_INTEGRATION" if any(er.get("head_matches") for er in experiment_receipts) else "SYNTHETIC",
            "result": mapped_result,
            "scope": f"Offline rootless Podman (network=none) Baseline vs Candidate execution via Paper2Project; overall status {overall_status}.",
            "limitations": sanitize_public_text(reviewer_summary_ru) or "Bounded offline fixture evaluation; does not imply production approval.",
            "artifacts": [result_rel_path],
        }
        entities["experiments"] = [e for e in entities["experiments"] if e["id"] != exp_id] + [new_exp]

    # Add documentary assessments ONLY if this study has 0 prior historical assessments
    today_prefix = f"{study_id}-{RUN_DATE.replace('-', '')}-p2p-"
    historical_assessments = [
        a for a in entities["assessments"]
        if a["study_id"] == study_id and not a["id"].startswith(today_prefix)
    ]
    if not historical_assessments and table_line_by_pid:
        entities["assessments"] = [
            a for a in entities["assessments"]
            if not (a["study_id"] == study_id and a["id"].startswith(today_prefix))
        ]
        entities["current_assessments"] = [
            ca for ca in entities["current_assessments"]
            if not (ca["study_id"] == study_id and ca["assessment_id"].startswith(today_prefix))
        ]
        valid_pids = {p["id"] for p in entities["projects"]}
        added_any = False
        for pid, (line_no, line_text, src_dec, evidence, dec_enum, reason_ru, lim_ru, next_ru) in table_line_by_pid.items():
            if pid not in valid_pids:
                continue
            aid = f"{today_prefix}{pid}"
            assess_obj = {
                "id": aid,
                "study_id": study_id,
                "project_id": pid,
                "review_id": review_id,
                "date": RUN_DATE,
                "decision": dec_enum,
                "evidence": evidence,
                "reason": reason_ru,
                "limitations": lim_ru,
                "next_test": next_ru,
                "project_revision": None,
                "project_card_sha256": None,
                "unknown_reason": "Paper2Project profile snapshot check only; target repository HEAD/code seam not edited or independently verified in this pass.",
                "source_document": review_rel_path,
                "source_line": line_no,
                "source_excerpt": line_text,
                "source_decision": src_dec,
                "supersedes": None,
            }
            entities["assessments"].append(assess_obj)
            entities["current_assessments"].append({
                "study_id": study_id,
                "project_id": pid,
                "assessment_id": aid,
            })
            added_any = True
        if added_any and study_rec["fit_coverage"] == "NO_DOCUMENTED_ASSESSMENT":
            study_rec["fit_coverage"] = "PARTIAL"

    # Keep linked_materials on study_rec untouched if study is in frozen 2026-11-09 basis!
    write_json(structure_path, structure, indent=2)
    write_json(entities_path, entities, indent=2)


def _clip_words(text: str, limit: int) -> str:
    clean = sanitize_public_text(text)
    if len(clean) <= limit:
        return clean
    clipped = clean[:limit].rsplit(" ", 1)[0].rstrip(".,;:- ")
    return clipped + "…" if clipped else clean[:limit]


def update_registry_backlinks(
    *,
    study_id: str,
    study_title: str,
    review_rel_path: str,
    backlinks: list[dict],
) -> list[str]:
    """Update ONLY `## Связанные исследования (предварительный подбор)` in matched PROJECT.md files."""
    if not UPDATE_BACKLINKS or not backlinks:
        return []
    updated: list[str] = []
    heading = "## Связанные исследования (предварительный подбор)"
    hub_url = f"https://github.com/Artemedi/research-hub/blob/main/{review_rel_path}"

    for entry in backlinks:
        pid = entry["project_id"]
        matches = list((REGISTRY_DIR / "projects").glob(f"*/{pid}/PROJECT.md"))
        if len(matches) != 1:
            continue
        p_md = matches[0]
        raw = p_md.read_text(encoding="utf-8")
        if hub_url in raw:
            if pid not in updated:
                updated.append(pid)
            continue

        status = entry["paper2project_status"]
        rationale = _clip_words(entry["public_rationale_ru"], 180)
        next_test = _clip_words(entry["next_test_ru"], 140)
        bullet = f"- [{study_title} ({RUN_DATE})]({hub_url}) — `{status}`; {rationale} Следующий шаг: {next_test}"

        lines = raw.splitlines()
        idx = next((i for i, l in enumerate(lines) if l.strip() == heading), None)
        if idx is None:
            if lines and lines[-1].strip():
                lines.append("")
            lines.extend([heading, "", bullet])
        else:
            # Insert at end of this section (just before next `## ` heading or EOF)
            insert_at = len(lines)
            for j in range(idx + 1, len(lines)):
                if lines[j].startswith("## "):
                    insert_at = j
                    break
            while insert_at > idx + 1 and not lines[insert_at - 1].strip():
                insert_at -= 1
            lines.insert(insert_at, bullet)
        p_md.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        updated.append(pid)
    return updated


def render_review_markdown(
    *,
    study: dict,
    entities: dict,
    analyst: dict,
    reviewer: dict,
    report_json: dict,
    report_sha256: str,
    experiment_receipts: list[dict],
    overall_status: str,
    registry_rev: str,
    hub_rev: str,
    p2p_rev: str,
    result_rel_path: str,
    p2p_to_reg: dict[str, str] | None = None,
) -> tuple[str, dict[str, tuple[int, str, str, str, str, str, str, str]]]:
    p2p_to_reg = p2p_to_reg or {}
    sid = study["id"]
    versions = [v for v in entities["versions"] if v["study_id"] == sid]
    cur_rev = next((r for r in entities["reviews"] if r["id"] == study["current_review_id"]), None)
    prior_doc = cur_rev["document"] if cur_rev else study["card"]

    lines = [
        f"# {study['title']} — оценка применимости Paper2Project ({RUN_DATE})",
        "",
        f"- Карточка источника: [{sid}](../../{study['card']})",
        f"- Предшествующий обзор в каталоге: [{cur_rev['id'] if cur_rev else 'card'}](../../{prior_doc})",
        f"- Машинный результат: [paper2project JSON](../../{result_rel_path})",
        f"- Первоисточник: {study['primary_url']}",
        f"- Итоговый статус Paper2Project: `{overall_status}`",
        "",
        "## Снапшоты и входные хэши",
        "",
        f"- `research-hub` HEAD: `{hub_rev}`",
        f"- `project-registry` HEAD: `{registry_rev}`",
        f"- `paper2project` HEAD: `{p2p_rev}`",
        f"- `job_id`: `{report_json['job_id']}`",
        f"- `research_snapshot`: `{report_json['snapshots']['research']['snapshot']}`",
        f"- `analysis_author`: `{report_json.get('analysis_author')}`",
        f"- `local_report_sha256`: `{report_sha256}`",
        f"- Лицензия источника: {sanitize_public_prose(analyst.get('source_license', 'не указана'))}",
        f"- Зафиксированная ревизия источника: `{sanitize_public_text(analyst.get('source_revision', 'unknown'))}`",
        "- Версии в каталоге: " + (", ".join(f"`{v['ref'] or v['unknown_reason']}` ({v['url']})" for v in versions) or "нет"),
        "- Проектные снапшоты (SHA-256):",
    ]
    for p in report_json["snapshots"]["projects"]:
        disp_pid = p2p_to_reg.get(p["id"], p["id"])
        lines.append(f"  - `{disp_pid}` (p2p `{p['id']}`): snapshot `{p['snapshot']}` (rev {p['revision']})")

    lines.extend([
        "",
        "## Зафиксированный план и независимый эталон (до запуска)",
        "",
        f"- **План эксперимента:** {sanitize_public_prose(analyst.get('frozen_plan_summary_ru', ''))}",
        f"- **Независимый эталон:** {sanitize_public_prose(analyst.get('independent_reference_summary_ru', ''))}",
        f"- **Критерии приёмки и guards:** {sanitize_public_prose(analyst.get('acceptance_criteria_ru', ''))}",
    ])
    if analyst.get("independent_reference_sha256"):
        lines.append(f"- **SHA-256 файла эталона:** `{analyst['independent_reference_sha256']}`")

    lines.extend([
        "",
        "## Офлайн-эксперимент (rootless Podman, network=none)",
        "",
    ])
    if experiment_receipts:
        for er in experiment_receipts:
            lines.append(f"- Эксперимент `{er['experiment_id']}` (project `{er['project_id']}`, kind `{er['kind']}`, image `{er.get('image')}`):")
            lines.append(f"  - `plan_sha256`: `{er['plan_sha256']}`, `head_matches`: `{er['head_matches']}`")
            lines.append(f"  - `source_tree` SHA-256: `{(er.get('source_tree') or {}).get('sha256')}`")
            if er.get("input_tree"):
                lines.append(f"  - `input_tree` SHA-256: `{er['input_tree'].get('sha256')}`")
            if er.get("reference_sha256"):
                lines.append(f"  - `reference_sha256`: `{er['reference_sha256']}`")
            for r in er.get("runs") or []:
                lines.append(f"  - Прогон `{r['run_id']}`: status `{r['status']}`, reproduced `{r.get('reproduced')}`, image_id `{r.get('image_id')}`, sealed `{r.get('sealed_sha256')}`")
                if r.get("reason"):
                    lines.append(f"    - Причина: {sanitize_public_prose(r['reason'])}")
                for arm_name, rec in (r.get("arms") or {}).items():
                    lines.append(
                        f"    - Arm `{arm_name}`: exit `{rec.get('exit_code')}`, "
                        f"`result_sha256`: `{rec.get('result_sha256')}`, "
                        f"`stdout_sha256`: `{rec.get('stdout_sha256')}`, "
                        f"seconds: `{rec.get('seconds')}`"
                    )
                if r.get("checks"):
                    passed_cnt = sum(1 for c in r["checks"] if c.get("passed"))
                    lines.append(f"    - Проверки метрик: `{passed_cnt}/{len(r['checks'])}` passed")
                if r.get("benefit"):
                    b = r["benefit"]
                    lines.append(f"    - Benefit check (`{b.get('metric')}`): met=`{b.get('met')}`, delta=`{b.get('delta')}` (min `{b.get('min_delta')}`)")
    else:
        blocker = sanitize_public_prose(analyst.get("blocker_reason") or "Локальный исходник автора / контейнерный harness или целевой датасет отсутствует.")
        lines.append(f"- Эксперимент не запускался (`NOT_RUN` / `{overall_status}`): {blocker}")

    lines.extend([
        "",
        "## Независимое ревью",
        "",
        f"- Ревьюер: `{REVIEWER_NAME}` (изолированный read-only агент `research`)",
        f"- Заключение: {sanitize_public_prose(reviewer.get('reviewer_summary_ru', ''))}",
        "",
        "## Матрица исследование → проекты",
        "",
        "| Исследование | Целевой проект | Причина соответствия по PROJECT.md | Ограничения | Следующий минимальный тест | Статус доказательности |",
        "| --- | --- | --- | --- | --- | --- |",
    ])

    a_map: dict[str, dict] = {}
    for a in analyst.get("assessed_projects", []):
        k = a["project_id"]
        a_map[k] = a
        a_map[p2p_to_reg.get(k, k)] = a
    r_map: dict[str, dict] = {}
    for r in reviewer.get("per_project", []):
        k = r["project_id"]
        r_map[k] = r
        r_map[p2p_to_reg.get(k, k)] = r
    table_meta: dict[str, tuple[int, str, str, str, str, str, str, str]] = {}

    for p_out in report_json.get("projects", []):
        p2p_pid = p_out["project_id"]
        pid = p2p_to_reg.get(p2p_pid, p2p_pid)
        a_row = a_map.get(pid) or a_map.get(p2p_pid) or {}
        r_row = r_map.get(pid) or r_map.get(p2p_pid) or {}
        p2p_dec = p_out["decision"]
        src_dec, evidence_tok, entity_dec = source_decision_and_evidence(p2p_dec)
        claim_cls = a_row.get("claim_class", "HYPOTHESIS")
        reason_ru = sanitize_public_text(a_row.get("public_rationale_ru") or p_out.get("explanation") or "") or "Соответствие оценено по профилю проекта и цитатам источника."
        lim_ru = sanitize_public_text(a_row.get("limitations_ru") or r_row.get("reviewer_notes_ru") or "") or "Проектный исходный код не изменялся."
        next_ru = sanitize_public_text(a_row.get("next_test_ru") or "") or "Зафиксировать target source seam и офлайн-эталон."
        status_cell = f"{src_dec} ({claim_cls})" if src_dec != evidence_tok else f"{src_dec} ({claim_cls})"
        if src_dec == "NO_DIRECT_FIT":
            status_cell = f"NO_DIRECT_FIT / {evidence_tok} ({claim_cls})"
        row_text = (
            f"| [{sanitize_public_text(study['title'])}](../../{study['card']}) "
            f"| [{pid}](../../projects/{pid}.md) "
            f"| {reason_ru} "
            f"| {lim_ru} "
            f"| {next_ru} "
            f"| {status_cell} |"
        )
        lines.append(row_text)
        table_meta[pid] = (0, row_text, src_dec, evidence_tok, entity_dec, reason_ru, lim_ru, next_ru)

    lines.extend([
        "",
        "## Ограничения",
        "",
        "- Публичный архив не содержит текстов или исходников приватных карточек `project-registry`.",
        "- Положительный статус `paper2project` относится исключительно к проверенному снапшоту и объявленным входам, а не к production-развёртыванию.",
    ])

    final_text = "\n".join(lines).rstrip() + "\n"
    final_lines = final_text.splitlines()
    for pid, meta_tuple in list(table_meta.items()):
        _, row_text, src_dec, evidence_tok, entity_dec, reason_ru, lim_ru, next_ru = meta_tuple
        real_line_no = final_lines.index(row_text) + 1
        table_meta[pid] = (real_line_no, row_text, src_dec, evidence_tok, entity_dec, reason_ru, lim_ru, next_ru)

    return final_text, table_meta


# ---------------------------------------------------------------------------
# Main Asynchronous Workflow
# ---------------------------------------------------------------------------

async def main() -> None:
    p2p_cmd, p2p_env = resolve_p2p_cli()

    # =======================================================================
    # PHASE 1: Prepare & Doctor
    # =======================================================================
    phase("Prepare & Doctor")
    log(f"Workspace: {WORKSPACE_DIR}")
    log(f"Research Hub: {HUB_DIR}")

    policy_files = [
        "AGENTS.md",
        "RESEARCH_POLICY.md",
        "docs/architecture.md",
        ".agents/skills/research-swarm-orchestrator/SKILL.md",
    ]
    policy_hashes = {}
    for rel_p in policy_files:
        fp = HUB_DIR / rel_p
        if not fp.is_file():
            raise SystemExit(f"Required policy file missing: {fp}")
        policy_hashes[rel_p] = sha256_file(fp)
    log(f"Policy files verified: {len(policy_hashes)} files hashed")

    selftest_res = run_cmd([*p2p_cmd, "selftest"], env=p2p_env, timeout=60)
    if selftest_res.returncode != 0:
        raise SystemExit(f"paper2project selftest failed:\n{selftest_res.stdout}\n{selftest_res.stderr}")
    selftest_json = json.loads(selftest_res.stdout)
    if selftest_json.get("status") != "PASS":
        raise SystemExit(f"paper2project selftest did not PASS: {selftest_json}")
    log(f"paper2project selftest: {selftest_json['status']} ({len(selftest_json.get('steps', []))} steps)")

    doctor_res = run_cmd([*p2p_cmd, "doctor"], env=p2p_env, timeout=60)
    if doctor_res.returncode != 0:
        raise SystemExit(f"paper2project doctor failed:\n{doctor_res.stdout}\n{doctor_res.stderr}")
    doctor_json = json.loads(doctor_res.stdout)
    if "podman" not in str(doctor_json.get("container_runtime", "")).lower() or "unavailable" in str(doctor_json.get("container_runtime", "")).lower():
        raise SystemExit(f"Podman unavailable according to doctor: {doctor_json}")

    rootless_res = run_cmd(["podman", "info", "--format", "{{.Host.Security.Rootless}}"], timeout=30)
    if rootless_res.returncode != 0 or rootless_res.stdout.strip() != "true":
        raise SystemExit(f"Rootless Podman check failed: rc={rootless_res.returncode} out={rootless_res.stdout!r} err={rootless_res.stderr!r}")

    images_res = run_cmd(["podman", "images", "--format", "{{.Repository}}:{{.Tag}} {{.Id}}"], timeout=30)
    if images_res.returncode != 0 or not images_res.stdout.strip():
        raise SystemExit(f"No local Podman images found: {images_res.stderr}")
    local_images = [line.strip() for line in images_res.stdout.splitlines() if line.strip()]

    smoke_res = run_cmd(
        [
            "podman", "run", "--rm", "--pull=never", "--network=none", "--read-only",
            "--cap-drop=ALL", "--security-opt=no-new-privileges",
            "docker.io/library/python:3.15-slim", "python3", "-c", "print('podman_ok')",
        ],
        timeout=30,
    )
    if smoke_res.returncode != 0 or "podman_ok" not in smoke_res.stdout:
        raise SystemExit(f"Offline Podman smoke test failed: {smoke_res.stderr or smoke_res.stdout}")
    log(f"Rootless Podman verified ({len(local_images)} local images; offline smoke test OK)")

    # Import paper2project Python API
    sys.path.insert(0, str(P2P_DIR / "src"))
    from paper2project.core import App  # noqa: E402
    from paper2project.store import slug as p2p_slug  # noqa: E402

    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
    app = App(str(WORKSPACE_DIR))

    hub_rev = git_head(HUB_DIR)
    p2p_rev = git_head(P2P_DIR)
    registry_rev = git_head(REGISTRY_DIR)
    skills_rev = git_head(SKILLS_DIR)
    log(f"Pinned revisions: hub={hub_rev[:8]} p2p={p2p_rev[:8]} reg={registry_rev[:8]} skills={skills_rev[:8]}")

    # Materialize immutable registry snapshots from committed HEAD (`registry_rev`) so later backlinks never make jobs STALE
    reg_snap_root = WORKSPACE_DIR / "registry-snapshots" / registry_rev
    existing_projects = {p["id"]: p for p in app.store.list("project")}
    project_md_paths = sorted((REGISTRY_DIR / "projects").glob("*/*/PROJECT.md"))
    catalog_index = []
    reg_to_p2p: dict[str, str] = {}
    p2p_to_reg: dict[str, str] = {}
    imported_count = 0
    for p_md in project_md_paths:
        reg_pid = p_md.parent.name
        p2p_pid = p2p_slug(reg_pid)
        if p2p_pid in p2p_to_reg and p2p_to_reg[p2p_pid] != reg_pid:
            raise SystemExit(f"Slug collision: {reg_pid} vs {p2p_to_reg[p2p_pid]} -> {p2p_pid}")
        reg_to_p2p[reg_pid] = p2p_pid
        p2p_to_reg[p2p_pid] = reg_pid
        category = p_md.parent.parent.name
        rel_reg_path = p_md.relative_to(REGISTRY_DIR).as_posix()
        snap_md = reg_snap_root / reg_pid / "PROJECT.md"
        if not snap_md.is_file():
            snap_md.parent.mkdir(parents=True, exist_ok=True)
            show_res = run_cmd(["git", "-C", str(REGISTRY_DIR), "show", f"{registry_rev}:{rel_reg_path}"])
            if show_res.returncode == 0 and show_res.stdout:
                snap_md.write_text(show_res.stdout, encoding="utf-8")
            else:
                shutil.copyfile(p_md, snap_md)
        title, purpose = extract_public_project_summary(snap_md)
        catalog_index.append({
            "project_id": reg_pid,
            "p2p_id": p2p_pid,
            "category": category,
            "title": title,
            "public_purpose": purpose,
        })
        payload_hash = sha256_file(snap_md)
        old = existing_projects.get(p2p_pid)
        need_import = old is None
        if not need_import:
            snap_docs = app.store.json(old["snapshot"]).get("documents", [])
            if not snap_docs or snap_docs[0].get("sha256") != payload_hash:
                need_import = True
        if need_import:
            app.import_projects(str(snap_md), layout="single", name=reg_pid, project_id=p2p_pid)
            imported_count += 1
    write_json(WORKSPACE_DIR / "project-catalog-index.json", {"registry_revision": registry_rev, "projects": catalog_index})
    log(f"Projects synced: {len(project_md_paths)} total ({imported_count} newly imported/updated)")

    # =======================================================================
    # PHASE 2: Discover (using type_name="research", model=DISCOVER_MODEL)
    # =======================================================================
    phase("Discover")
    entities = read_json(HUB_DIR / "catalog/entities.json")
    structure = read_json(HUB_DIR / "catalog/structure.json")
    ledger = read_json(HUB_DIR / "data/results/research-portfolio/2026-11-09-closure-ledger.json")
    queue = read_json(HUB_DIR / "data/results/research-portfolio/2026-11-25-paper2project-queue.json")

    ledger_map = {row["study_id"]: row["closure_status"] for row in ledger.get("studies", [])}
    queue_map = {row["id"]: row for row in queue.get("main_studies", [])}
    reviews_by_id = {r["id"]: r for r in entities.get("reviews", [])}
    exp_counts: dict[str, int] = {}
    for e in entities.get("experiments", []):
        for sid in e.get("study_ids", []):
            exp_counts[sid] = exp_counts.get(sid, 0) + 1

    inventory_items = []
    compact_lines = []
    for s in entities["studies"]:
        sid = s["id"]
        cur_rev = reviews_by_id.get(s.get("current_review_id"), {})
        l_status = ledger_map.get(sid, "NOT_IN_LEDGER")
        q_row = queue_map.get(sid, {})
        existing_p2p = sorted(
            str(p.relative_to(HUB_DIR))
            for p in (HUB_DIR / "data/results" / sid).glob("*paper2project*.json")
        ) if (HUB_DIR / "data/results" / sid).is_dir() else []

        if s["fit_coverage"] == "NO_DOCUMENTED_ASSESSMENT":
            d_status = "NO_ANALYSIS"
            prio = 1
        elif l_status in ("OPEN_EVIDENCE_ADJUDICATION", "BLOCKED"):
            d_status = "APPLICABILITY_PENDING_REVIEW"
            prio = 1
        elif sid in LOCAL_SOURCE_CHECKOUTS:
            d_status = "EXPERIMENT_INCOMPLETE" if not existing_p2p else "BENEFIT_PENDING_REVIEW"
            prio = 2
        elif exp_counts.get(sid, 0) == 0:
            d_status = "APPLICABILITY_PENDING_REVIEW"
            prio = 2
        else:
            d_status = "STALE_EVIDENCE"
            prio = 3

        item = {
            "study_id": sid,
            "card_path": s["card"],
            "catalog_study_path": f"catalog/studies/{sid}.md",
            "fit_coverage": s["fit_coverage"],
            "ledger_status": l_status,
            "queue_action": q_row.get("action"),
            "exp_count": exp_counts.get(sid, 0),
            "existing_p2p": existing_p2p,
            "local_checkout": sid in LOCAL_SOURCE_CHECKOUTS,
            "discovery_status": d_status,
            "priority": prio,
        }
        inventory_items.append(item)
        compact_lines.append(
            f"{prio} | {sid} | {d_status} | cov={s['fit_coverage']} | ledger={l_status} | "
            f"exp={exp_counts.get(sid, 0)} | local={sid in LOCAL_SOURCE_CHECKOUTS} | "
            f"card={s['card']} | cat=catalog/studies/{sid}.md"
        )

    inventory_items.sort(key=lambda x: (x["priority"], x["study_id"]))
    inventory_json_path = WORKSPACE_DIR / "catalog-inventory.json"
    inventory_txt_path = WORKSPACE_DIR / "catalog-inventory-lines.txt"
    discovered_cache_path = WORKSPACE_DIR / "discovered-order.json"
    write_json(inventory_json_path, {"total": len(inventory_items), "studies": inventory_items})
    write_text(inventory_txt_path, "\n".join(compact_lines))

    inv_by_id = {it["study_id"]: it for it in inventory_items}
    if REUSE_DISCOVER and discovered_cache_path.is_file():
        cached_order = read_json(discovered_cache_path)
        ordered_targets = [inv_by_id[row["study_id"]] for row in cached_order if row.get("study_id") in inv_by_id]
        if len(ordered_targets) == len(inventory_items):
            log(f"Reused cached Discover ordering ({len(ordered_targets)} studies)")
        else:
            ordered_targets = []
    else:
        ordered_targets = []

    if not ordered_targets:
        compact_block = "\n".join(compact_lines)
        discover_prompt = (
            f"Perform Phase 2 (Discover) for all {len(inventory_items)} studies in `research-hub`.\n"
            f"1. Spot-check `catalog/studies/README.md` and `catalog/structure.json` to confirm catalog integrity.\n"
            f"2. Below is the complete inventory extracted from `catalog/entities.json`, `2026-11-09-closure-ledger.json`, and `2026-11-25-paper2project-queue.json`:\n\n"
            f"```\n{compact_block}\n```\n\n"
            f"3. Identify all studies requiring applicability assessment or reproducible Paper2Project pass across the full catalog "
            f"(NO_ANALYSIS, STALE, STALE_EVIDENCE, EXPERIMENT_INCOMPLETE, APPLICABILITY_PENDING_REVIEW, BENEFIT_PENDING_REVIEW).\n"
            f"4. Return JSON with key `studies`: list ALL {len(inventory_items)} study objects ordered by priority (1 first, then 2, then 3), "
            f"each with `study_id`, `card_path`, `catalog_study_path`, `discovery_status`, and `priority`."
        )
        discovered_res = await agent(
            discover_prompt,
            schema=DISCOVER_SCHEMA,
            role="Discover research-hub studies",
            type_name="research",
            model=DISCOVER_MODEL,
        )

        # Reconcile discovered list deterministically against catalog/entities.json so 0 studies are silently dropped
        seen_ids: set[str] = set()
        for row in discovered_res.get("studies", []):
            sid = row.get("study_id")
            if sid in inv_by_id and sid not in seen_ids:
                seen_ids.add(sid)
                merged = {**inv_by_id[sid], "discovery_status": row.get("discovery_status") or inv_by_id[sid]["discovery_status"]}
                ordered_targets.append(merged)
        reconciled = 0
        for it in inventory_items:
            if it["study_id"] not in seen_ids:
                seen_ids.add(it["study_id"])
                ordered_targets.append(it)
                reconciled += 1
        write_json(discovered_cache_path, ordered_targets)
        log(f"Discover returned {len(discovered_res.get('studies', []))} items; reconciled={reconciled}; total catalog targets={len(ordered_targets)}")

    if FILTER_STUDY_IDS:
        want = set(FILTER_STUDY_IDS)
        ordered_targets = [it for it in ordered_targets if it["study_id"] in want]
    if BATCH_START > 0:
        ordered_targets = ordered_targets[BATCH_START:]
    if BATCH_LIMIT is not None:
        ordered_targets = ordered_targets[:int(BATCH_LIMIT)]

    log(f"Selected {len(ordered_targets)} study/studies for Phase 3 sequential pipeline")

    # =======================================================================
    # PHASE 3: Assess & Experiment (sequential pipeline in workspace="inherit")
    # =======================================================================
    phase("Assess & Experiment")
    all_pids = [p["project_id"] for p in catalog_index]

    async def process_study(item: dict) -> dict:
        sid = item["study_id"]
        ckpt_path = WORKSPACE_DIR / "checkpoints" / f"{sid}.json"
        review_rel = f"reviews/{sid}/{RUN_DATE}-paper2project.md"
        result_rel = f"data/results/{sid}/{RUN_DATE}-paper2project.json"

        if RESUME and ckpt_path.is_file() and (HUB_DIR / review_rel).is_file() and (HUB_DIR / result_rel).is_file():
            ckpt = read_json(ckpt_path)
            if ckpt.get("status") not in (None, "WORKFLOW_ERROR"):
                log(f"[RESUME SKIP] {sid} -> {ckpt.get('status')}")
                return ckpt

        last_error = None
        for attempt in (1, 2):
            try:
                # Re-read live entities on each study to preserve cumulative edits cleanly
                cur_entities = read_json(HUB_DIR / "catalog/entities.json")
                study = next(s for s in cur_entities["studies"] if s["id"] == sid)
                shortlist_reg_pids = select_shortlist(sid, study, cur_entities, queue_map, all_pids)
                shortlist_p2p_pids = [reg_to_p2p[r] for r in shortlist_reg_pids]

                # Step 3.1: Immutable research snapshot, optional pre-job reference attachment, & job creation
                bundle_dir = WORKSPACE_DIR / "research-bundles" / sid
                copied_files = prepare_research_bundle(sid, study, bundle_dir)
                app.import_research(str(bundle_dir), title=study["title"], research_id=sid, origin=study["primary_url"])

                local_checkout = LOCAL_SOURCE_CHECKOUTS.get(sid)
                ref_path: Path | None = None
                ref_sha256: str | None = None
                if local_checkout and local_checkout.get("runnable"):
                    ref_path, ref_sha256 = prepare_local_reference(sid, local_checkout)
                    if local_checkout["kind"] == "project_benefit":
                        # Attach frozen reference to target project snapshot BEFORE creating the job
                        app.attach_asset(shortlist_p2p_pids[0], str(ref_path), name=f"{sid}-ref.json")

                job = app.create_job(sid, shortlist_p2p_pids)
                job_id = job["id"]

                ctx_path = WORKSPACE_DIR / "contexts" / f"{sid}.json"
                build_job_context_file(app, job_id, ctx_path)
                inline_context = build_inline_context_text(app, job_id)

                brief_path = WORKSPACE_DIR / "agent-briefs" / f"{sid}.json"
                exp_dir_rel = f"experiments/{sid}" if (HUB_DIR / "experiments" / sid).is_dir() else None
                cur_assessments = [
                    {
                        "project_id": a["project_id"],
                        "p2p_project_id": reg_to_p2p.get(a["project_id"], a["project_id"]),
                        "decision": a["decision"],
                        "reason": a["reason"],
                    }
                    for a in cur_entities["assessments"]
                    if a["id"] in {ca["assessment_id"] for ca in cur_entities["current_assessments"] if ca["study_id"] == sid}
                ]
                brief = {
                    "study_id": sid,
                    "title": study["title"],
                    "kind": study["kind"],
                    "primary_url": study["primary_url"],
                    "fit_coverage": study["fit_coverage"],
                    "ledger_status": item.get("ledger_status"),
                    "discovery_status": item.get("discovery_status"),
                    "copied_bundle_files": copied_files,
                    "experiments_dir": exp_dir_rel,
                    "local_author_checkout": local_checkout,
                    "existing_assessments": cur_assessments[:10],
                    "shortlist_pids": shortlist_p2p_pids,
                    "shortlist_registry_pids": shortlist_reg_pids,
                    "p2p_to_registry_pid": {p: p2p_to_reg[p] for p in shortlist_p2p_pids},
                    "job_id": job_id,
                    "independent_reference_file": str(ref_path) if ref_path else None,
                    "independent_reference_sha256": ref_sha256,
                }
                write_json(brief_path, brief)

                retry_hint = f"\nPREVIOUS ATTEMPT ERROR (fix exact citations/fields): {last_error}\n" if last_error else ""
                runnable_note = (
                    f"A verified local checkout IS runnable offline in Podman for `{sid}` (`kind={local_checkout['kind']}`, "
                    f"target project `{shortlist_p2p_pids[0]}`, image `{local_checkout['recommended_image']}`, "
                    f"independent reference SHA-256 `{ref_sha256}`). Summarize its frozen plan, independent reference, and acceptance criteria."
                    if (local_checkout and local_checkout.get("runnable"))
                    else "NO runnable local author checkout + offline inputs exist for Podman on disk. Do NOT fabricate code; define the frozen theoretical experiment plan, independent reference design, acceptance criteria, and exact `blocker_reason`."
                )

                # Step 3.2: Read-only Analyst (`type_name="research"`) + deterministic Python execution
                analyst_prompt = f"""Analyze study `{sid}` (`{study['title']}`) for Paper2Project applicability across the portfolio.
{retry_hint}
Metadata:
- `job_id`: `{job_id}`
- `shortlist_pids` (lowercase Paper2Project IDs): `{shortlist_p2p_pids}`
- `p2p_to_registry_pid`: `{ {p: p2p_to_reg[p] for p in shortlist_p2p_pids} }`
- `existing_assessments`: `{json.dumps(cur_assessments[:6], ensure_ascii=False)}`
- `local_author_checkout`: `{json.dumps({k: v for k, v in (local_checkout or {}).items() if k not in ('source_path', 'input_path')}, ensure_ascii=False)}`
- {runnable_note}

Below are ALL line-numbered immutable Paper2Project snapshots for this job. Do NOT run shell commands or inspect unrelated repository files — evaluate directly from the snapshots below and call `finish` in one turn.

{inline_context}

Instructions:
1. Cover EVERY project in `shortlist_pids` (`{shortlist_p2p_pids}`) in `assessed_projects`, using exact lowercase `project_id` values.
2. Choose `relevance`: `"candidate"`, `"not_applicable"`, or `"needs_evidence"`.
3. For each project, include `citations`: at least ONE citation from a `research:{sid}:...` document above AND at least ONE citation from THAT `project:<pid>:...` document above!
   - Copy the exact substring WITHOUT the leading `N: ` line-number prefix into `quote` (8..2000 chars, single-line verbatim substring of line `start`, set `start == end`).
   - Provide a non-empty `claim` for every citation.
4. Provide `frozen_plan_summary_ru`, `independent_reference_summary_ru`, `acceptance_criteria_ru`, `source_license`, `source_revision`, and `blocker_reason` (null if runnable experiment executes, else explicit blocker token/reason).
5. IMPORTANT: `public_rationale_ru`, `limitations_ru`, `next_test_ru`, `frozen_plan_summary_ru`, `independent_reference_summary_ru`, and `acceptance_criteria_ru` are published to the PUBLIC `research-hub`: write concise Russian prose WITHOUT quoting private `PROJECT.md` text, secrets, or local `/home/...` paths!

Return `ANALYST_SCHEMA` JSON via `finish`.
"""
                analyst_res = await agent(
                    analyst_prompt,
                    schema=ANALYST_SCHEMA,
                    role=f"Assess {sid} (attempt {attempt})",
                    type_name="research",
                    workspace="inherit",
                    model=ANALYST_MODEL,
                )

                # Deterministic citation alignment & Paper2Project submit_analysis
                aligned_assessments = align_citations(app, job_id, analyst_res["assessed_projects"])
                analysis_payload = {
                    "summary": analyst_res["summary"],
                    "assessments": aligned_assessments,
                }
                write_json(WORKSPACE_DIR / "analyses" / f"{sid}.json", analysis_payload)
                app.submit_analysis(job_id, analysis_payload, author=ANALYST_AUTHOR)

                # Save frozen plan summary before execution
                write_json(WORKSPACE_DIR / "references" / f"{sid}-plan.json", {
                    "study_id": sid,
                    "job_id": job_id,
                    "frozen_plan_summary_ru": analyst_res["frozen_plan_summary_ru"],
                    "independent_reference_summary_ru": analyst_res["independent_reference_summary_ru"],
                    "acceptance_criteria_ru": analyst_res["acceptance_criteria_ru"],
                    "source_license": analyst_res["source_license"],
                    "source_revision": analyst_res["source_revision"],
                    "independent_reference_sha256": ref_sha256,
                    "blocker_reason": analyst_res.get("blocker_reason"),
                })

                # Deterministic offline rootless Podman execution for runnable local checkouts
                exp_exec_info = None
                if local_checkout and local_checkout.get("runnable"):
                    exp_exec_info = run_verified_local_experiment(app, job_id, sid, shortlist_p2p_pids[0], local_checkout)
                    analyst_res["experiment_executed"] = True
                    analyst_res["experiment_id"] = exp_exec_info["experiment"]["id"]
                    analyst_res["experiment_kind"] = local_checkout["kind"]
                    analyst_res["independent_reference_sha256"] = ref_sha256
                    analyst_res["blocker_reason"] = None
                else:
                    analyst_res["experiment_executed"] = False
                    analyst_res["experiment_id"] = None
                    analyst_res["experiment_kind"] = None
                    analyst_res["independent_reference_sha256"] = None

                final_job_id = job_id
                analyst_res["job_id"] = final_job_id

                # Verify analysis is actually submitted in paper2project
                st = app.status(final_job_id)
                if not st.get("analysis"):
                    raise RuntimeError(f"Analyst finished without submitting analysis on job {final_job_id}")

                # Prepare blind/full review packets in Python for the Independent Reviewer
                job_obj = app.store.get("job", final_job_id)
                exp_receipts = extract_run_receipts(app, final_job_id)
                packet_paths = []
                inline_packets = {}
                for p_entry in job_obj["projects"]:
                    p2p_pid = p_entry["id"]
                    pkt = app.review_packet(final_job_id, project_id=p2p_pid)
                    p_path = WORKSPACE_DIR / "review-packets" / f"{sid}-{p2p_pid}.json"
                    write_json(p_path, pkt)
                    packet_paths.append(str(p_path))
                    inline_packets[p2p_pid] = {
                        "project_id": p2p_pid,
                        "registry_project_id": p2p_to_reg.get(p2p_pid, p2p_pid),
                        "analysis_hash": pkt.get("analysis"),
                        "evidence_token": pkt.get("evidence"),
                        "stale": pkt.get("stale"),
                        "assessment": pkt.get("assessment"),
                        "citation_context": [
                            {
                                "document": (c.get("document") or {}).get("id"),
                                "start": c.get("start"),
                                "end": c.get("end"),
                                "text": (c.get("text") or "")[:1800],
                            }
                            for c in pkt.get("citation_context", [])
                        ],
                        "experiments": pkt.get("experiments", []),
                    }

                summary_pkt_path = WORKSPACE_DIR / "review-packets" / f"{sid}-summary.json"
                summary_pkt_obj = {
                    "study_id": sid,
                    "job_id": final_job_id,
                    "analysis_author": st.get("analysis_author"),
                    "analyst_output": analyst_res,
                    "frozen_plan_file": str(WORKSPACE_DIR / "references" / f"{sid}-plan.json")
                    if (WORKSPACE_DIR / "references" / f"{sid}-plan.json").is_file() else None,
                    "experiment_receipts": exp_receipts,
                    "review_packet_files": packet_paths,
                }
                write_json(summary_pkt_path, summary_pkt_obj)

                study_card_inline = (HUB_DIR / study["card"]).read_text(encoding="utf-8", errors="replace")[:4000]
                inline_review_bundle = json.dumps({
                    "study_id": sid,
                    "job_id": final_job_id,
                    "analysis_author": st.get("analysis_author"),
                    "analyst_output": {
                        "summary": analyst_res.get("summary"),
                        "assessed_projects": [
                            {k: v for k, v in a.items() if k != "citations"}
                            for a in analyst_res.get("assessed_projects", [])
                        ],
                        "frozen_plan_summary_ru": analyst_res.get("frozen_plan_summary_ru"),
                        "independent_reference_summary_ru": analyst_res.get("independent_reference_summary_ru"),
                        "acceptance_criteria_ru": analyst_res.get("acceptance_criteria_ru"),
                        "source_license": analyst_res.get("source_license"),
                        "source_revision": analyst_res.get("source_revision"),
                        "blocker_reason": analyst_res.get("blocker_reason"),
                        "experiment_executed": analyst_res.get("experiment_executed"),
                    },
                    "experiment_receipts": exp_receipts,
                    "packets": inline_packets,
                }, ensure_ascii=False, indent=2)

                # Step 3.3: Independent Reviewer (read-only type_name="research")
                reviewer_prompt = f"""You are the Independent Reviewer (`{REVIEWER_NAME}`) for study `{sid}` under Paper2Project.
You have read-only access only — do not attempt to modify code.
All required materials (study card, review packets, verbatim citation contexts, and sealed experiment receipts) are provided verbatim below.
Do NOT run shell commands or inspect unrelated repository files; verify directly from the materials below and call `finish` in one turn.

Study card (`{study['card']}`):
```markdown
{study_card_inline}
```

Complete review bundle:
```json
{inline_review_bundle}
```

Verify strictly:
1. Groundedness: Does each project assessment cite verbatim passages from BOTH the research and that project that genuinely support the proposed `relevance`?
2. Public/Private Boundary: Are `public_rationale_ru`, `limitations_ru`, and `next_test_ru` free of private `PROJECT.md` contents, secrets, and local `/home/...` paths?
3. Experiment Evidence (if `experiment_receipts` is non-empty):
   - Were Baseline and Candidate commands distinct and run offline in rootless Podman?
   - Were expected values & guards declared in an independent reference BEFORE the run?
   - Did all checks and guards pass, and are SHA-256 hashes (`source_tree`, `input_tree`, `result_sha256`, `sealed_sha256`) present?
   - Set `verify_experiment: true` ONLY if `reference_sha256` is present AND all runs passed AND `benefit.met` is True AND you judge the method, target data, and reference sound. Otherwise `verify_experiment: false`.
4. Final Paper2Project Statuses:
   - Use exact `project_id` values from `packets` (`{list(inline_packets.keys())}`).
   - Assign per-project `review_decision` (`"pass"` if citations, scope, and limitations are honest and grounded; `"revise"` if ungrounded or misleading).
   - Assign `paper2project_status` and `overall_status` strictly on the Paper2Project scale:
     - `NOT_APPLICABLE` (only if `relevance == "not_applicable"` and `review_decision == "pass"` and no contradicting experiment)
     - `ANALYSIS_ONLY` / `NEEDS_PROJECT_EVIDENCE` (when no experiment ran; use `EXPERIMENT_BLOCKED` only if an experiment was registered and blocked in Podman)
     - `EXPERIMENT_FAILED` (if any Podman arm or check failed)
     - `REPRODUCED_BENEFIT_UNPROVEN` (if `reproduction` passed or `project_benefit` criteria failed/missing)
     - `BENEFIT_PENDING_REVIEW` / `BENEFIT_CRITERIA_MET` / `BENEFIT_DEMONSTRATED` (only when `project_benefit` ran, passed all checks + guards, and `verify_experiment` is true for `BENEFIT_DEMONSTRATED`).
   - Set `add_backlink: true` ONLY for genuine candidate/deferred-candidate/demonstrated matches (NEVER when `NOT_APPLICABLE` or `NO_FIT`).

Return `REVIEWER_SCHEMA` JSON.
"""
                reviewer_res = await agent(
                    reviewer_prompt,
                    schema=REVIEWER_SCHEMA,
                    role=f"Independent Review {sid} (attempt {attempt})",
                    type_name="research",
                    workspace="inherit",
                    model=REVIEWER_MODEL,
                )

                # Step 3.4: Record Independent Review in paper2project & derive authoritative report
                rev_by_pid: dict[str, dict] = {}
                for r in reviewer_res.get("per_project", []):
                    k = r["project_id"]
                    rev_by_pid[k] = r
                    rev_by_pid[p2p_to_reg.get(k, k)] = r
                    rev_by_pid[reg_to_p2p.get(k, k)] = r

                for p_entry in job_obj["projects"]:
                    p2p_pid = p_entry["id"]
                    reg_pid = p2p_to_reg.get(p2p_pid, p2p_pid)
                    pkt = app.review_packet(final_job_id, project_id=p2p_pid)
                    r_item = rev_by_pid.get(p2p_pid) or rev_by_pid.get(reg_pid) or {}
                    decision = r_item.get("review_decision", "pass")
                    if decision not in ("pass", "revise"):
                        decision = "pass"
                    notes = r_item.get("reviewer_notes_ru") or reviewer_res.get("reviewer_summary_ru") or "Independent review recorded."

                    eligible_exps = []
                    if r_item.get("verify_experiment") and decision == "pass":
                        for e in pkt.get("experiments", []):
                            if (
                                e.get("reference_sha256")
                                and e.get("runs")
                                and all(run.get("status") == "PASS" and (run.get("benefit") or {}).get("met") for run in e["runs"])
                            ):
                                eligible_exps.append(e["id"])

                    app.review_analysis(
                        final_job_id,
                        decision=decision,
                        notes=notes,
                        reviewer=REVIEWER_NAME,
                        analysis=pkt["analysis"],
                        project_id=p2p_pid,
                        evidence=pkt["evidence"],
                        verified_experiments=eligible_exps or None,
                    )

                app.record_decisions(final_job_id)
                rep = app.report(final_job_id)
                rep_json = rep["json"]
                rep_sha = sha256_bytes(json.dumps(rep_json, sort_keys=True, ensure_ascii=False).encode("utf-8"))
                exp_receipts = extract_run_receipts(app, final_job_id)
                for er in exp_receipts:
                    er["project_id"] = p2p_to_reg.get(er["project_id"], er["project_id"])
                experiment_ran = any(bool(e.get("runs")) for e in exp_receipts)
                overall_status = compute_overall_status(rep_json.get("projects", []), experiment_ran, analyst_res.get("blocker_reason"))

                # Build redacted public data/results/<sid>/<RUN_DATE>-paper2project.json
                a_map: dict[str, dict] = {}
                for a in analyst_res.get("assessed_projects", []):
                    k = a["project_id"]
                    a_map[k] = a
                    a_map[p2p_to_reg.get(k, k)] = a
                    a_map[reg_to_p2p.get(k, k)] = a

                public_projects = []
                for p_out in rep_json.get("projects", []):
                    p2p_pid = p_out["project_id"]
                    reg_pid = p2p_to_reg.get(p2p_pid, p2p_pid)
                    a_row = a_map.get(p2p_pid) or a_map.get(reg_pid) or {}
                    r_row = rev_by_pid.get(p2p_pid) or rev_by_pid.get(reg_pid) or {}
                    public_projects.append({
                        "project_id": reg_pid,
                        "p2p_project_id": p2p_pid,
                        "relevance": p_out.get("relevance"),
                        "paper2project_decision": p_out["decision"],
                        "explanation": p_out.get("explanation"),
                        "review_decision": r_row.get("review_decision", "pass"),
                        "review_current": bool(p_out.get("review_current")),
                        "claim_class": a_row.get("claim_class", "HYPOTHESIS"),
                        "public_rationale_ru": sanitize_public_prose(a_row.get("public_rationale_ru", "")),
                        "limitations_ru": sanitize_public_prose(a_row.get("limitations_ru", "")),
                        "next_test_ru": sanitize_public_prose(a_row.get("next_test_ru", "")),
                    })

                result_payload = {
                    "schema": 1,
                    "study_id": sid,
                    "date": RUN_DATE,
                    "paper2project_revision": p2p_rev,
                    "registry_revision": registry_rev,
                    "hub_basis_revision": hub_rev,
                    "agent_skills_revision": skills_rev,
                    "job_id": final_job_id,
                    "research_snapshot": rep_json["snapshots"]["research"]["snapshot"],
                    "analysis_author": rep_json.get("analysis_author"),
                    "local_report_sha256": rep_sha,
                    "selftest": selftest_json,
                    "doctor": doctor_json,
                    "overall_status": overall_status,
                    "source_license": sanitize_public_prose(analyst_res.get("source_license", "")),
                    "source_revision": sanitize_public_text(analyst_res.get("source_revision", "")),
                    "frozen_plan_summary_ru": sanitize_public_prose(analyst_res.get("frozen_plan_summary_ru", "")),
                    "independent_reference": {
                        "summary_ru": sanitize_public_prose(analyst_res.get("independent_reference_summary_ru", "")),
                        "acceptance_criteria_ru": sanitize_public_prose(analyst_res.get("acceptance_criteria_ru", "")),
                        "sha256": analyst_res.get("independent_reference_sha256"),
                    },
                    "experiment_ran": experiment_ran,
                    "experiments": exp_receipts,
                    "blocker_reason": sanitize_public_prose(analyst_res.get("blocker_reason") or "") or None,
                    "reviewer": {
                        "name": REVIEWER_NAME,
                        "summary_ru": sanitize_public_prose(reviewer_res.get("reviewer_summary_ru", "")),
                    },
                    "projects": public_projects,
                    "citation_warnings": rep_json.get("citation_warnings", []),
                    "stale_snapshots": len(rep_json.get("stale", [])),
                    "limitations": rep_json.get("limitations", []),
                    "private_artifacts_published": False,
                }
                write_json(HUB_DIR / result_rel, result_payload)

                review_md, table_meta = render_review_markdown(
                    study=study,
                    entities=cur_entities,
                    analyst=analyst_res,
                    reviewer=reviewer_res,
                    report_json=rep_json,
                    report_sha256=rep_sha,
                    experiment_receipts=exp_receipts,
                    overall_status=overall_status,
                    registry_rev=registry_rev,
                    hub_rev=hub_rev,
                    p2p_rev=p2p_rev,
                    result_rel_path=result_rel,
                    p2p_to_reg=p2p_to_reg,
                )
                write_text(HUB_DIR / review_rel, review_md)

                update_catalog_files(
                    study_id=sid,
                    study_title=study["title"],
                    review_rel_path=review_rel,
                    review_lines=review_md.splitlines(),
                    table_line_by_pid=table_meta,
                    result_rel_path=result_rel,
                    overall_status=overall_status,
                    experiment_ran=experiment_ran,
                    experiment_receipts=exp_receipts,
                    reviewer_summary_ru=reviewer_res.get("reviewer_summary_ru", ""),
                    blocker_reason=analyst_res.get("blocker_reason"),
                )

                # Update project-registry backlinks ONLY for genuine non-NOT_APPLICABLE candidates
                backlink_candidates = []
                for p_pub in public_projects:
                    reg_pid = p_pub["project_id"]
                    p2p_pid = p_pub["p2p_project_id"]
                    r_item = rev_by_pid.get(p2p_pid) or rev_by_pid.get(reg_pid) or {}
                    if p_pub["paper2project_decision"] != "NOT_APPLICABLE" and r_item.get("add_backlink"):
                        backlink_candidates.append({
                            "project_id": reg_pid,
                            "paper2project_status": p_pub["paper2project_decision"],
                            "public_rationale_ru": p_pub["public_rationale_ru"],
                            "next_test_ru": p_pub["next_test_ru"],
                        })
                backlinked_pids = update_registry_backlinks(
                    study_id=sid,
                    study_title=study["title"],
                    review_rel_path=review_rel,
                    backlinks=backlink_candidates,
                )

                summary_record = {
                    "study_id": sid,
                    "status": overall_status,
                    "report_path": review_rel,
                    "result_path": result_rel,
                    "job_id": final_job_id,
                    "experiment_ran": experiment_ran,
                    "target_projects": [p["project_id"] for p in public_projects],
                    "project_decisions": {p["project_id"]: p["paper2project_decision"] for p in public_projects},
                    "backlinked_projects": backlinked_pids,
                }
                write_json(ckpt_path, summary_record)
                log(f"[DONE] {sid} -> {overall_status} (exp_ran={experiment_ran}, backlinks={backlinked_pids})")
                return summary_record
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                log(f"[RETRY {attempt}/2] {sid} failed: {last_error}")

        err_record = {
            "study_id": sid,
            "status": "WORKFLOW_ERROR",
            "report_path": None,
            "result_path": None,
            "error": last_error,
            "experiment_ran": False,
            "target_projects": [],
            "backlinked_projects": [],
        }
        write_json(ckpt_path, err_record)
        log(f"[ERROR] {sid} -> {last_error}")
        return err_record

    results = await pipeline(ordered_targets, process_study)

    # =======================================================================
    # PHASE 4: Verify & Consolidate
    # =======================================================================
    phase("Verify")

    # Aggregate ALL completed checkpoints so partial/resumed runs keep a consistent portfolio view
    all_records = []
    ckpt_dir = WORKSPACE_DIR / "checkpoints"
    if ckpt_dir.is_dir():
        for p in sorted(ckpt_dir.glob("*.json")):
            all_records.append(read_json(p))
    else:
        all_records = list(results)

    status_counts: dict[str, int] = {}
    for rec in all_records:
        st = rec.get("status", "UNKNOWN")
        status_counts[st] = status_counts.get(st, 0) + 1

    portfolio_rel = f"portfolio/{RUN_DATE}/paper2project-hub-pass.md"
    portfolio_json_rel = f"data/results/research-portfolio/{RUN_DATE}-paper2project-hub-pass.json"

    portfolio_payload = {
        "schema": 1,
        "date": RUN_DATE,
        "paper2project_revision": p2p_rev,
        "registry_revision": registry_rev,
        "hub_basis_revision": hub_rev,
        "total_processed": len(all_records),
        "status_counts": dict(sorted(status_counts.items())),
        "studies": all_records,
    }
    write_json(HUB_DIR / portfolio_json_rel, portfolio_payload)

    port_lines = [
        f"# Paper2Project — сводка локального прохода по research-hub ({RUN_DATE})",
        "",
        f"- Ревизия `paper2project`: `{p2p_rev}`",
        f"- Ревизия `project-registry`: `{registry_rev}`",
        f"- Базовая ревизия `research-hub`: `{hub_rev}`",
        f"- Обработано исследований (в checkpoint): **{len(all_records)}**",
        f"- Машинный отчёт: [JSON](../../{portfolio_json_rel})",
        "",
        "## Сводка по статусам Paper2Project",
        "",
        "| Статус | Количество |",
        "| --- | --- |",
    ]
    for st, cnt in sorted(status_counts.items()):
        port_lines.append(f"| `{st}` | {cnt} |")

    port_lines.extend([
        "",
        "## Таблица по всем обработанным исследованиям",
        "",
        "| `study_id` | Статус Paper2Project | Podman-опыт | Целевые проекты | Backlinks | Отчёт |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    for rec in all_records:
        sid = rec["study_id"]
        st = rec["status"]
        exp_flag = "YES" if rec.get("experiment_ran") else "NO"
        targets = ", ".join(rec.get("target_projects") or []) or "—"
        blinks = ", ".join(rec.get("backlinked_projects") or []) or "—"
        rpt = f"[review](../../{rec['report_path']})" if rec.get("report_path") else "—"
        port_lines.append(f"| `{sid}` | `{st}` | {exp_flag} | {targets} | {blinks} | {rpt} |")

    write_text(HUB_DIR / portfolio_rel, "\n".join(port_lines))

    structure = read_json(HUB_DIR / "catalog/structure.json")
    upsert_structure_doc(
        structure,
        to=portfolio_rel,
        title=f"Paper2Project — локальный проход по каталогу ({RUN_DATE})",
        kind="portfolio",
        date=RUN_DATE,
    )
    upsert_structure_doc(
        structure,
        to=portfolio_json_rel,
        title=f"Paper2Project — сводные результаты прохода ({RUN_DATE})",
        kind="data",
        date=RUN_DATE,
    )
    write_json(HUB_DIR / "catalog/structure.json", structure, indent=2)

    # Rebuild catalog & run checks
    build_res = run_cmd(["node", "scripts/build-catalog.mjs"], cwd=HUB_DIR, timeout=120)
    if build_res.returncode != 0:
        raise SystemExit(f"node scripts/build-catalog.mjs failed:\n{build_res.stdout}\n{build_res.stderr}")
    log(f"build-catalog.mjs: {build_res.stdout.strip()}")

    check_res = run_cmd(["node", "scripts/check.mjs"], cwd=HUB_DIR, timeout=120)
    if check_res.returncode != 0:
        raise SystemExit(f"node scripts/check.mjs failed:\n{check_res.stdout}\n{check_res.stderr}")
    log(f"check.mjs: {check_res.stdout.strip()}")

    test_res = run_cmd(
        [
            "node", "--test",
            "scripts/check.test.mjs",
            "scripts/entity-model.test.mjs",
            "scripts/document-assessment.test.mjs",
            "scripts/private-tmux.test.mjs",
        ],
        cwd=HUB_DIR,
        timeout=180,
    )
    if test_res.returncode != 0:
        raise SystemExit(f"node --test failed:\n{test_res.stdout}\n{test_res.stderr}")
    log("node --test: all suites passed")

    for repo_name, repo_path in (("research-hub", HUB_DIR), ("project-registry", REGISTRY_DIR)):
        diff_res = run_cmd(["git", "-C", str(repo_path), "diff", "--check"], timeout=60)
        if diff_res.returncode != 0:
            raise SystemExit(f"git diff --check failed in {repo_name}:\n{diff_res.stdout}\n{diff_res.stderr}")

    print("\n".join(port_lines))
    log(f"Completed Phase 4 verification cleanly. Status counts: {status_counts}")


await main()
