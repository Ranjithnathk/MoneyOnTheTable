"""Data loading for Money on the Table.

Reads DATA_DIR from .env, opens schools.sqlite, reads CSVs by file name, and
provides clean loaders that use the exact column names documented in
docs/column_map.md. Codes (BUILDING_ID, DESE codes, MSBA_ID) are always kept as
strings so leading zeros survive.
"""
from __future__ import annotations

import json
import os
import sqlite3
from functools import lru_cache
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / ".env")

BOSTON_DISTRICT_CODE = "00350000"
BPS_DEPARTMENT = "Boston Public Schools"


# --------------------------------------------------------------------------
# Basics (Phase 0)
# --------------------------------------------------------------------------
def data_dir() -> Path:
    """Return DATA_DIR from .env as a Path; fail clearly if missing or wrong."""
    raw = os.getenv("DATA_DIR")
    if not raw:
        raise RuntimeError("DATA_DIR is not set. Copy .env.example to .env and set DATA_DIR.")
    path = Path(raw)
    if not path.is_absolute():
        path = REPO_ROOT / path
    if not path.is_dir():
        raise FileNotFoundError(f"DATA_DIR does not exist: {path}")
    return path


def connect() -> sqlite3.Connection:
    """Open schools.sqlite read-only."""
    db_path = data_dir() / "schools.sqlite"
    if not db_path.exists():
        raise FileNotFoundError(f"schools.sqlite not found in {db_path.parent}")
    return sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)


