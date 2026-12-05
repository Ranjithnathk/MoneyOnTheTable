"""Load and validate the Grok Bot concerns file; match buildings in Python (Phase 5). No API calls.

Input:  cache/concerns.json   (hand-made from Grok Bot output; format: BUILD_PLAN.md Appendix C.2)
Output: cache/concerns_status.json (accepted, rejected with reasons, warnings)

Rejected (record dropped, reason reported):
- any field outside the format (e.g. a person's name field)
- missing required field, unknown file, bad meeting_date, speaker_role or topic not in the allowed lists
- quote of 15 words or more
- text that looks like a personal name (Mr./Ms./Mrs./Dr. + capitalized word) in summary or quote
- school that Python cannot match to a building with confidence >= 85 (name, then address)
Kept but changed:
- quote not found in the minutes text (whitespace-normalized) -> quote removed, summary kept

  python -m src.concerns [path]   -> print accepted / rejected / warnings
"""
from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

from rapidfuzz import fuzz

from src.db import REPO_ROOT, buildings
from src.docs_index import doc_text, list_docs, normalize

DEFAULT_PATH = REPO_ROOT / "cache" / "concerns.json"
STATUS_PATH = REPO_ROOT / "cache" / "concerns_status.json"
TOP_KEYS = {"produced_by", "source_label", "created_on", "concerns"}
FIELDS = {"file", "meeting_date", "school_name_as_written", "address_as_written", "building_id",
          "speaker_role", "topic", "concern_summary", "quote"}
REQUIRED = {"file", "meeting_date", "school_name_as_written", "speaker_role", "topic", "concern_summary"}
ROLES = {"parent", "student", "teacher", "staff", "community member", "committee member", "other"}
TOPICS = {"roof", "windows_doors", "heating", "ventilation", "cooling", "plumbing_water", "accessibility",
          "safety_security", "capacity_enrollment", "other"}
MAX_QUOTE_WORDS = 15          # quote must be FEWER than 15 words (ground rule 6)
MATCH_MIN = 85
NAME_PATTERN = re.compile(r"\b(Mr|Ms|Mrs|Miss|Dr)\.?\s+[A-Z][a-z]+")


def _empty(status: str, path: Path, message: str) -> dict:
    return {"status": status, "path": str(path), "message": message, "produced_by": None,
            "accepted": [], "rejected": [], "warnings": []}


def match_building(name: str | None, address: str | None) -> dict:
    """Name match (same method as the capital plan), with address as the fallback / tie-breaker."""
    from src.capital_plan import match_site
    m = match_site(name) if name else {"building_id": None, "match_confidence": 0, "match_method": "no name"}
    if m["match_confidence"] >= MATCH_MIN or not address:
        return m
    b = buildings()
    a = normalize(address)
    scored = sorted(((bid, int(fuzz.token_sort_ratio(a, normalize(str(addr)))))
                     for bid, addr in zip(b["BUILDING_ID"], b["ADDRESS"])), key=lambda x: -x[1])
    (bid, s), second = scored[0], scored[1][1]
    if s >= 90 and s - second >= 5:
        return {"building_id": bid, "match_confidence": s, "match_method": f"address (name match was {m['match_confidence']})"}
    return m


