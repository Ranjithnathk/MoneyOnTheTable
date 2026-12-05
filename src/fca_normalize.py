"""Load and validate the Grok Bot FCA file; flag conflicts in Python (Phase 5). No API calls.

Input:  cache/fca_normalized.json  (hand-made from Grok Bot output; format: BUILD_PLAN.md Appendix C.1)
Output: cache/fca_status.json      (accepted findings, rejected records with reasons, warnings, conflicts)

A bad record is dropped and reported; it never drops the whole file. A missing
file gives an empty result and status "not loaded".

Python checks (code decides, Grok writes):
- report: file exists in docs/SIMULATED_fca_reports/, building_id is a known building AND equals
  the file-name prefix, consultant letter equals the file name, required fields present
- finding: system is one of the 18 exact names, normalized_1_to_5 is an integer 1-5 or null,
  no duplicate system in a report
- warnings (kept, flagged): Consultant A already uses our 1-5 scale, so normalized must equal the
  original; Consultant B words map Good=2, Fair=3, Poor=4, Failed=5; original_rating not found in the PDF
- conflict: |normalized - CONDITION_1_TO_5 in SIMULATED_building_systems.csv| >= 2

  python -m src.fca_normalize [path]     -> print accepted / rejected / warnings / conflicts
"""
from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

from src.db import REPO_ROOT, building_systems, buildings
from src.db import SYSTEM_KEYS
from src.docs_index import doc_text, list_docs, normalize

DEFAULT_PATH = REPO_ROOT / "cache" / "fca_normalized.json"
STATUS_PATH = REPO_ROOT / "cache" / "fca_status.json"
CONFLICT_MIN = 2
TOP_KEYS = {"produced_by", "source_label", "created_on", "reports"}
REPORT_KEYS = {"file", "building_id", "firm", "consultant", "site_visit_date", "rating_scale", "findings"}
FINDING_KEYS = {"system", "original_rating", "normalized_1_to_5", "conversion_reason", "deficiency"}
CONSULTANT_B_WORDS = {"good": 2, "fair": 3, "poor": 4, "failed": 5}
# Systems whose FCA findings go into the evidence pack (others only if they conflict).
EVIDENCE_SYSTEM_KEYS = {"roof", "windows_doors", "boiler", "heating_distribution", "ventilation"}


def _empty(status: str, path: Path, message: str) -> dict:
    return {"status": status, "path": str(path), "message": message, "produced_by": None,
            "accepted": [], "rejected": [], "warnings": [], "conflicts": []}


def load_and_validate(path: Path | str = DEFAULT_PATH) -> dict:
    path = Path(path)
    if not path.exists():
        return _empty("not loaded", path, "FCA comparison not loaded yet: add cache/fca_normalized.json "
                                          "(BUILD_PLAN.md Appendix C.1) and run python -m scripts.precompute")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return _empty("invalid", path, f"File is not valid JSON: {e}")
    if not isinstance(data, dict) or not isinstance(data.get("reports"), list):
        return _empty("invalid", path, "Top level must be an object with a 'reports' list")

    out = _empty("loaded", path, "")
    out["produced_by"] = data.get("produced_by")
    if set(data) - TOP_KEYS:
        out["warnings"].append(f"unknown top-level fields ignored: {sorted(set(data) - TOP_KEYS)}")
    fca_files = {p.name for p in list_docs()["fca_reports"]}
    known_ids = set(buildings()["BUILDING_ID"])
    system_names = set(SYSTEM_KEYS)
    sysdata = building_systems().set_index(["BUILDING_ID", "SYSTEM"])

    for i, rep in enumerate(data["reports"]):
        where = f"report #{i + 1} ({rep.get('file') if isinstance(rep, dict) else '?'})"
        if not isinstance(rep, dict):
            out["rejected"].append({"where": where, "reason": "report is not an object"})
            continue
        missing = REPORT_KEYS - set(rep)
        errs = []
        if missing:
            errs.append(f"missing fields {sorted(missing)}")
        f, bid = rep.get("file"), rep.get("building_id")
        if f not in fca_files:
            errs.append(f"unknown file '{f}' (not in docs/SIMULATED_fca_reports/)")
        if bid not in known_ids:
            errs.append(f"unknown building_id '{bid}'")
        if isinstance(f, str) and f in fca_files and bid != f.split("_")[0]:
            errs.append(f"building_id '{bid}' does not match file name '{f}'")
        m = re.search(r"_consultant_([A-Z])_", f or "")
        if m and rep.get("consultant") != m.group(1):
            errs.append(f"consultant '{rep.get('consultant')}' does not match file name ('{m.group(1)}')")
        if not isinstance(rep.get("findings"), list):
            errs.append("findings is not a list")
        if errs:
            out["rejected"].append({"where": where, "reason": "; ".join(errs)})
            continue
        if set(rep) - REPORT_KEYS:
            out["warnings"].append(f"{where}: unknown fields ignored {sorted(set(rep) - REPORT_KEYS)}")
        pdf = normalize(doc_text(f) or "")
        seen = set()
        for j, fd in enumerate(rep["findings"]):
            fw = f"{where} finding #{j + 1} ({fd.get('system') if isinstance(fd, dict) else '?'})"
            if not isinstance(fd, dict):
                out["rejected"].append({"where": fw, "reason": "finding is not an object"})
                continue
            ferr = []
            if FINDING_KEYS - set(fd) - {"deficiency", "conversion_reason"}:
                ferr.append(f"missing fields {sorted(FINDING_KEYS - set(fd) - {'deficiency', 'conversion_reason'})}")
            sysname, norm = fd.get("system"), fd.get("normalized_1_to_5")
            if sysname not in system_names:
                ferr.append(f"system '{sysname}' is not one of the 18 exact names")
            if norm is not None and (isinstance(norm, bool) or not isinstance(norm, int) or not 1 <= norm <= 5):
                ferr.append(f"normalized_1_to_5 = {norm!r} is not an integer 1-5 or null")
            if sysname in seen:
                ferr.append(f"duplicate system '{sysname}' in this report")
            if ferr:
                out["rejected"].append({"where": fw, "reason": "; ".join(ferr)})
                continue
            seen.add(sysname)
            orig = str(fd.get("original_rating"))
            rec = {"file": f, "building_id": bid, "consultant": rep["consultant"], "firm": rep["firm"],
                   "site_visit_date": rep["site_visit_date"], "rating_scale": rep["rating_scale"],
                   "system": sysname, "system_key": SYSTEM_KEYS[sysname], "original_rating": orig,
                   "normalized_1_to_5": norm, "conversion_reason": fd.get("conversion_reason"),
                   "deficiency": fd.get("deficiency"), "warnings": []}
            # Plain-Python consistency checks on the Grok Bot conversion
            if rep["consultant"] == "A" and norm is not None and orig.strip().isdigit() and int(orig) != norm:
                rec["warnings"].append(f"Consultant A uses our 1-5 scale; original {orig} but normalized {norm}")
            exp_b = CONSULTANT_B_WORDS.get(orig.strip().lower())
            if rep["consultant"] == "B" and norm is not None and exp_b is not None and exp_b != norm:
                rec["warnings"].append(f"Consultant B '{orig}' usually maps to {exp_b}, got {norm}")
            if pdf and normalize(orig) not in pdf:
                rec["warnings"].append(f"original_rating '{orig}' not found in the PDF text")
            # Conflict with our systems data
            key = (bid, sysname)
            data_cond = int(sysdata.loc[key, "CONDITION_1_TO_5"]) if key in sysdata.index else None
            rec["data_condition_1_to_5"] = data_cond
            rec["difference"] = None if norm is None or data_cond is None else norm - data_cond
            rec["conflict"] = rec["difference"] is not None and abs(rec["difference"]) >= CONFLICT_MIN
            out["accepted"].append(rec)
            out["warnings"] += [f"{fw}: {w}" for w in rec["warnings"]]
            if rec["conflict"]:
                out["conflicts"].append(rec)
    return out


