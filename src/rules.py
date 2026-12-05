"""Eligibility screen: apply config/rules.yaml to every building (Phase 2).

Plain Python. Each rule result: rule_id, program, passed (True / False / None =
unknown), detail, evidence_ids, plus required / assumption / source for the app.

Program status per building:
  pass   = every required rule in the program's groups passed
  fail   = at least one required rule failed
  verify = no required rule failed, but at least one had missing data

Run:
  python -m src.rules             -> counts per program
  python -m src.rules BPS-031     -> full eligibility + evidence for one building
"""
from __future__ import annotations

import math
import sys
from functools import lru_cache

import yaml

from src.db import REPO_ROOT, buildings


@lru_cache(maxsize=None)
def load_rules() -> dict:
    with open(REPO_ROOT / "config" / "rules.yaml", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    for r in cfg["rules"]:
        if not r.get("source"):
            raise ValueError(f"Rule {r['rule_id']} has no source")
        r.setdefault("required", True)
        r.setdefault("assumption", False)
    return cfg


def constant(name: str):
    return load_rules()["constants"][name]["value"]


def _resolve(value):
    if isinstance(value, dict) and "const" in value:
        return constant(value["const"])
    if isinstance(value, dict) and "const_scope" in value:
        return load_rules()["msba_scope"][value["const_scope"]]["value"]
    return value


def _missing(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v)) or (isinstance(v, str) and not v.strip())


def _compare(actual, op: str, target):
    """Return True / False / None. Always plain Python bools (numpy bools break `is False`)."""
    res = _compare_raw(actual, op, target)
    return None if res is None else bool(res)


def _compare_raw(actual, op: str, target):
    if op == "is_null_or_<":
        return True if _missing(actual) else actual < target
    if _missing(actual):
        return None
    if op == "==":
        return actual == target
    if op == "!=":
        return actual != target
    if op == "<=":
        return actual <= target
    if op == "<":
        return actual < target
    if op == ">=":
        return actual >= target
    if op == ">":
        return actual > target
    if op == "in":
        return actual in target
    if op == "not_in":
        return actual not in target
    raise ValueError(f"Unknown op {op}")


def _leaf_ref(check: dict) -> str:
    if "derived" in check:
        return f"derived::{check['derived']}"
    return f"{check['file']}:{check.get('system') or ''}:{check['column']}"


def _show(v) -> str:
    if _missing(v):
        return "missing"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def evaluate(check: dict, ctx: dict) -> tuple[bool | None, list[str], list[str]]:
    """Return (passed, detail parts, refs used)."""
    if check.get("manual"):
        return None, ["not checked: no data, staff must confirm"], []
    if "all" in check or "any" in check:
        mode = "all" if "all" in check else "any"
        results = [evaluate(c, ctx) for c in check[mode]]
        vals = [r[0] for r in results]
        parts = [p for r in results for p in r[1]]
        if mode == "all":
            used = [ref for r in results for ref in r[2]]
            passed = False if False in vals else (None if None in vals else True)
        else:
            hits = [r for r in results if r[0] is True]
            used = [ref for r in (hits or results) for ref in r[2]]
            passed = True if hits else (None if None in vals else False)
        return passed, parts, used
    ref = _leaf_ref(check)
    actual = ctx.get(ref)
    target = _resolve(check["value"])
    passed = _compare(actual, check["op"], target)
    name = check.get("derived") or (f"{check['system']}.{check['column']}" if check.get("system") else check["column"])
    mark = {True: "yes", False: "no", None: "unknown"}[passed]
    return passed, [f"{name} = {_show(actual)} (needs {check['op']} {_show(target)}): {mark}"], [ref]


def _evidence_ids(refs: list[str], ev_by_ref: dict) -> list[str]:
    ids: list[str] = []
    for ref in refs:
        it = ev_by_ref.get(ref)
        if not it:
            continue
        for r in [ref] + it["inputs"]:
            if r in ev_by_ref and ev_by_ref[r]["id"] not in ids:
                ids.append(ev_by_ref[r]["id"])
    return sorted(ids, key=lambda x: int(x[1:]))