def load_and_validate(path: Path | str = DEFAULT_PATH) -> dict:
    path = Path(path)
    if not path.exists():
        return _empty("not loaded", path, "Community concerns not loaded yet: add cache/concerns.json "
                                          "(BUILD_PLAN.md Appendix C.2) and run python -m scripts.precompute")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return _empty("invalid", path, f"File is not valid JSON: {e}")
    if not isinstance(data, dict) or not isinstance(data.get("concerns"), list):
        return _empty("invalid", path, "Top level must be an object with a 'concerns' list")

    out = _empty("loaded", path, "")
    out["produced_by"] = data.get("produced_by")
    minutes = {p.name for p in list_docs()["meeting_minutes"]}
    known_ids = set(buildings()["BUILDING_ID"])
    for i, c in enumerate(data["concerns"]):
        where = f"concern #{i + 1} ({c.get('file') if isinstance(c, dict) else '?'}, " \
                f"{c.get('school_name_as_written') if isinstance(c, dict) else '?'})"
        if not isinstance(c, dict):
            out["rejected"].append({"where": where, "reason": "record is not an object"})
            continue
        errs = []
        extra = set(c) - FIELDS
        if extra:
            errs.append(f"fields not allowed {sorted(extra)} (only the Appendix C.2 fields; never names)")
        if REQUIRED - set(c) or any(not c.get(k) for k in REQUIRED):
            errs.append(f"missing or empty required fields {sorted(k for k in REQUIRED if not c.get(k))}")
        if c.get("file") not in minutes:
            errs.append(f"unknown file '{c.get('file')}' (not in docs/SIMULATED_meeting_minutes/)")
        elif c.get("meeting_date") and c["meeting_date"] not in c["file"]:
            errs.append(f"meeting_date '{c['meeting_date']}' does not match file name")
        if c.get("speaker_role") and c["speaker_role"] not in ROLES:
            errs.append(f"speaker_role '{c['speaker_role']}' not in {sorted(ROLES)}")
        if c.get("topic") and c["topic"] not in TOPICS:
            errs.append(f"topic '{c['topic']}' not in {sorted(TOPICS)}")
        quote = c.get("quote")
        if quote and len(quote.split()) >= MAX_QUOTE_WORDS:
            errs.append(f"quote has {len(quote.split())} words (must be fewer than {MAX_QUOTE_WORDS})")
        for fld in ("concern_summary", "quote"):
            if c.get(fld) and NAME_PATTERN.search(c[fld]):
                errs.append(f"{fld} appears to contain a personal name ('{NAME_PATTERN.search(c[fld]).group(0)}')")
        if errs:
            out["rejected"].append({"where": where, "reason": "; ".join(errs)})
            continue
        m = match_building(c.get("school_name_as_written"), c.get("address_as_written"))
        given = c.get("building_id")
        if m["match_confidence"] < MATCH_MIN:
            if given in known_ids:
                m = {"building_id": given, "match_confidence": None, "match_method": "building_id from file (Python match failed)"}
                out["warnings"].append(f"{where}: Python could not match the school; using building_id {given} from the file")
            else:
                out["rejected"].append({"where": where, "reason": f"cannot match school to a building "
                                        f"(best {m['building_id']} at {m['match_confidence']}, {m['match_method']})"})
                continue
        elif given and given != m["building_id"]:
            out["warnings"].append(f"{where}: file says {given} but Python matched {m['building_id']}; using Python match")
        rec = {k: c.get(k) for k in FIELDS}
        rec.update({"building_id": m["building_id"], "match_confidence": m["match_confidence"],
                    "match_method": m["match_method"], "quote_checked": False})
        if quote:
            src = normalize(doc_text(c["file"]) or "")
            if normalize(quote).strip('"') in src:
                rec["quote_checked"] = True
            else:
                rec["quote"] = None
                out["warnings"].append(f"{where}: quote not found in the minutes text, removed (summary kept)")
        out["accepted"].append(rec)
    return out


@lru_cache(maxsize=None)
def status(path: str = str(DEFAULT_PATH)) -> dict:
    return load_and_validate(path)


def evidence_for(building_id: str, path: str = str(DEFAULT_PATH)) -> list[dict]:
    st = status(path)
    who = st["produced_by"] or "Grok Bot"
    items = []
    for c in sorted((c for c in st["accepted"] if c["building_id"] == building_id), key=lambda c: c["meeting_date"]):
        val = c["concern_summary"] + (f' Quote: "{c["quote"]}"' if c.get("quote") else "")
        items.append({"ref": f"concern:{c['file']}:{c['topic']}", "inputs": [], "produced_by": who,
                      "label": "SIMULATED",
                      "fact": f"Community concern, Facilities Subcommittee {c['meeting_date']} ({c['speaker_role']}, {c['topic']})",
                      "value": val, "file": f"docs/SIMULATED_meeting_minutes/{c['file']}",
                      "column": "concern_summary, quote", "key": f"BUILDING_ID={building_id};meeting_date={c['meeting_date']}"})
    return items


def write_status(path: Path | str = DEFAULT_PATH) -> dict:
    st = status(str(path))
    STATUS_PATH.parent.mkdir(exist_ok=True)
    STATUS_PATH.write_text(json.dumps(st, indent=1, default=str), encoding="utf-8")
    return st


def print_status(st: dict) -> None:
    print(f"Concerns file: {st['path']}  status: {st['status']}  produced_by: {st['produced_by']}")
    if st["message"]:
        print(f"  {st['message']}")
    print(f"  accepted: {len(st['accepted'])}   rejected: {len(st['rejected'])}   warnings: {len(st['warnings'])}")
    for r in st["rejected"]:
        print(f"  REJECTED {r['where']}: {r['reason']}")
    for w in st["warnings"]:
        print(f"  WARNING  {w}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print_status(load_and_validate(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATH))
