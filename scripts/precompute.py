"""Run Phases 2-3 end to end and write cache/candidates.json (plain Python, no network).

  python -m scripts.precompute
Prints the headline, every Money on the Table project, and the verify list.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from src.capital_plan import evaluate_sites
from src.db import REPO_ROOT, buildings
from src.evidence import EVIDENCE_SYSTEMS, building_context
from src.rules import load_rules, screen_building

CACHE = REPO_ROOT / "cache"


def _f(v):
    return f"${v:,.0f}"


def priority_parts(ctx: dict, wo_max: int, mot: bool) -> dict:
    conds = [ctx.get(f"building_systems:{k}:CONDITION_1_TO_5") for k in EVIDENCE_SYSTEMS]
    conds = [c for c in conds if c is not None]
    wo = sum(ctx.get(f"work_orders:{k}:count", 0) for k in EVIDENCE_SYSTEMS)
    ratio = ctx.get("derived::enrollment_to_capacity")
    return {
        "condition_severity": round((max(conds) - 1) / 4, 3) if conds else 0.0,
        "work_orders": round(wo / wo_max, 3) if wo_max else 0.0,
        "enrollment_vs_capacity": round(min(ratio, 1.0), 3) if ratio is not None else 0.0,
        "money_on_table": 1.0 if mot else 0.0,
        "_work_orders_count": wo,
        "_worst_condition": max(conds) if conds else None,
    }


def main() -> list[dict]:
    from src import concerns, fca_normalize
    for mod, name in ((fca_normalize, "FCA"), (concerns, "Concerns")):
        st = mod.write_status()
        print(f"{name} (Grok Bot file): {st['status']}"
              + (f", {len(st['accepted'])} accepted, {len(st['rejected'])} rejected" if st["status"] == "loaded"
                 else f" - {st['message']}"))
    rules = load_rules()
    ids = buildings()["BUILDING_ID"].tolist()
    screens = {bid: screen_building(bid) for bid in ids}
    ctxs = {bid: building_context(bid) for bid in ids}
    sites = evaluate_sites(screens)

    wo_max = max(sum(c.get(f"work_orders:{k}:count", 0) for k in EVIDENCE_SYSTEMS) for c in ctxs.values())
    weights = rules["priority_weights"]
    candidates = []
    for bid in ids:
        s = screens[bid]
        mine = [x for x in sites if x["building_id"] == bid and x["outcome"] != "ignored"]
        mot = [x for x in mine if x["money_on_table"]]
        parts = priority_parts(ctxs[bid], wo_max, bool(mot))
        score = round(100 * sum(weights[k] * parts[k] for k in weights), 1)
        verify = list(s["verify_list"]) + [
            f"FY27 {x['project_number']} '{x['project_name']}' (site '{x['site_text']}'): {x['reason']}"
            for x in mine if x["outcome"] == "verify"]
        candidates.append({
            "building_id": bid,
            "school_name": s["school_name"],
            "programs": s["programs"],
            "program_status": s["program_status"],
            "eligibility": s["eligibility"],
            "evidence": s["evidence"],
            "in_msba_pipeline": s["in_msba_pipeline"],
            "pipeline_match": s["pipeline_match"],
            "capital_plan_matches": mine,
            "money_on_table": bool(mot),
            "est_state_share_low": sum(x["est_state_share_low"] for x in mot),
            "est_state_share_high": sum(x["est_state_share_high"] for x in mot),
            "estimate_label": rules["money"]["label"],
            "priority_score": score,
            "priority_parts": {k: v for k, v in parts.items()},
            "verify_list": verify,
        })

    CACHE.mkdir(exist_ok=True)
    (CACHE / "candidates.json").write_text(json.dumps(candidates, indent=1, default=str), encoding="utf-8")
    meta = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "buildings": len(candidates), "all_fy27_sites": sites}
    (CACHE / "capital_plan_matches.json").write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")
    from src.capital_plan import slippage
    slip = slippage()
    (CACHE / "slippage.json").write_text(json.dumps(slip, indent=1, default=str), encoding="utf-8")
    # Evidence packs for the top 5 buildings, ready to attach to the Grok Bot "SOI Drafter"
    from src.soi import export_pack
    top5 = sorted((c for c in candidates if c["programs"]), key=lambda c: -c["priority_score"])[:5]  # eligible only
    packs = [export_pack(c).name for c in top5]
    from src.soi import publish_packs
    published = publish_packs(candidates)
    report(candidates, sites)
    flagged = [r for r in slip if r["flags"]]
    print(f"Slippage FY24-27: {len(slip)} BPS projects, {len(flagged)} flagged -> cache/slippage.json")
    print(f"Evidence packs for the top 5 eligible buildings: {', '.join(packs)} (in exports/)")
    print(f"Published {len(published)} evidence packs to evidence_packs/ (commit + push for the Grok Bot)")
    return candidates


def report(candidates: list[dict], sites: list[dict]) -> None:
    mot = [x for x in sites if x["money_on_table"]]
    lo = sum(x["est_state_share_low"] for x in mot)
    hi = sum(x["est_state_share_high"] for x in mot)
    projects = sorted({x["project_number"] for x in mot})
    label = load_rules()["money"]["label"]
    print("=" * 100)
    print(f"HEADLINE: {len(projects)} FY27 projects ({len(mot)} school sites), "
          f"estimated potential state share {_f(lo)}-{_f(hi)} ({label})")
    print("=" * 100)
    print("\nMONEY ON THE TABLE")
    for x in mot:
        print(f"- {x['project_number']} {x['project_name']}\n"
              f"    site '{x['site_text']}' ({x['site_source']}) -> {x['building_id']} {x['school_name']}\n"
              f"    confidence {x['match_confidence']} ({x['match_method']}); scope {x['scope']}; programs {x['programs_used']}\n"
              f"    amount {_f(x['fy27_amount'])} of total {_f(x['total_budget'])} ({x['n_sites']} school(s)); "
              f"state share {_f(x['est_state_share_low'])}-{_f(x['est_state_share_high'])}\n"
              f"    basis: {x['amount_basis']}")
    print("\nVERIFY LIST (FY27 projects, not in headline)")
    for x in [s for s in sites if s["outcome"] == "verify"]:
        rng = (f"; would be {_f(x['est_state_share_low'])}-{_f(x['est_state_share_high'])}"
               if "est_state_share_low" in x else "")
        print(f"- {x['project_number']} {x['project_name']} | site '{x['site_text']}' -> {x['building_id']} "
              f"{x['school_name']} | {x['reason']}{rng}")
    print("\nNOT ELIGIBLE (MSBA-fitting scope only, with reason)")
    for x in sites:
        if x["outcome"] == "not_eligible" and (x["programs_fit"] or x["tentative_scope"]):
            print(f"- {x['project_number']} {x['project_name']} | '{x['site_text']}' -> {x['building_id']} | {x['reason']}")
    other = [x for x in sites if x["outcome"] in ("not_eligible", "ignored") and not (x["programs_fit"] or x["tentative_scope"])]
    print(f"\n{len(other)} other FY27 rows: scope fits no MSBA program, already MSBA, or no school matched "
          f"(all listed in cache/capital_plan_matches.json)")
    top = sorted(candidates, key=lambda c: -c["priority_score"])[:10]
    print("\nTOP 10 PRIORITY SCORES")
    for c in top:
        print(f"  {c['priority_score']:5.1f}  {c['building_id']:8s} {c['school_name']:45s} programs={c['programs']} "
              f"MOT={c['money_on_table']}")
    print(f"\nWrote cache/candidates.json ({len(candidates)} buildings)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