def screen_building(building_id: str) -> dict:
    from src.evidence import build_evidence, building_context, public_view
    cfg = load_rules()
    ctx = building_context(building_id)
    ev = build_evidence(building_id, ctx)
    ev_by_ref = {it["ref"]: it for it in ev}

    results = []
    for r in cfg["rules"]:
        passed, parts, refs = evaluate(r["check"], ctx)
        results.append({
            "rule_id": r["rule_id"], "program": r["program"], "passed": passed,
            "detail": "; ".join(parts), "evidence_ids": _evidence_ids(refs, ev_by_ref),
            "description": r["description"], "required": r["required"], "assumption": r["assumption"],
            "source": r["source"], "data_note": r.get("data_note"),
        })

    status, verify = {}, list(ctx["_pipeline"]["verify"])
    for prog, groups in cfg["programs"].items():
        req = [x for x in results if x["program"] in groups and x["required"]]
        if any(x["passed"] is False for x in req):
            status[prog] = "fail"
        elif any(x["passed"] is None for x in req):
            status[prog] = "verify"
            missing = [x["rule_id"] for x in req if x["passed"] is None]
            verify.append(f"{prog}: data missing for {', '.join(missing)}; check by hand")
        else:
            status[prog] = "pass"

    b = buildings().set_index("BUILDING_ID").loc[building_id]
    ps = ctx["_pipeline"]
    return {
        "building_id": building_id,
        "school_name": b["SCHOOL_NAME_BUILDBPS"],
        "programs": [p for p, s in status.items() if s == "pass"],
        "program_status": status,
        "eligibility": results,
        "evidence": public_view(ev),
        "in_msba_pipeline": ps["in_msba_pipeline"],
        "pipeline_match": ps["pipeline_match"],
        "verify_list": verify,
    }


@lru_cache(maxsize=None)
def screen_all() -> tuple:
    return tuple(screen_building(bid) for bid in buildings()["BUILDING_ID"])


def print_counts() -> None:
    res = screen_all()
    progs = list(load_rules()["programs"])
    print(f"Buildings screened: {len(res)}")
    print(f"In MSBA pipeline (active project, confidence >= 85): {sum(r['in_msba_pipeline'] for r in res)}")
    print(f"Buildings with a verify item: {sum(bool(r['verify_list']) for r in res)}")
    print(f"\n{'program':20s} {'pass':>5s} {'verify':>7s} {'fail':>5s}")
    for p in progs:
        c = [r["program_status"][p] for r in res]
        print(f"{p:20s} {c.count('pass'):5d} {c.count('verify'):7d} {c.count('fail'):5d}")
    print(f"Any program: {sum(bool(r['programs']) for r in res)} buildings")
    print("\nWhy buildings fail (required rules, count of buildings failing each):")
    rules = load_rules()["rules"]
    for rule in rules:
        if not rule["required"]:
            continue
        n_fail = sum(1 for r in res for x in r["eligibility"] if x["rule_id"] == rule["rule_id"] and x["passed"] is False)
        n_unk = sum(1 for r in res for x in r["eligibility"] if x["rule_id"] == rule["rule_id"] and x["passed"] is None)
        print(f"  {rule['rule_id']:32s} fail {n_fail:4d}   unknown {n_unk:4d}")
    for p in progs:
        if all(r["program_status"][p] != "pass" for r in res) or all(r["program_status"][p] == "pass" for r in res):
            print(f"\nWARNING: {p} passes for 0 or all buildings. Stop and explain.")


def print_building(building_id: str) -> None:
    r = screen_building(building_id)
    print(f"{r['building_id']}  {r['school_name']}")
    print(f"Programs passed: {r['programs'] or 'none'}   status: {r['program_status']}")
    print(f"In MSBA pipeline: {r['in_msba_pipeline']}  {r['pipeline_match']}")
    print("\nELIGIBILITY")
    for x in r["eligibility"]:
        mark = {True: "PASS", False: "FAIL", None: "----"}[x["passed"]]
        tags = ("" if x["required"] else " [advisory]") + (" [ASSUMPTION]" if x["assumption"] else "")
        print(f"  {mark} {x['rule_id']} ({x['program']}){tags}\n       {x['description']}\n"
              f"       {x['detail']}\n       evidence: {', '.join(x['evidence_ids']) or '-'}\n"
              f"       source: {x['source']}")
    print("\nEVIDENCE")
    for e in r["evidence"]:
        print(f"  [{e['id']}] {e['fact']}: {e['value']}  ({e['label']}, {e['file']}, {e['column']}; {e['key']})")
    print("\nVERIFY LIST")
    for v in r["verify_list"] or ["(none)"]:
        print(f"  {v}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1:
        print_building(sys.argv[1])
    else:
        print_counts()
