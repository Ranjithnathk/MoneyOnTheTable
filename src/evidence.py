"""Evidence pack per building, with stable IDs E1, E2, ... (Phase 2).

Every item: id, fact, value, file, key, column, label, produced_by.
Items are always built in the same order, so IDs are stable for a building
as long as the data does not change. Each item also has an internal `ref`
(e.g. "building_systems:roof:CONDITION_1_TO_5") that rules use to cite it.
Derived items (ratios, counts) list their `inputs` refs. Their label is the
weakest label among the inputs (SIMULATED if any input is simulated).
"""
from __future__ import annotations

import math
from functools import lru_cache

import pandas as pd

from src import db
from src.pipeline import MSBA_FILE, pipeline_status

WORK_ORDERS_SINCE = "2021-12-01"
PROJECTION_YEAR = 2031          # 5 years after SY2026
ENROLLMENT_YEAR = 2026

EVIDENCE_SYSTEMS = ["roof", "windows_doors", "boiler", "heating_distribution", "ventilation"]
SP1_SYSTEMS = ["roof", "exterior_walls", "fire_alarm", "sprinklers"]
SP5_SYSTEMS = ["roof", "windows_doors", "boiler", "heating_distribution", "ventilation"]

FILES = {
    "buildings": "DERIVED_school_buildings.csv",
    "building_attributes": "SIMULATED_building_attributes.csv",
    "building_systems": "SIMULATED_building_systems.csv",
    "work_orders": "SIMULATED_work_orders.csv",
    "buildbps_2015": "PUBLIC_schools_buildbps_2015-16.csv",
    "enrollment_history": "PUBLIC_enrollment_history.csv",
    "enrollment_projection": "SIMULATED_enrollment_projection.csv",
    "msba": MSBA_FILE,
}
_LABEL_RANK = {"PUBLIC": 0, "EXTERNAL": 1, "DERIVED": 2, "SIMULATED": 3}


def label_for(file: str) -> str:
    for lab in ("PUBLIC", "DERIVED", "SIMULATED"):
        if file.startswith(lab):
            return lab
    raise ValueError(f"No label prefix on {file}")


def _blank(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v)) or (isinstance(v, str) and not v.strip())


def fmt_money(v) -> str:
    return f"${v:,.0f}"


def fmt_int(v) -> str:
    return f"{int(v)}"


# ---------------------------------------------------------------------------
# Building context: every value the rules and evidence need, for one building
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _tables():
    b = db.buildings().set_index("BUILDING_ID")
    a = db.building_attributes().set_index("BUILDING_ID")
    s = db.building_systems()
    w = db.work_orders()
    w = w[w["DATE_OPENED"] >= WORK_ORDERS_SINCE]
    bb = db.buildbps_2015().set_index("BUILDING_ID")
    eh = db.enrollment_history()
    e26 = eh[eh["sy"] == ENROLLMENT_YEAR].set_index("org_code")["total_cnt"]
    ep = db.enrollment_projection()
    ep = ep[ep["SCHOOL_YEAR"] == PROJECTION_YEAR].set_index("DESE_SCHOOL_CODE")["PROJECTED_ENROLLMENT"]
    # Capacity per DESE code = sum over all buildings that share the code.
    cap = b.join(a)[["DESE_SCHOOL_CODE", "DESIGN_CAPACITY_SIM"]].dropna(subset=["DESE_SCHOOL_CODE"])
    cap_by_code = cap.groupby("DESE_SCHOOL_CODE")["DESIGN_CAPACITY_SIM"].sum()
    bldgs_by_code = cap.reset_index().groupby("DESE_SCHOOL_CODE")["BUILDING_ID"].apply(list)
    return b, a, s, w, bb, e26, ep, cap_by_code, bldgs_by_code


