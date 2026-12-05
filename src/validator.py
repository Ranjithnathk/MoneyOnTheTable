"""SOI draft validator: citation and number checks. Plain Python, no LLM (Phase 6).

How a draft is read:
- Everything from an "unused evidence" heading on is the bot's appendix. It is shown to the
  reviewer but not validated, and it is never part of the approved SOI text.
- Lines that are one of the five section headings (Building and program; Deficiencies;
  Impact on students and operations; Enrollment and capacity; Why now) are skipped.
- A short first line that names the building (a title) and the disclaimer line are skipped.
- Everything else is split into sentences. Evidence tags written after the period
  ("... overnight. [E2][E5]") stay with their sentence.

Per sentence:
- FAIL if it has no [E#] tag.
- FAIL if a tag is not in this building's evidence pack.
- FAIL if a number ($, %, counts, years) does not appear in any evidence fact or value.
  Numbers are compared after removing $ and commas: $1,579,000 = 1,579,000 = 1579000.
- WARN (not fail) if the number is in the pack but not in the evidence the sentence cites.
Overall PASS only if every checked sentence passes and there is at least one sentence.
Word-number spellings ("two") are not checked.
"""
from __future__ import annotations

import re

SECTIONS = ["building and program", "deficiencies", "impact on students and operations",
            "enrollment and capacity", "why now"]
UNUSED_HEADING = re.compile(r"^\W*(unused evidence|evidence (not used|i did not use|that was not used)|not used)\b", re.I)
TAG_GROUP = re.compile(r"\[\s*(E\d+(?:\s*[,;]\s*E?\d+)*)\s*\]", re.I)
NUMBER = re.compile(r"(?<![A-Za-z])\$?\d[\d,]*(?:\.\d+)?%?")
BUILDING_ID = re.compile(r"\bBPS-\d+[A-Z]?\b")
DISCLAIMER = re.compile(r"hackathon exercise|simulated findings are not real", re.I)
MAX_WORDS = 400


def _clean_line(line: str) -> str:
    s = line.strip().replace("**", "").replace("__", "")
    s = re.sub(r"^\s*(#+|[-*•]|\d+[.)])\s*", "", s)
    return s.strip().rstrip(":").strip()


def _is_heading(line: str) -> bool:
    s = re.sub(r"[^a-z ]", " ", _clean_line(line).lower().replace("&", " and "))
    s = re.sub(r"\s+", " ", s).strip()
    return s in SECTIONS


def tags_in(text: str) -> list[str]:
    out = []
    for g in TAG_GROUP.findall(text):
        for t in re.split(r"\s*[,;]\s*", g):
            t = t.upper()
            out.append(t if t.startswith("E") else f"E{t}")
    return out


def norm_number(tok: str) -> str:
    t = tok.replace("$", "").replace(",", "").rstrip("%")
    try:
        f = float(t)
    except ValueError:
        return t
    return str(int(f)) if f.is_integer() else str(f)


def numbers_in(text: str) -> list[str]:
    text = TAG_GROUP.sub(" ", text)
    text = BUILDING_ID.sub(" ", text)
    return [n.rstrip(",.") for n in NUMBER.findall(text) if n.rstrip(",.")]


def split_sentences(para: str) -> list[str]:
    """Split a paragraph; leading tag groups move back to the previous sentence."""
    parts = re.split(r"(?<=[.!?])\s+", para.strip())
    out: list[str] = []
    for p in parts:
        lead = re.match(r"^((?:\s*\[[^\]]*\])+)\s*(.*)$", p)
        if lead and out:
            out[-1] = f"{out[-1]} {lead.group(1).strip()}"
            p = lead.group(2)
        if p.strip():
            out.append(p.strip())
    return out


PACK_LINE = re.compile(r"PACK\s+(BPS-\d+[A-Z]?)\s+v([0-9a-f]{6})", re.I)


def check_pack_code(draft: str, expected: str | None) -> tuple[bool | None, str]:
    """The bot must start its draft with the pack's version line. Catches a stale or failed read."""
    if not expected:
        return None, "no pack code to check"
    m = PACK_LINE.search(draft)
    if not m:
        return False, (f"pack code missing: the draft must start with '{expected}' (proves the bot read the "
                       "current evidence pack)")
    found = f"PACK {m.group(1).upper()} v{m.group(2).lower()}"
    if found != expected:
        return False, (f"pack code '{found}' does not match the current pack '{expected}': the bot read an "
                       "old or different pack; re-export / push and draft again")
    return True, f"pack code {found} matches"