def list_tables() -> list[str]:
    """List the tables in schools.sqlite."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    return [r[0] for r in rows]


# Files that are not UTF-8.
_ENCODINGS = {"PUBLIC_schools_buildbps_2015-16.csv": "cp1252"}


def read_csv(name: str, **kwargs) -> pd.DataFrame:
    """Read a CSV from DATA_DIR by file name or relative path.

    Accepts 'SIMULATED_work_orders.csv', 'SIMULATED_work_orders', or
    'capital_plan_history/PUBLIC_capital_plan_fy24.csv'. If a bare name is not
    found at the top level, searches subfolders.
    """
    base = data_dir()
    if not name.lower().endswith(".csv"):
        name += ".csv"
    path = base / name
    if not path.exists():
        hits = list(base.rglob(Path(name).name))
        if len(hits) != 1:
            raise FileNotFoundError(f"{name} not found (or ambiguous) under {base}: {hits}")
        path = hits[0]
    kwargs.setdefault("encoding", _ENCODINGS.get(path.name, "utf-8"))
    return pd.read_csv(path, **kwargs)


def _num(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


# --------------------------------------------------------------------------
# Clean loaders (Phase 1) - see docs/column_map.md
# --------------------------------------------------------------------------
@lru_cache(maxsize=None)
def buildings() -> pd.DataFrame:
    """Master list: 141 buildings, one row each. Key BUILDING_ID."""
    df = read_csv("DERIVED_school_buildings.csv", dtype=str)
    cols = [
        "BUILDING_ID", "SCHOOL_NAME_BUILDBPS", "DESE_SCHOOL_CODE", "DESE_SCHOOL_NAME_SY2026",
        "ADDRESS", "NEIGHBORHOOD", "TYPOLOGY", "GRADES_2015", "PROPERTY_STATUS_2015",
        "YEAR_BUILT", "MSBA_YEAR_RENOVATED", "TOTAL_GSF", "OVERALL_BUILDING_CONDITION_2015",
        "ENROLLMENT_2015", "ENROLLMENT_SY2026", "LOW_INCOME_PCT_SY2026", "LAT", "LON",
    ]
    df = df[cols].copy()
    return _num(df, ["YEAR_BUILT", "MSBA_YEAR_RENOVATED", "TOTAL_GSF", "ENROLLMENT_2015",
                     "ENROLLMENT_SY2026", "LOW_INCOME_PCT_SY2026", "LAT", "LON"])


@lru_cache(maxsize=None)
def building_attributes() -> pd.DataFrame:
    """SIMULATED design capacity, current use, FCI. One row per BUILDING_ID."""
    df = read_csv("SIMULATED_building_attributes.csv", dtype=str)
    df["YEAR_BUILT_IS_SIMULATED"] = df["YEAR_BUILT_IS_SIMULATED"].eq("True")
    return _num(df, ["DESIGN_CAPACITY_SIM", "FCI_SIM"])


# SYSTEM value in the file -> short key used by rules and evidence.
SYSTEM_KEYS = {
    "Roof": "roof",
    "Exterior walls & masonry": "exterior_walls",
    "Windows & exterior doors": "windows_doors",
    "Boiler / heating plant": "boiler",
    "Heating distribution (piping, radiators)": "heating_distribution",
    "Ventilation / air handling": "ventilation",
    "Cooling": "cooling",
    "Controls / building automation": "controls",
    "Electrical service & distribution": "electrical",
    "Lighting": "lighting",
    "Fire alarm & life safety": "fire_alarm",
    "Fire sprinklers": "sprinklers",
    "Toilets & plumbing fixtures": "plumbing_fixtures",
    "Plumbing distribution": "plumbing_distribution",
    "Elevator / vertical access": "elevator",
    "Accessibility (entrances, toilets, routes)": "accessibility",
    "Secure entry": "secure_entry",
    "Site paving, play areas & drainage": "site",
}


@lru_cache(maxsize=None)
def building_systems() -> pd.DataFrame:
    """SIMULATED 18 systems per building. CONDITION_1_TO_5: 1 Excellent ... 5 Critical (5 = worst)."""
    df = read_csv("SIMULATED_building_systems.csv", dtype=str)
    df = _num(df, ["INSTALL_OR_LAST_REPLACED", "EXPECTED_LIFE_YRS", "CONDITION_1_TO_5",
                   "REPAIR_COST_USD", "REPLACEMENT_COST_USD"])
    df["SYSTEM_KEY"] = df["SYSTEM"].map(SYSTEM_KEYS)
    unknown = df.loc[df["SYSTEM_KEY"].isna(), "SYSTEM"].unique()
    if len(unknown):
        raise ValueError(f"Unmapped SYSTEM values: {list(unknown)}")
    return df


# Work orders have no system column. TEAM MAPPING (assumption) from TRADE + DESCRIPTION
# to a system key; first matching rule wins. Unmatched rows get "other".
WORK_ORDER_SYSTEM_RULES = [
    ("roof", "Roofing", None),
    ("windows_doors", "Carpentry", r"^(?:Window will not close|Door hardware broken)"),
    # heating_distribution before boiler: "Uneven heat ...; boiler running normally" is distribution.
    ("heating_distribution", "HVAC", r"[Rr]adiator|[Ss]team trap|No heat in room|valve stuck|Uneven heat"),
    ("boiler", "HVAC", r"[Bb]oiler"),
    ("ventilation", "HVAC", r"[Uu]nit ventilator"),
    ("controls", "HVAC", r"Thermostat"),
]


@lru_cache(maxsize=None)
def work_orders() -> pd.DataFrame:
    """SIMULATED work orders Dec 2021 - Nov 2026, with a derived SYSTEM_KEY (team mapping)."""
    df = read_csv("SIMULATED_work_orders.csv", dtype=str)
    df["DATE_OPENED"] = pd.to_datetime(df["DATE_OPENED"])
    df["DATE_CLOSED"] = pd.to_datetime(df["DATE_CLOSED"])
    df = _num(df, ["LABOR_HOURS", "MATERIAL_COST_USD"])
    df["SYSTEM_KEY"] = "other"
    for key, trade, pattern in WORK_ORDER_SYSTEM_RULES:
        mask = df["SYSTEM_KEY"].eq("other") & df["TRADE"].eq(trade)
        if pattern:
            mask &= df["DESCRIPTION"].str.contains(pattern, regex=True, na=False)
        df.loc[mask, "SYSTEM_KEY"] = key
    return df


@lru_cache(maxsize=None)
def msba_projects(boston_only: bool = True) -> pd.DataFrame:
    """MSBA pipeline (Oct 2026 status list).

    MSBA_ID = SOI year (4 digits) + DESE school code (8 digits). We expose the
    last 8 digits as DESE_SCHOOL_CODE_FROM_MSBA_ID. Boston rows are those with
    DESE_DISTRICT_CODE_FROM_MSBA_ID == 00350000 (more reliable than the
    DISTRICT_AND_SCHOOL_AS_PRINTED text, which is scrambled for some rows).
    """
    df = read_csv("DERIVED_msba_project_list.csv", dtype=str)
    df["DESE_SCHOOL_CODE_FROM_MSBA_ID"] = df["MSBA_ID"].str[4:]
    df["SCOPE_LIST"] = df["Project_Scope"].fillna("").apply(
        lambda s: [p.strip() for p in s.split(",") if p.strip()])
    if boston_only:
        df = df[df["DESE_DISTRICT_CODE_FROM_MSBA_ID"] == BOSTON_DISTRICT_CODE].reset_index(drop=True)
    return df


_CAPITAL_PLAN_FILES = {
    24: "capital_plan_history/PUBLIC_capital_plan_fy24.csv",
    25: "capital_plan_history/PUBLIC_capital_plan_fy25.csv",
    26: "capital_plan_history/PUBLIC_capital_plan_fy26.csv",
    27: "PUBLIC_capital_plan_fy27.csv",
}
# Original column per year -> common name. FY24 uses different headers.
_CAPITAL_PLAN_COLS = {
    24: {"Department": "department", "Project_Number": "project_number", "Location": "location",
         "Project_Title__": "project_title", "Project_Description": "project_description",
         "Status": "status", "Total_Budget": "total_budget", "Sub_Category": "sub_category",
         "Expended": "expended"},
    **{fy: {"department": "department", "project_number": "project_number", "location": "location",
            "project_title": "project_title", "project_description": "project_description",
            "publish_status": "status", "total_budget": "total_budget",
            "sub_category": "sub_category", "expended": "expended"} for fy in (25, 26, 27)},
}


@lru_cache(maxsize=None)
def capital_plan(fy: int = 27, bps_only: bool = True) -> pd.DataFrame:
    """City capital plan for FY24-FY27 with common column names.

    One row per (project, location). A project at several schools repeats on
    several rows, each carrying the FULL project total_budget (not a split).
    Do not sum total_budget across rows without de-duplicating project_number.
    total_budget is the whole-project budget in that plan, not an FY-only amount.
    """
    mapping = _CAPITAL_PLAN_COLS[fy]
    df = read_csv(_CAPITAL_PLAN_FILES[fy], dtype=str)
    df = df[list(mapping)].rename(columns=mapping)
    df = _num(df, ["total_budget", "expended"])
    df["fiscal_year"] = fy
    df["rows_for_project"] = df.groupby("project_number")["project_number"].transform("size")
    if bps_only:
        df = df[df["department"] == BPS_DEPARTMENT].reset_index(drop=True)
    return df


@lru_cache(maxsize=None)
def enrollment_history() -> pd.DataFrame:
    """PUBLIC DESE enrollment, Boston, 1992-2026. Keys org_code (8-digit), sy (2026 = 2025-26)."""
    df = read_csv("PUBLIC_enrollment_history.csv", dtype=str)
    df = df[["sy", "org_code", "org_name", "org_type", "total_cnt", "li_pct"]].copy()
    return _num(df, ["sy", "total_cnt", "li_pct"])


@lru_cache(maxsize=None)
def enrollment_projection() -> pd.DataFrame:
    """SIMULATED projection, summed across GRADE_BAND to one row per (DESE_SCHOOL_CODE, SCHOOL_YEAR)."""
    df = read_csv("SIMULATED_enrollment_projection.csv", dtype=str)
    df = _num(df, ["SCHOOL_YEAR", "PROJECTED_ENROLLMENT", "ACTUAL_SY2026"])
    out = (df.groupby(["DESE_SCHOOL_CODE", "SCHOOL_YEAR"], as_index=False)
             .agg(SCHOOL_NAME=("SCHOOL_NAME", "first"),
                  PROJECTED_ENROLLMENT=("PROJECTED_ENROLLMENT", "sum"),
                  ACTUAL_SY2026=("ACTUAL_SY2026", "sum"),
                  GRADE_BANDS=("GRADE_BAND", lambda s: ",".join(sorted(s)))))
    return out


@lru_cache(maxsize=None)
def cost_options() -> pd.DataFrame:
    """SIMULATED cost ranges, 4 options per building (1 ARP repair, 3 Core)."""
    df = read_csv("SIMULATED_cost_options.csv", dtype=str)
    return _num(df, ["COST_LOW_USD", "COST_HIGH_USD", "DURATION_YEARS_LOW", "DURATION_YEARS_HIGH"])


@lru_cache(maxsize=None)
def district_context() -> dict:
    """SIMULATED district context (budget, MSBA assumptions, School Committee priorities)."""
    return json.loads((data_dir() / "SIMULATED_district_context.json").read_text(encoding="utf-8"))


_BUILDBPS_COLS = [
    "SMMA_Identifier", "BPS_School_Name", "BPS_Historical_Name", "SMMA_Abbreviated_Name",
    "SMMA_FA_Roof_Membrane", "SMMA_FA_Windows",
    "SMMA_FA_Boilers", "SMMA_FA_Heating_Distribution_Systems",
    "SMMA_FA_Ventilation_Distribution_Systems", "SMMA_FA_Overall_Building_Condition",
    "SMMA_FA_Building_suitability_school", "SMMA_FA_Visit_Date",
]


@lru_cache(maxsize=None)
def buildbps_2015() -> pd.DataFrame:
    """PUBLIC BuildBPS 2015-16 facility assessment ratings, keyed to BUILDING_ID."""
    df = read_csv("PUBLIC_schools_buildbps_2015-16.csv", dtype=str)
    df = df[_BUILDBPS_COLS].copy()
    df.insert(0, "BUILDING_ID", "BPS-" + df["SMMA_Identifier"].str.strip())
    return df


def doc_files() -> dict[str, list[Path]]:
    """List the document folders used later (FCA reports, minutes, rules)."""
    base = data_dir()
    return {
        "fca_reports": sorted((base / "docs" / "SIMULATED_fca_reports").glob("*")),
        "meeting_minutes": sorted((base / "docs" / "SIMULATED_meeting_minutes").glob("*")),
        "rules": sorted((base / "rules").glob("*")),
    }


# --------------------------------------------------------------------------
# Join check (Phase 1)
# --------------------------------------------------------------------------
def join_report() -> list[tuple[str, str]]:
    """Return (join, result) lines showing how many rows match on each join."""
    b = buildings()
    ids = set(b["BUILDING_ID"])
    codes = set(b["DESE_SCHOOL_CODE"].dropna())
    out: list[tuple[str, str]] = []

    def pct(n, d):
        return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "0/0"

    out.append(("buildings loaded", f"{len(b)} rows, {b['BUILDING_ID'].nunique()} unique BUILDING_ID"))
    a = building_attributes()
    out.append(("attributes.BUILDING_ID -> master", pct(a["BUILDING_ID"].isin(ids).sum(), len(a))))
    s = building_systems()
    out.append(("systems.BUILDING_ID -> master",
                f"{pct(s['BUILDING_ID'].isin(ids).sum(), len(s))} rows; "
                f"{s['BUILDING_ID'].nunique()} buildings x {s['SYSTEM'].nunique()} systems"))
    w = work_orders()
    out.append(("work_orders.BUILDING_ID -> master",
                f"{pct(w['BUILDING_ID'].isin(ids).sum(), len(w))} rows; {w['BUILDING_ID'].nunique()} buildings"))
    out.append(("work_orders mapped to a system", pct((w['SYSTEM_KEY'] != 'other').sum(), len(w))))
    c = cost_options()
    out.append(("cost_options.BUILDING_ID -> master",
                f"{pct(c['BUILDING_ID'].isin(ids).sum(), len(c))} rows; {c['BUILDING_ID'].nunique()} buildings"))
    bb = buildbps_2015()
    out.append(("buildbps 'BPS-'+SMMA_Identifier -> master", pct(bb["BUILDING_ID"].isin(ids).sum(), len(bb))))

    out.append(("master DESE_SCHOOL_CODE present", pct(b["DESE_SCHOOL_CODE"].notna().sum(), len(b))))
    shared = b["DESE_SCHOOL_CODE"].dropna()
    shared = shared[shared.duplicated(keep=False)]
    out.append(("buildings sharing a DESE code with another building",
                f"{len(shared)} buildings on {shared.nunique()} codes"))
    eh = enrollment_history()
    e26 = set(eh.loc[eh["sy"] == 2026, "org_code"])
    out.append(("master DESE code -> enrollment_history sy=2026",
                pct(b["DESE_SCHOOL_CODE"].isin(e26).sum(), len(b))))
    out.append(("master DESE code -> enrollment_history any year",
                pct(b["DESE_SCHOOL_CODE"].isin(set(eh["org_code"])).sum(), len(b))))
    ep = enrollment_projection()
    out.append(("master DESE code -> enrollment_projection",
                pct(b["DESE_SCHOOL_CODE"].isin(set(ep["DESE_SCHOOL_CODE"])).sum(), len(b))))

    m = msba_projects()
    hit = m["DESE_SCHOOL_CODE_FROM_MSBA_ID"].isin(codes)
    out.append(("MSBA Boston rows (district code 00350000)", f"{len(m)} rows"))
    out.append(("MSBA Boston MSBA_ID[4:] -> master DESE code", pct(hit.sum(), len(m))))
    out.append(("  unmatched MSBA rows", "; ".join(
        m.loc[~hit, "MSBA_ID"] + " " + m.loc[~hit, "DISTRICT_AND_SCHOOL_AS_PRINTED"])))

    for fy in (24, 25, 26, 27):
        cp = capital_plan(fy)
        out.append((f"capital plan FY{fy} BPS rows",
                    f"{len(cp)} rows, {cp['project_number'].nunique()} unique projects, "
                    f"{cp['location'].notna().sum()} rows with a location (name-matched in Phase 3)"))

    docs = doc_files()
    fca_ids = {p.name.split("_")[0] for p in docs["fca_reports"]}
    out.append(("FCA report file name -> master", pct(len(fca_ids & ids), len(fca_ids))))
    out.append(("docs", ", ".join(f"{k}: {len(v)} files" for k, v in docs.items())))
    return out


if __name__ == "__main__":
    for k, v in join_report():
        print(f"{k:55s} {v}")