def building_context(building_id: str) -> dict:
    """Values keyed by ref, plus raw pieces used to write evidence."""
    b, a, s, w, bb, e26, ep, cap_by_code, bldgs_by_code = _tables()
    if building_id not in b.index:
        raise KeyError(f"Unknown building {building_id}")
    ctx: dict[str, object] = {}
    row, attr = b.loc[building_id], a.loc[building_id]
    for col in ["YEAR_BUILT", "MSBA_YEAR_RENOVATED", "TOTAL_GSF", "OVERALL_BUILDING_CONDITION_2015",
                "DESE_SCHOOL_CODE", "SCHOOL_NAME_BUILDBPS"]:
        ctx[f"buildings::{col}"] = row[col]
    for col in ["BUILDING_STATUS_SIM", "DESIGN_CAPACITY_SIM", "FCI_SIM"]:
        ctx[f"building_attributes::{col}"] = attr[col]
    ctx["buildbps_2015::SMMA_FA_Building_suitability_school"] = (
        bb.loc[building_id, "SMMA_FA_Building_suitability_school"] if building_id in bb.index else None)

    sys_rows = s[s["BUILDING_ID"] == building_id].set_index("SYSTEM_KEY")
    for key, r in sys_rows.iterrows():
        for col in ["SYSTEM", "INSTALL_OR_LAST_REPLACED", "CONDITION_1_TO_5", "CONDITION_LABEL", "DEFICIENCY",
                    "REPAIR_COST_USD", "REPLACEMENT_COST_USD", "URGENCY"]:
            ctx[f"building_systems:{key}:{col}"] = r[col]

    wo = w[w["BUILDING_ID"] == building_id]
    for key in EVIDENCE_SYSTEMS:
        ctx[f"work_orders:{key}:count"] = int((wo["SYSTEM_KEY"] == key).sum())
    steam_wo = int(wo["DESCRIPTION"].str.contains("steam", case=False, na=False).sum())

    # Enrollment and capacity (school level when buildings share a DESE code)
    code = row["DESE_SCHOOL_CODE"]
    enr = e26.get(code) if isinstance(code, str) else None
    proj = ep.get(code) if isinstance(code, str) else None
    cap = cap_by_code.get(code) if isinstance(code, str) else attr["DESIGN_CAPACITY_SIM"]
    shared = bldgs_by_code.get(code, [building_id]) if isinstance(code, str) else [building_id]
    ctx["enrollment_history::total_cnt"] = enr
    ctx["enrollment_projection::PROJECTED_ENROLLMENT"] = proj
    ctx["_capacity_for_ratio"] = cap
    ctx["_shared_buildings"] = shared
    ctx["derived::enrollment_to_capacity"] = round(enr / cap, 2) if not _blank(enr) and cap else None
    ctx["derived::projected_enrollment_to_capacity"] = round(proj / cap, 2) if not _blank(proj) and cap else None

    # Statutory-priority indicators and steam
    ctx["derived::sp1_critical_immediate_count"] = int(sum(
        1 for k in SP1_SYSTEMS if k in sys_rows.index
        and sys_rows.loc[k, "CONDITION_1_TO_5"] == 5 and sys_rows.loc[k, "URGENCY"] == "Immediate"))
    ctx["_sp1_systems"] = [k for k in SP1_SYSTEMS if k in sys_rows.index
                           and sys_rows.loc[k, "CONDITION_1_TO_5"] == 5 and sys_rows.loc[k, "URGENCY"] == "Immediate"]
    from src.rules import constant  # local import: rules imports this module
    poor = constant("poor_condition_min")
    ctx["_sp5_systems"] = [k for k in SP5_SYSTEMS if k in sys_rows.index and sys_rows.loc[k, "CONDITION_1_TO_5"] >= poor]
    ctx["derived::sp5_poor_energy_systems_count"] = len(ctx["_sp5_systems"])
    steam_sys = [k for k in ("boiler", "heating_distribution") if k in sys_rows.index
                 and "steam" in str(sys_rows.loc[k, "DEFICIENCY"]).lower()]
    ctx["_steam_systems"], ctx["_steam_wo"] = steam_sys, steam_wo
    ctx["derived::steam_evidence"] = bool(steam_sys or steam_wo)

    ps = pipeline_status(building_id)
    ctx["derived::in_msba_pipeline"] = ps["in_msba_pipeline"]
    ctx["_pipeline"] = ps
    return ctx


