"""Evidence pack export for the Grok Bot "SOI Drafter" (Phase 6).

exports/evidence_<BUILDING_ID>.md contains: building name and ID, programs it qualifies for,
eligibility results, and every evidence item as
  [E1] fact: value (LABEL, file, column)
Grok Bot facts show as (SIMULATED · extracted by Grok Bot, file).
The eligibility section has rule IDs and evidence IDs only (no numbers), so the bot takes every
number from the evidence list, which is exactly what the validator checks against.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from src.db import REPO_ROOT

EXPORTS = REPO_ROOT / "exports"
PROGRAM_NAMES = {"ARP_ROOF": "Accelerated Repair Program: roof", "ARP_WINDOWS_DOORS": "Accelerated Repair Program: windows/doors",
                 "ARP_HEAT_PUMP": "Accelerated Repair Program: heat pump conversion", "CORE": "Core Program"}
DISCLAIMER = ("Hackathon exercise using public and simulated data. Not Boston Public Schools policy or an official "
              "condition assessment. Simulated findings are not real conditions.")


def _label(e: dict) -> str:
    return f"{e['label']} · extracted by {e['produced_by']}" if e.get("produced_by") else e["label"]


def evidence_pack_md(c: dict) -> str:
    """c = one building from cache/candidates.json."""
    out = [f"# Evidence pack: {c['school_name']} ({c['building_id']})", "",
           f"Prepared {date.today().isoformat()} for the Grok Bot \"SOI Drafter\". {DISCLAIMER}", "",
           "Use only the facts in the Evidence list below and cite them by ID, like [E2].", "",
           "## Programs this building qualifies for"]
    out += [f"- {p}: {PROGRAM_NAMES[p]}" for p in c["programs"]] or ["- none (screen did not pass any program)"]
    out += ["", "## Eligibility results (rule, result, supporting evidence)"]
    for r in c["eligibility"]:
        res = {True: "PASS", False: "FAIL", None: "NOT CHECKED"}[r["passed"]]
        tag = " (team assumption)" if r["assumption"] else ""
        adv = " (advisory)" if not r["required"] else ""
        ids = "".join(f"[{i}]" for i in r["evidence_ids"]) or "no evidence"
        out.append(f"- {r['rule_id']}: {res}{tag}{adv}; evidence {ids}")
    out += ["", "## Evidence"]
    out += [f"[{e['id']}] {e['fact']}: {e['value']} ({_label(e)}, {e['file']}, {e['column']})" for e in c["evidence"]]
    out.append("")
    return "\n".join(out)


def export_pack(c: dict, exports_dir: Path = EXPORTS) -> Path:
    exports_dir.mkdir(exist_ok=True)
    p = exports_dir / f"evidence_{c['building_id']}.md"
    p.write_text(evidence_pack_md(c), encoding="utf-8")
    return p