def validate(draft: str, evidence: list[dict], building_id: str = "", school_name: str = "",
             pack_code: str | None = None) -> dict:
    ev = {e["id"]: e for e in evidence}
    allowed_all: set[str] = set()
    allowed_by_id: dict[str, set[str]] = {}
    for e in evidence:
        nums = {norm_number(n) for n in numbers_in(f"{e['fact']} {e['value']}")}
        allowed_by_id[e["id"]] = nums
        allowed_all |= nums

    lines = draft.replace("\r\n", "\n").split("\n")
    body, appendix, in_appendix = [], [], False
    for ln in lines:
        if not in_appendix and UNUSED_HEADING.match(_clean_line(ln)):
            in_appendix = True
        (appendix if in_appendix else body).append(ln)

    items, first_text_seen = [], False
    for ln in body:
        if not ln.strip():
            continue
        clean = _clean_line(ln)
        if PACK_LINE.search(clean) and not tags_in(clean):
            items.append({"text": clean, "kind": "pack code", "passed": None, "reasons": [], "tags": []})
            continue
        if _is_heading(ln):
            items.append({"text": clean, "kind": "heading", "passed": None, "reasons": [], "tags": []})
            continue
        if DISCLAIMER.search(clean) and not tags_in(clean):
            items.append({"text": clean, "kind": "disclaimer", "passed": None, "reasons": [], "tags": []})
            continue
        if (not first_text_seen and len(clean.split()) <= 14 and not clean.endswith(".") and not tags_in(clean)
                and (building_id.lower() in clean.lower() or (school_name and school_name.split(",")[0].lower() in clean.lower())
                     or "statement of interest" in clean.lower())):
            first_text_seen = True
            items.append({"text": clean, "kind": "title", "passed": None, "reasons": [], "tags": []})
            continue
        first_text_seen = True
        for sent in split_sentences(clean):
            tags = tags_in(sent)
            reasons, warns = [], []
            if not tags:
                reasons.append("no evidence tag [E#]")
            unknown = [t for t in tags if t not in ev]
            if unknown:
                reasons.append(f"unknown evidence tag(s) {', '.join(unknown)} (not in this building's pack)")
            cited = set().union(*(allowed_by_id.get(t, set()) for t in tags)) if tags else set()
            for n in numbers_in(sent):
                nn = norm_number(n)
                if nn not in allowed_all:
                    reasons.append(f"number {n} is not in the evidence pack")
                elif tags and nn not in cited:
                    warns.append(f"number {n} is in the pack but not in the cited evidence {', '.join(tags)}")
            items.append({"text": sent, "kind": "sentence", "passed": not reasons, "reasons": reasons,
                          "warnings": warns, "tags": tags})

    sentences = [i for i in items if i["kind"] == "sentence"]
    body_text = "\n".join(body).strip()
    words = len(TAG_GROUP.sub(" ", body_text).split())
    warnings = []
    if words >= MAX_WORDS:
        warnings.append(f"draft body has {words} words (prompt asks for under {MAX_WORDS})")
    missing_sections = [s for s in SECTIONS if not any(i["kind"] == "heading" and _clean_line(i["text"]).lower().startswith(s.split()[0]) for i in items)]
    if sentences and missing_sections:
        warnings.append(f"section headings not found: {', '.join(missing_sections)}")
    n_fail = sum(1 for s in sentences if not s["passed"])
    code_ok, code_msg = check_pack_code(body_text, pack_code)
    overall = "PASS" if sentences and n_fail == 0 and code_ok is not False else "FAIL"
    summary = f"{len(sentences)} sentences checked, {n_fail} failed" if sentences else "no sentences found"
    if code_ok is False:
        summary += "; " + code_msg
    return {
        "overall": overall,
        "pack_code_ok": code_ok,
        "pack_code_message": code_msg,
        "summary": summary,
        "items": items,
        "body_text": body_text,
        "appendix_text": "\n".join(appendix).strip(),
        "word_count": words,
        "warnings": warnings,
        "cited_ids": sorted({t for s in sentences for t in s["tags"]}, key=lambda x: int(x[1:]) if x[1:].isdigit() else 0),
    }