# ---------------------------------------------------------------------------
# Evidence list
# ---------------------------------------------------------------------------
def build_evidence(building_id: str, ctx: dict | None = None) -> list[dict]:
    ctx = ctx or building_context(building_id)
    items: list[dict] = []
    code = ctx["buildings::DESE_SCHOOL_CODE"]

    def add(ref, fact, value, file_key, column, key, inputs=None, label=None, file=None):
        f = file or FILES[file_key]
        items.append({"ref": ref, "fact": fact, "value": value, "file": f, "key": key, "column": column,
                      "label": label or label_for(f), "produced_by": None, "inputs": inputs or []})

    bkey = f"BUILDING_ID={building_id}"
    g = ctx.get
    # Building facts
    add("building_attributes::BUILDING_STATUS_SIM", "Current building use", g("building_attributes::BUILDING_STATUS_SIM"),
        "building_attributes", "BUILDING_STATUS_SIM", bkey)
    yb = g("buildings::YEAR_BUILT")
    add("buildings::YEAR_BUILT", "Year built", "not recorded" if _blank(yb) else fmt_int(yb),
        "buildings", "YEAR_BUILT", bkey)
    ry = g("buildings::MSBA_YEAR_RENOVATED")
    add("buildings::MSBA_YEAR_RENOVATED", "Year of past MSBA renovation", "none recorded" if _blank(ry) else fmt_int(ry),
        "buildings", "MSBA_YEAR_RENOVATED", bkey)
    gsf = g("buildings::TOTAL_GSF")
    add("buildings::TOTAL_GSF", "Gross floor area (sq ft)", "not recorded" if _blank(gsf) else f"{int(gsf):,}",
        "buildings", "TOTAL_GSF", bkey)
    add("buildings::OVERALL_BUILDING_CONDITION_2015", "BuildBPS 2015-16 overall building condition",
        g("buildings::OVERALL_BUILDING_CONDITION_2015") or "not recorded", "buildings",
        "OVERALL_BUILDING_CONDITION_2015", bkey)
    suit = g("buildbps_2015::SMMA_FA_Building_suitability_school")
    add("buildbps_2015::SMMA_FA_Building_suitability_school", "BuildBPS 2015-16: building suitable as a school",
        "not recorded" if _blank(suit) else suit, "buildbps_2015", "SMMA_FA_Building_suitability_school",
        f"SMMA_Identifier={building_id.removeprefix('BPS-')}")
    add("building_attributes::DESIGN_CAPACITY_SIM", "Design capacity (students)",
        fmt_int(g("building_attributes::DESIGN_CAPACITY_SIM")), "building_attributes", "DESIGN_CAPACITY_SIM", bkey)
    add("building_attributes::FCI_SIM", "Facility condition index (repair / replacement cost; lower is better)",
        f"{g('building_attributes::FCI_SIM'):.3f}", "building_attributes", "FCI_SIM", bkey)

    # Enrollment
    enr = g("enrollment_history::total_cnt")
    add("enrollment_history::total_cnt", f"Enrollment SY{ENROLLMENT_YEAR} (school-level)",
        "not available" if _blank(enr) else fmt_int(enr), "enrollment_history", "total_cnt",
        f"org_code={code};sy={ENROLLMENT_YEAR}")
    proj = g("enrollment_projection::PROJECTED_ENROLLMENT")
    add("enrollment_projection::PROJECTED_ENROLLMENT", f"Projected enrollment SY{PROJECTION_YEAR} (school-level)",
        "not available" if _blank(proj) else fmt_int(proj), "enrollment_projection", "PROJECTED_ENROLLMENT",
        f"DESE_SCHOOL_CODE={code};SCHOOL_YEAR={PROJECTION_YEAR}")
    shared = ctx["_shared_buildings"]
    cap_note = (f"design capacity of {len(shared)} buildings sharing DESE code {code} ({', '.join(shared)})"
                if len(shared) > 1 else "design capacity")
    for ref, what, src in [("derived::enrollment_to_capacity", f"SY{ENROLLMENT_YEAR} enrollment",
                            "enrollment_history::total_cnt"),
                           ("derived::projected_enrollment_to_capacity", f"projected SY{PROJECTION_YEAR} enrollment",
                            "enrollment_projection::PROJECTED_ENROLLMENT")]:
        v = g(ref)
        add(ref, f"Ratio of {what} to {cap_note}", "not available" if v is None else f"{v:.2f}",
            None, f"{what} / capacity", bkey, inputs=[src, "building_attributes::DESIGN_CAPACITY_SIM"],
            label="SIMULATED", file=f"computed from {FILES[src.split(':')[0]]} and {FILES['building_attributes']}")

    # Systems
    for k in EVIDENCE_SYSTEMS + [k for k in ctx["_sp1_systems"] if k not in EVIDENCE_SYSTEMS]:
        name = g(f"building_systems:{k}:SYSTEM")
        if name is None:
            continue
        skey = f"BUILDING_ID={building_id};SYSTEM={name}"
        pre = f"building_systems:{k}"
        iy = g(f"{pre}:INSTALL_OR_LAST_REPLACED")
        add(f"{pre}:INSTALL_OR_LAST_REPLACED", f"{name}: installed or last replaced",
            "not recorded" if _blank(iy) else fmt_int(iy), "building_systems", "INSTALL_OR_LAST_REPLACED", skey)
        add(f"{pre}:CONDITION_1_TO_5", f"{name}: condition (1 Excellent ... 5 Critical)",
            f"{fmt_int(g(pre + ':CONDITION_1_TO_5'))} ({g(pre + ':CONDITION_LABEL')})",
            "building_systems", "CONDITION_1_TO_5", skey)
        if not _blank(g(f"{pre}:DEFICIENCY")):
            add(f"{pre}:DEFICIENCY", f"{name}: deficiency", g(f"{pre}:DEFICIENCY"), "building_systems", "DEFICIENCY", skey)
        if not _blank(g(f"{pre}:URGENCY")):
            add(f"{pre}:URGENCY", f"{name}: urgency", g(f"{pre}:URGENCY"), "building_systems", "URGENCY", skey)
        add(f"{pre}:REPAIR_COST_USD", f"{name}: repair cost (planning level)", fmt_money(g(f"{pre}:REPAIR_COST_USD")),
            "building_systems", "REPAIR_COST_USD", skey)
        add(f"{pre}:REPLACEMENT_COST_USD", f"{name}: replacement cost", fmt_money(g(f"{pre}:REPLACEMENT_COST_USD")),
            "building_systems", "REPLACEMENT_COST_USD", skey)

    # Work orders since Dec 2021
    wo_names = {"roof": "roof (leaks, drains, skylights)", "windows_doors": "window and door",
                "boiler": "boiler", "heating_distribution": "heating distribution (radiators, steam traps, no heat)",
                "ventilation": "unit ventilator"}
    for k in EVIDENCE_SYSTEMS:
        add(f"work_orders:{k}:count", f"Work orders opened since Dec 2021: {wo_names[k]}",
            fmt_int(g(f"work_orders:{k}:count")), "work_orders", "TRADE + DESCRIPTION (team mapping to system)",
            f"BUILDING_ID={building_id};DATE_OPENED>={WORK_ORDERS_SINCE};SYSTEM_KEY={k}")

    # Derived indicators
    steam_bits = [f"{k} deficiency mentions steam" for k in ctx["_steam_systems"]]
    if ctx["_steam_wo"]:
        steam_bits.append(f"{ctx['_steam_wo']} steam work orders")
    add("derived::steam_evidence", "Evidence of steam heating distribution",
        "yes: " + "; ".join(steam_bits) if steam_bits else "none found",
        None, "DEFICIENCY text + work order DESCRIPTION contains 'steam'", bkey,
        inputs=[f"building_systems:{k}:DEFICIENCY" for k in ctx["_steam_systems"]], label="SIMULATED",
        file=f"computed from {FILES['building_systems']} and {FILES['work_orders']}")
    add("derived::sp1_critical_immediate_count",
        "Life-safety/structural systems rated Critical with Immediate urgency",
        f"{g('derived::sp1_critical_immediate_count')}" + (f" ({', '.join(ctx['_sp1_systems'])})" if ctx["_sp1_systems"] else ""),
        None, "count of CONDITION_1_TO_5 = 5 and URGENCY = Immediate", bkey,
        inputs=[f"building_systems:{k}:CONDITION_1_TO_5" for k in ctx["_sp1_systems"]], label="SIMULATED",
        file=f"computed from {FILES['building_systems']}")
    add("derived::sp5_poor_energy_systems_count",
        "Roof, window, boiler, heating and ventilation systems rated Poor or Critical",
        f"{g('derived::sp5_poor_energy_systems_count')}" + (f" ({', '.join(ctx['_sp5_systems'])})" if ctx["_sp5_systems"] else ""),
        None, "count of CONDITION_1_TO_5 >= 4", bkey,
        inputs=[f"building_systems:{k}:CONDITION_1_TO_5" for k in ctx["_sp5_systems"]], label="SIMULATED",
        file=f"computed from {FILES['building_systems']}")

    # MSBA pipeline
    ps = ctx["_pipeline"]
    pm = ps["pipeline_match"]
    status = (f"yes: MSBA {pm['msba_id']} {pm['type']} / {pm['scope']} ({pm['phase']}), match confidence {pm['match_confidence']}"
              if ps["in_msba_pipeline"] else "no active MSBA project found")
    add("derived::in_msba_pipeline", "Active project in the MSBA pipeline (Oct 2026 list)", status, "msba",
        "MSBA_ID, Project_Phase, Project_Type, Project_Scope", bkey)
    past = [r for r in ps["all_matches"] if not r["active"] and r["match_confidence"] >= 85]
    if past:
        add("msba::past_projects", "Past MSBA projects (completed)",
            "; ".join(f"{r['SOI']} {r['Project_Type']} / {r['Project_Scope']} ({r['Project_Phase']})" for r in past),
            "msba", "SOI, Project_Type, Project_Scope, Project_Phase", bkey)

    # FY27 capital plan projects confidently matched to this building (Phase 6; PUBLIC)
    from src.capital_plan import FY27_FILE, fy27_sites
    from src.rules import load_rules
    cp = load_rules()["capital_plan"]
    s = fy27_sites()
    for _, r in s[(s["building_id"] == building_id) & (s["match_confidence"] >= cp["match_confidence_headline"])].iterrows():
        desc = r["description"] if isinstance(r["description"], str) else "no description"
        total = "not stated" if r["total_budget"] != r["total_budget"] else fmt_money(r["total_budget"])
        share = (f"; {r['n_sites']} schools share the project" if r["n_sites"] > 1 else "")
        add(f"capital_plan:{r['project_number']}", f"FY27-31 City capital plan project {r['project_number']}: {r['project_name']}",
            f"{desc} Total budget {total}; status {r['status']}{share}", None,
            "project_title, project_description, total_budget, publish_status",
            f"project_number={r['project_number']}", label="PUBLIC", file=FY27_FILE)

    # MSBA criteria from rules/ (Phase 6; PUBLIC). Same for every building, so the bot can cite them.
    rt = "rules/PUBLIC_msba_soi_process_roundtable_2025-01.pdf"
    cmr = "rules/PUBLIC_963_cmr_2_msba_regulations.pdf"
    for ref, fact, value, file, col in [
        ("msba:scope", "MSBA Accelerated Repair Program scope", "roofs, windows/doors and heat pump conversions in existing school buildings", rt, "slide 18"),
        ("msba:roof_age", "MSBA ARP roof age criterion", "roof installed in or before 2006 (20 years as of 2026)", rt, "slide 11"),
        ("msba:window_age", "MSBA ARP window age criterion", "windows installed in or before 1996 (30 years as of 2026)", rt, "slide 11"),
        ("msba:min_cost", "MSBA minimum project budget", "projects under $250,000 are not eligible", cmr, "963 CMR 2.03(2)"),
        ("msba:core", "MSBA Core Program scope", "new construction, addition and/or renovation projects", "rules/PUBLIC_msba_statement_of_interest_user_guide.pdf", "p.33"),
    ]:
        add(ref, fact, value, None, col, "MSBA rules", label="PUBLIC", file=file)

    # Grok Bot facts (Phase 5): appended last so earlier IDs do not move. Empty if the files are missing.
    from src import concerns, fca_normalize
    items += fca_normalize.evidence_for(building_id)
    items += concerns.evidence_for(building_id)

    for i, it in enumerate(items, 1):
        it["id"] = f"E{i}"
    return items


def public_view(items: list[dict]) -> list[dict]:
    """Evidence as in the candidates.json contract (drops internal ref/inputs)."""
    keep = ["id", "fact", "value", "file", "key", "column", "label", "produced_by"]
    return [{k: it[k] for k in keep} for it in items]
