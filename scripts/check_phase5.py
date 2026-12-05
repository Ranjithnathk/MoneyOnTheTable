"""Phase 5 check: Grok Bot file loaders with missing, good and bad files.

  python -m scripts.check_phase5

Uses tests/fixtures/ (hand-written test data, NOT Grok Bot output). Never touches cache/.
"""
from __future__ import annotations

import sys

from src import concerns, fca_normalize
from src.db import REPO_ROOT

FIX = REPO_ROOT / "tests" / "fixtures"


def main() -> None:
    print("=" * 90 + "\n1. FILES MISSING (must not crash)\n" + "=" * 90)
    fca_normalize.print_status(fca_normalize.load_and_validate(FIX / "does_not_exist.json"))
    concerns.print_status(concerns.load_and_validate(FIX / "does_not_exist.json"))

    print("\n" + "=" * 90 + "\n2. BAD RECORDS (one of each kind; each must be listed with a reason)\n" + "=" * 90)
    fca_normalize.print_status(fca_normalize.load_and_validate(FIX / "fca_bad.json"))
    print()
    concerns.print_status(concerns.load_and_validate(FIX / "concerns_bad.json"))

    print("\n" + "=" * 90 + "\n3. GOOD SAMPLE: 3 FCA conversions and 3 concerns to verify against the PDFs\n" + "=" * 90)
    st = fca_normalize.load_and_validate(FIX / "fca_good.json")
    fca_normalize.print_status(st)
    shown = set()
    for r in st["accepted"]:
        if r["consultant"] in shown:
            continue
        shown.add(r["consultant"])
        print(f"\n  [{r['file']}] Consultant {r['consultant']} - scale: {r['rating_scale']}\n"
              f"    {r['system']}: original '{r['original_rating']}' -> normalized {r['normalized_1_to_5']} "
              f"({r['conversion_reason']})\n"
              f"    our systems data: {r['data_condition_1_to_5']}  difference: {r['difference']}  conflict: {r['conflict']}")
    st = concerns.load_and_validate(FIX / "concerns_good.json")
    print()
    concerns.print_status(st)
    for c in st["accepted"]:
        print(f"\n  [{c['file']}] '{c['school_name_as_written']}' -> {c['building_id']} "
              f"(confidence {c['match_confidence']}, {c['match_method']})\n"
              f"    {c['speaker_role']} / {c['topic']}: {c['concern_summary']}\n"
              f"    quote: \"{c['quote']}\"  (found in minutes: {c['quote_checked']})")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