@lru_cache(maxsize=None)
def status(path: str = str(DEFAULT_PATH)) -> dict:
    return load_and_validate(path)


def evidence_for(building_id: str, path: str = str(DEFAULT_PATH)) -> list[dict]:
    """Evidence items (without IDs) for one building: relevant systems plus any conflict."""
    st = status(path)
    who = st["produced_by"] or "Grok Bot"
    items = []
    for r in st["accepted"]:
        if r["building_id"] != building_id or not (r["system_key"] in EVIDENCE_SYSTEM_KEYS or r["conflict"]):
            continue
        norm = "not convertible" if r["normalized_1_to_5"] is None else f"{r['normalized_1_to_5']} of 5"
        items.append({"ref": f"fca:{r['system_key']}", "inputs": [], "produced_by": who, "label": "SIMULATED",
                      "fact": f"FCA report, Consultant {r['consultant']} ({r['site_visit_date']}): {r['system']} rating",
                      "value": f"{norm} (original rating '{r['original_rating']}')"
                               + (f"; {r['deficiency']}" if r.get("deficiency") else ""),
                      "file": f"docs/SIMULATED_fca_reports/{r['file']}", "column": "normalized_1_to_5",
                      "key": f"BUILDING_ID={building_id};SYSTEM={r['system']}"})
        if r["conflict"]:
            items.append({"ref": f"fca_conflict:{r['system_key']}", "inputs": [], "produced_by": who,
                          "label": "SIMULATED",
                          "fact": f"FCA vs. systems data conflict: {r['system']}",
                          "value": f"FCA {r['normalized_1_to_5']} vs. data {r['data_condition_1_to_5']} "
                                   f"(difference {abs(r['difference'])} points)",
                          "file": f"computed from docs/SIMULATED_fca_reports/{r['file']} and SIMULATED_building_systems.csv",
                          "column": "normalized_1_to_5 vs CONDITION_1_TO_5",
                          "key": f"BUILDING_ID={building_id};SYSTEM={r['system']}"})
    return items


def write_status(path: Path | str = DEFAULT_PATH) -> dict:
    st = status(str(path))
    STATUS_PATH.parent.mkdir(exist_ok=True)
    STATUS_PATH.write_text(json.dumps(st, indent=1, default=str), encoding="utf-8")
    return st


def print_status(st: dict) -> None:
    print(f"FCA file: {st['path']}  status: {st['status']}  produced_by: {st['produced_by']}")
    if st["message"]:
        print(f"  {st['message']}")
    print(f"  accepted findings: {len(st['accepted'])}   rejected records: {len(st['rejected'])}   "
          f"warnings: {len(st['warnings'])}   conflicts (>= {CONFLICT_MIN} points): {len(st['conflicts'])}")
    for r in st["rejected"]:
        print(f"  REJECTED {r['where']}: {r['reason']}")
    for w in st["warnings"]:
        print(f"  WARNING  {w}")
    for c in st["conflicts"]:
        print(f"  CONFLICT {c['building_id']} {c['system']}: FCA {c['normalized_1_to_5']} "
              f"(original '{c['original_rating']}', Consultant {c['consultant']}) vs data {c['data_condition_1_to_5']}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print_status(load_and_validate(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATH))
