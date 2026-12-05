"""Phase 6 check: export a pack, validate test drafts, approve into a TEMPORARY audit log.

  python -m scripts.check_phase6

The drafts below are hand-written test drafts (not Grok Bot output). The approval goes to a
temporary folder, so cache/audit_log.csv and cache/drafts/ are not touched.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from src import audit
from src.db import REPO_ROOT
from src.soi import export_pack, pack_code
from src.validator import validate

BID = "BPS-055"

VALID = """Statement of Interest: Mather Elementary (BPS-055)

**Building and program**
Mather Elementary is an occupied school built in 1905 with 76,974 square feet. [E1][E2][E4]
The building screens for the Accelerated Repair Program, which covers roofs, windows/doors and heat pump conversions in existing school buildings. [E53]

**Deficiencies**
The roof was last replaced in 2003, which meets the MSBA criterion of a roof installed in or before 2006. [E13][E54]
The roof has flashing failures at parapets and ponding at drains. [E15]
The boiler is past its service life with frequent lockouts and is rated 4 (Poor). [E26][E27]

**Impact on students and operations**
Staff opened 11 roof work orders and 7 boiler work orders since Dec 2021. [E43][E45]

**Enrollment and capacity**
Enrollment in SY2026 was 479 against a design capacity of 580. [E7][E9]

**Why now**
The City's FY27-31 capital plan includes the Mather School Envelope project with a total budget of $4,420,000. [E52]

Unused evidence:
- [E24] Window replacement cost of $7,100,000 not used because windows do not meet the age criterion.
- [E10] Projected enrollment not needed for this program.

This is a hackathon exercise using public and simulated data. It is not BPS policy.
"""

BAD = """**Deficiencies**
The roof was last replaced in 2003. [E13]
The roof leaks into classrooms every winter and affects hundreds of students.
The boiler replacement will cost $2,500,000. [E30]
Ventilation is rated 5 (Critical). [E99]
"""

EDGE = """## Building and program
Mather Elementary was built in 1905 [E2]. Its design capacity is 580 students. [E7]
1. The roof replacement cost is $1,579,000. [E18]
- Ventilation is rated 5 (Critical) [E38, E40].
"""


def show(title: str, res: dict) -> None:
    print(f"\n--- {title}: OVERALL {res['overall']} ({res['summary']}; {res['word_count']} words)")
    for it in res["items"]:
        if it["kind"] != "sentence":
            print(f"   [{it['kind']:10s}] {it['text'][:90]}")
            continue
        mark = "PASS" if it["passed"] else "FAIL"
        print(f"   {mark} {it['text'][:95]}")
        for r in it["reasons"]:
            print(f"        -> {r}")
        for w in it.get("warnings", []):
            print(f"        (warning) {w}")
    for w in res["warnings"]:
        print(f"   WARNING: {w}")
    if res["appendix_text"]:
        print(f"   [appendix, not validated] {res['appendix_text'].splitlines()[0]} ...")


def main() -> None:
    c = {x["building_id"]: x for x in json.loads((REPO_ROOT / "cache" / "candidates.json").read_text(encoding="utf-8"))}[BID]
    print("=" * 90 + f"\n1. EXPORT EVIDENCE PACK\n" + "=" * 90)
    p = export_pack(c)
    lines = p.read_text(encoding="utf-8").splitlines()
    print(f"Wrote {p} ({len(lines)} lines, {len(c['evidence'])} evidence items). First evidence lines:")
    for ln in [l for l in lines if l.startswith("[E")][:3]:
        print("   " + ln)

    print("\n" + "=" * 90 + "\n2. VALIDATOR\n" + "=" * 90)
    ev = c["evidence"]
    code = pack_code(c)
    valid = f"{code}\n\n{VALID}"
    show("Draft with an uncited sentence, an invented number and an unknown tag",
         validate(BAD, ev, BID, c["school_name"]))
    show("Format edge cases (tag before period, list numbering, [E38, E40])", validate(EDGE, ev, BID, c["school_name"]))
    good = validate(valid, ev, BID, c["school_name"], code)
    show("Same valid draft but with NO pack code (bot did not read the pack)", validate(VALID, ev, BID, c["school_name"], code))
    show("Same valid draft with an OLD pack code", validate(valid.replace(code, code[:-6] + "000000"), ev, BID, c["school_name"], code))
    show("Valid bot-style draft (title, headings, unused-evidence list, disclaimer)", good)

    print("\n" + "=" * 90 + "\n3. APPROVE (temporary audit log; the real one is cache/audit_log.csv)\n" + "=" * 90)
    tmp = Path(tempfile.mkdtemp())
    try:
        audit.log_action(BID, "approve", "", "grok_bot", good["overall"], VALID, path=tmp / "audit_log.csv")
    except ValueError as e:
        print(f"Approve with no reviewer name -> refused: {e}")
    try:
        bad = validate(BAD, ev, BID)
        audit.log_action(BID, "approve", "Test Reviewer", "grok_bot", bad["overall"], BAD, path=tmp / "audit_log.csv")
    except ValueError as e:
        print(f"Approve a FAIL draft -> refused: {e}")
    audit.save_draft(BID, VALID, "grok_bot", good, "approved", "Test Reviewer", drafts_dir=tmp / "drafts")
    row = audit.log_action(BID, "approve", "Test Reviewer", "grok_bot", good["overall"], VALID,
                           good["word_count"], "check_phase6 test", path=tmp / "audit_log.csv")
    print("Approved. Audit log row:")
    print("   " + (tmp / "audit_log.csv").read_text(encoding="utf-8").replace("\n", "\n   "))
    _ = row


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
