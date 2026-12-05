"""Approve / edit / reject audit log in cache/audit_log.csv, plus draft storage (Phase 6).

Every reviewer action appends one row:
  time_utc, building_id, action, reviewer, draft_source, validation_result, word_count, note, draft_sha256
Drafts are saved to cache/drafts/<building_id>.json with the current version and full history.
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from src.db import REPO_ROOT

AUDIT_PATH = REPO_ROOT / "cache" / "audit_log.csv"
DRAFTS_DIR = REPO_ROOT / "cache" / "drafts"
FIELDS = ["time_utc", "building_id", "action", "reviewer", "draft_source", "validation_result",
          "word_count", "note", "draft_sha256"]
ACTIONS = {"approve", "edit", "reject", "save_draft"}
SOURCES = {"grok_bot", "human_edit"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def log_action(building_id: str, action: str, reviewer: str, draft_source: str, validation_result: str,
               text: str, word_count: int = 0, note: str = "", path: Path = AUDIT_PATH) -> dict:
    if action not in ACTIONS:
        raise ValueError(f"action must be one of {ACTIONS}")
    if action in ("approve", "edit", "reject") and not reviewer.strip():
        raise ValueError("reviewer name is required")
    if action == "approve" and validation_result != "PASS":
        raise ValueError("cannot approve a draft that does not PASS validation")
    row = {"time_utc": _now(), "building_id": building_id, "action": action, "reviewer": reviewer.strip(),
           "draft_source": draft_source, "validation_result": validation_result, "word_count": word_count,
           "note": note.strip(), "draft_sha256": sha(text)}
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
    return row


def read_log(path: Path = AUDIT_PATH) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_draft(building_id: str, drafts_dir: Path = DRAFTS_DIR) -> dict | None:
    p = drafts_dir / f"{building_id}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def save_draft(building_id: str, text: str, source: str, validation: dict, status: str,
               reviewer: str = "", drafts_dir: Path = DRAFTS_DIR) -> dict:
    """status: draft / approved / rejected. Keeps every earlier version in history."""
    if source not in SOURCES:
        raise ValueError(f"source must be one of {SOURCES}")
    prev = load_draft(building_id, drafts_dir) or {"building_id": building_id, "history": []}
    if prev.get("text") is not None:
        prev["history"].append({k: prev.get(k) for k in ("text", "source", "status", "validation_result", "updated_at", "reviewer")})
    rec = {"building_id": building_id, "text": text, "source": source, "status": status, "reviewer": reviewer,
           "validation_result": validation["overall"], "validation_summary": validation["summary"],
           "validation_items": validation["items"], "approved_text": validation["body_text"] if status == "approved" else None,
           "updated_at": _now(), "history": prev["history"]}
    drafts_dir.mkdir(parents=True, exist_ok=True)
    (drafts_dir / f"{building_id}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec


# ---------------------------------------------------------------------------
# City Council list (Phase 8)
# ---------------------------------------------------------------------------
COUNCIL_FIELDS = ["building_id", "school_name", "programs", "approved_by", "approved_at_utc", "draft_source",
                  "validation_result", "money_on_table", "est_state_share_low", "est_state_share_high",
                  "estimate_label", "fy27_projects", "in_msba_pipeline", "priority_score"]
COUNCIL_DISCLAIMER = ("Hackathon exercise using public and simulated data. Not Boston Public Schools policy or an "
                      "official condition assessment. Simulated findings are not real conditions.")


def council_rows(candidates: list[dict], drafts_dir: Path = DRAFTS_DIR) -> list[dict]:
    rows = []
    for c in sorted(candidates, key=lambda c: -c["priority_score"]):
        d = load_draft(c["building_id"], drafts_dir)
        if not d or d["status"] != "approved":
            continue
        mot = [m for m in c["capital_plan_matches"] if m["money_on_table"]]
        rows.append({
            "building_id": c["building_id"], "school_name": c["school_name"], "programs": "; ".join(c["programs"]),
            "approved_by": d["reviewer"], "approved_at_utc": d["updated_at"], "draft_source": d["source"],
            "validation_result": d["validation_result"], "money_on_table": c["money_on_table"],
            "est_state_share_low": c["est_state_share_low"] if c["money_on_table"] else "",
            "est_state_share_high": c["est_state_share_high"] if c["money_on_table"] else "",
            "estimate_label": c["estimate_label"] if c["money_on_table"] else "",
            "fy27_projects": "; ".join(f"{m['project_number']} {m['project_name']}" for m in mot),
            "in_msba_pipeline": c["in_msba_pipeline"], "priority_score": c["priority_score"],
            "_text": d.get("approved_text") or d["text"],
        })
    return rows


def export_council_list(candidates: list[dict], exports_dir: Path = REPO_ROOT / "exports",
                        drafts_dir: Path = DRAFTS_DIR) -> tuple[Path, Path, int]:
    """Write exports/council_list.csv and exports/council_list.md from approved drafts."""
    rows = council_rows(candidates, drafts_dir)
    exports_dir.mkdir(exist_ok=True)
    csv_p, md_p = exports_dir / "council_list.csv", exports_dir / "council_list.md"
    with open(csv_p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COUNCIL_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    md = ["# Statements of Interest for City Council review", "", f"_{COUNCIL_DISCLAIMER}_", "",
          f"Generated {_now()} · {len(rows)} approved draft(s). Every sentence is tied to evidence IDs in the "
          "building's evidence pack (exports/evidence_<BUILDING_ID>.md).", ""]
    if not rows:
        md.append("No approved drafts yet.")
    for r in rows:
        money = (f"${r['est_state_share_low']:,.0f}–${r['est_state_share_high']:,.0f} ({r['estimate_label']})"
                 if r["money_on_table"] else "not a Money on the Table building")
        md += [f"## {r['school_name']} ({r['building_id']})", "",
               f"- Programs: {r['programs'] or 'none'}",
               f"- Estimated potential state share: {money}",
               f"- FY27 project(s): {r['fy27_projects'] or '—'}",
               f"- Approved by {r['approved_by']} on {r['approved_at_utc']} · draft source {r['draft_source']} · "
               f"validation {r['validation_result']}", "", r["_text"], ""]
    md_p.write_text("\n".join(md), encoding="utf-8")
    return csv_p, md_p, len(rows)
