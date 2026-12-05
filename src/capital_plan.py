"""FY27 capital plan matching (Phase 3). Slippage across FY24-27 is added in Phase 8.

Steps (plain Python):
1. Take BPS rows of PUBLIC_capital_plan_fy27.csv.
2. Sites: the `location` column, or for rows with no location, the school names in
   the first sentence of the description ("Roof repairs at A, B, and C.").
3. Match each site to a building with rapidfuzz (token_set_ratio over 4 name
   variants: BuildBPS name, historical name, abbreviated name, SY2026 DESE name).
   - Exact match of the cleaned site text to one building's name variant gives 100.
   - If 2+ buildings score within tie_window_points of the top, confidence is capped
     below the headline threshold (verify list).
4. Classify scope from title + description with keyword rules. Text after
   "may include" is tentative. A tentative-only scope sends the item to verify.
5. Money on the Table when: confidence >= 85, a scope fits an MSBA program, the
   building passes that program, the building is not in the MSBA pipeline, the
   project is not already an MSBA project, and the allocated amount is above $250,000.
   Confidence 60-84 (or another doubt) -> verify list. Below 60 -> ignored.
"""
from __future__ import annotations

import re
from functools import lru_cache

import pandas as pd
from rapidfuzz import fuzz

from src.db import buildbps_2015, buildings, capital_plan
from src.rules import load_rules

FY27_FILE = "PUBLIC_capital_plan_fy27.csv"

# Scope keyword rules, applied to lower-case text. Order does not matter; a project can have several scopes.
SCOPE_PATTERNS = {
    "roof": r"\broof",
    "windows_doors": r"\bwindows?\b|\bdoors?\b(?! alarm)",
    "heat_pump": r"heat pump|geothermal",
    "boiler": r"\bboilers?\b",
    "hvac": r"\bhvac\b|ventilation|\bheating\b",
    "renovation": r"(?<!bathroom )(?<!interior )\brenovat|redesign",
    "new_construction": r"construction of a new|new pre ?k|demolish and rebuild|construct a new",
}
SCOPE_NOTE = {
    "windows_doors": "'door alarm' is security work, not doors",
    "heat_pump": "geothermal heating = ground-source heat pump",
    "renovation": "'bathroom renovations' and 'minor interior renovations' are not Core renovation",
}

_GENERIC = re.compile(r"\b(school|schools|the|of|building)\b")


def _clean(s) -> str:
    if not isinstance(s, str):
        return ""
    s = s.lower().replace("&", " and ").replace("ñ", "n")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = _GENERIC.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def cfg() -> dict:
    return load_rules()["capital_plan"]


# ---------------------------------------------------------------------------
# Scope
# ---------------------------------------------------------------------------
def classify_scope(title: str, description: str) -> tuple[list[str], list[str]]:
    """Return (certain scopes, tentative-only scopes)."""
    desc = description if isinstance(description, str) else ""
    lower = desc.lower()
    cut = lower.find("may include")
    definite = f"{title} {desc[:cut] if cut >= 0 else desc}".lower()
    tentative = lower[cut:] if cut >= 0 else ""
    certain = [k for k, p in SCOPE_PATTERNS.items() if re.search(p, definite)]
    maybe = [k for k, p in SCOPE_PATTERNS.items() if re.search(p, tentative) and k not in certain]
    return certain, maybe


# ---------------------------------------------------------------------------
# Sites
# ---------------------------------------------------------------------------
def description_sites(description: str) -> list[str]:
    """School names from the first sentence: '... at A, B, and C[, including ...|to ...].'"""
    if not isinstance(description, str):
        return []
    first = re.split(r"\.\s", description.strip() + " ", maxsplit=1)[0]
    m = re.search(r"\bat (?:the )?(.+)$", first)
    if not m:
        return []
    seg = re.split(r",? (?:including|to improve|to keep)\b", m.group(1))[0]
    parts = re.split(r",\s*(?:and\s+)?|\s+and\s+", seg)
    out = []
    for p in parts:
        p = re.sub(r"^(the)\s+", "", p.strip().rstrip("."), flags=re.I)
        p = re.sub(r"\s+Schools?$", "", p)
        if p:
            out.append(p)
    return out


@lru_cache(maxsize=None)
def _name_variants() -> dict[str, list[str]]:
    b = buildings().set_index("BUILDING_ID")
    bb = buildbps_2015().set_index("BUILDING_ID")
    out = {}
    for bid, r in b.iterrows():
        names = [r["SCHOOL_NAME_BUILDBPS"], r["DESE_SCHOOL_NAME_SY2026"]]
        if bid in bb.index:
            names += [bb.loc[bid, "BPS_Historical_Name"], bb.loc[bid, "SMMA_Abbreviated_Name"]]
        out[bid] = [c for c in {_clean(n) for n in names} if c]
    return out


def _coverage(site: str, name: str) -> float:
    """Share of the site's words (3+ letters) found in the name (prefix/partial match >= 90)."""
    words = [w for w in site.split() if len(w) >= 3]
    if not words:
        return 1.0
    ntoks = [t for t in name.split() if len(t) >= 3]
    hit = sum(1 for w in words if any(fuzz.partial_ratio(w, t) >= 90 for t in ntoks))
    return hit / len(words)


def _score(site: str, name: str) -> int:
    """Half rapidfuzz token_set_ratio, half word coverage. Coverage stops a short name
    ('king') from scoring 100 against a longer site ('mel king academy')."""
    return round(0.5 * fuzz.token_set_ratio(site, name) + 50 * _coverage(site, name))


def match_site(site: str, hint_sites: list[str] | None = None) -> dict:
    """Best building for a site name, with confidence 0-100 and the runner-up.
    hint_sites: other school names from the description, used only to break a tie."""
    s = _clean(site)
    scores = []
    for bid, names in _name_variants().items():
        exact = s in names
        best = 100 if exact else max(_score(s, n) for n in names)
        scores.append((bid, best, exact))
    scores.sort(key=lambda x: (-x[1], not x[2]))
    exact_hits = [x for x in scores if x[2]]
    if len(exact_hits) == 1:
        top, method = exact_hits[0], "exact name"
        rivals = []
    else:
        top = scores[0]
        method = "exact name (shared)" if exact_hits else "fuzzy name"
        rivals = [x for x in scores[1:] if x[1] >= top[1] - cfg()["tie_window_points"]]
    conf = top[1]
    if rivals and hint_sites:
        tied = {top[0]} | {r[0] for r in rivals}
        for h in hint_sites:
            hm = match_site(h)
            if hm["building_id"] in tied and hm["match_confidence"] >= cfg()["match_confidence_headline"]:
                return {"building_id": hm["building_id"], "match_confidence": min(conf, hm["match_confidence"]),
                        "match_method": f"{method}; tie broken by description '{h}'",
                        "runner_up": top[0] if hm["building_id"] != top[0] else rivals[0][0]}
    if rivals:
        conf = min(conf, cfg()["match_confidence_headline"] - 1)
        method += f", tie with {', '.join(r[0] for r in rivals[:3])}"
    return {"building_id": top[0], "match_confidence": int(conf), "match_method": method,
            "runner_up": scores[1][0] if len(scores) > 1 else None}


# ---------------------------------------------------------------------------
# All FY27 project-site rows
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def fy27_sites() -> pd.DataFrame:
    """One row per (FY27 BPS project, site), matched and classified."""
    c = cfg()
    plan = capital_plan(27)
    rows = []
    for pn, grp in plan.groupby("project_number", sort=False):
        first = grp.iloc[0]
        located = grp["location"].dropna().tolist()
        desc_sites = [s for s in description_sites(first["project_description"])
                      if not re.search(r"various|across the district", s, re.I)]
        if located:
            sites = [(loc, "location") for loc in located]
        else:
            sites = [(s, "description") for s in desc_sites]
        certain, maybe = classify_scope(first["project_title"], first["project_description"])
        already = (first["sub_category"] in c["already_msba_sub_categories"]
                   or str(first["project_title"]).startswith(c["already_msba_title_prefix"]))
        total = first["total_budget"]
        n = max(len(sites), 1)
        for site, src in sites:
            m = match_site(site, hint_sites=desc_sites if src == "location" else None)
            rows.append({
                "project_number": pn, "project_name": first["project_title"], "site_text": site,
                "site_source": src, "n_sites": len(sites), "description": first["project_description"],
                "sub_category": first["sub_category"], "status": first["status"],
                "total_budget": total,
                "allocated_amount": (total / n if c["split_multi_school_budget"] else total)
                if pd.notna(total) and total > 0 else None,
                "scopes": certain, "tentative_scopes": maybe, "already_msba": already, **m,
            })
        if not sites:
            rows.append({
                "project_number": pn, "project_name": first["project_title"], "site_text": None,
                "site_source": "none", "n_sites": 0, "description": first["project_description"],
                "sub_category": first["sub_category"], "status": first["status"], "total_budget": total,
                "allocated_amount": None, "scopes": certain, "tentative_scopes": maybe,
                "already_msba": already, "building_id": None, "match_confidence": 0,
                "match_method": "no school named", "runner_up": None,
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Money on the Table decision per project-site
# ---------------------------------------------------------------------------
def evaluate_sites(screens: dict[str, dict]) -> list[dict]:
    """Decide each FY27 project-site. `screens` = {building_id: rules.screen_building(...)}.

    Each result has `outcome`: money_on_table / verify / not_eligible / ignored, and a `reason`.
    """
    from src.money import state_share
    rules = load_rules()
    c, scope_map = cfg(), rules["scope_to_program"]
    min_cost = rules["msba_scope"]["minimum_project_cost_usd"]["value"]
    hi, lo = c["match_confidence_headline"], c["match_confidence_verify"]
    out = []
    for _, r in fy27_sites().iterrows():
        bid = r["building_id"]
        fit = sorted({scope_map[s] for s in r["scopes"] if s in scope_map})
        fit_maybe = sorted({scope_map[s] for s in r["tentative_scopes"] if s in scope_map} - set(fit))
        item = {
            "project_number": r["project_number"], "project_name": r["project_name"],
            "site_text": r["site_text"], "site_source": r["site_source"], "building_id": bid,
            "school_name": screens[bid]["school_name"] if bid in screens else None,
            "match_confidence": int(r["match_confidence"]), "match_method": r["match_method"],
            "scope": r["scopes"], "tentative_scope": r["tentative_scopes"], "programs_fit": fit,
            "status": r["status"], "sub_category": r["sub_category"],
            "total_budget": None if pd.isna(r["total_budget"]) else float(r["total_budget"]),
            "n_sites": int(r["n_sites"]),
            "fy27_amount": None if r["allocated_amount"] is None or pd.isna(r["allocated_amount"]) else float(r["allocated_amount"]),
            "source_file": FY27_FILE,
        }
        reasons, outcome = [], None
        if bid is None or r["match_confidence"] < lo:
            outcome, reasons = "ignored", ["no school matched" if bid is None else f"match confidence {r['match_confidence']} < {lo}"]
        elif r["already_msba"]:
            outcome, reasons = "not_eligible", ["already an MSBA project (city share): " + str(r["sub_category"])]
        elif not fit and not fit_maybe:
            outcome, reasons = "not_eligible", [f"scope {r['scopes'] or ['other']} fits no MSBA program"]
        else:
            s = screens[bid]
            status = s["program_status"]
            passing = [p for p in fit if status[p] == "pass"]
            passing_maybe = [p for p in fit_maybe if status[p] == "pass"]
            doubts = []
            if r["match_confidence"] < hi:
                doubts.append(f"match confidence {r['match_confidence']} ({r['match_method']})")
            if s["in_msba_pipeline"]:
                outcome, reasons = "not_eligible", [f"building already in MSBA pipeline ({s['pipeline_match'].get('msba_id')})"]
            elif not passing and not passing_maybe:
                verify_progs = [p for p in fit + fit_maybe if status[p] == "verify"]
                if verify_progs:
                    doubts.append(f"building eligibility unknown for {verify_progs} (missing data)")
                else:
                    failed = {p: [x["rule_id"] for x in s["eligibility"]
                                  if x["required"] and x["passed"] is False and x["program"] in rules["programs"][p]]
                              for p in fit + fit_maybe}
                    outcome, reasons = "not_eligible", [f"building fails {p}: {', '.join(v)}" for p, v in failed.items()]
            if outcome is None:
                if not passing:
                    doubts.append(f"MSBA scope {passing_maybe} only in tentative text ('may include')")
                if r["n_sites"] > 1 and len(r["scopes"]) > 1:
                    doubts.append(f"project has {r['n_sites']} schools and scopes {r['scopes']}; scope per school unclear")
                amt = item["fy27_amount"]
                if amt is not None and amt <= min_cost:
                    outcome, reasons = "not_eligible", [f"allocated amount ${amt:,.0f} not above ${min_cost:,.0f} (963 CMR 2.03(2))"]
                else:
                    progs = passing or passing_maybe
                    item.update(state_share(bid, progs, amt))
                    item["programs_used"] = progs
                    outcome = "verify" if doubts else "money_on_table"
                    reasons = doubts or [f"passes {progs}; not in MSBA pipeline; city plans to fund alone"]
        item["outcome"], item["reason"] = outcome, "; ".join(reasons)
        item["money_on_table"] = outcome == "money_on_table"
        out.append(item)
    return out


# ---------------------------------------------------------------------------
# Slippage across FY24-FY27 (Phase 8)
# ---------------------------------------------------------------------------
PLAN_YEARS = (24, 25, 26, 27)


def slippage() -> list[dict]:
    """One row per BPS project seen in any FY24-27 plan, with per-year budget/status and flags.

    Flags (thresholds in config/rules.yaml -> slippage):
      grew          budget up >= grew_pct from one plan to the next
      scaled_back   budget down >= scaled_back_pct while not yet in construction (deferred / cut to a study)
      moved_later   status went back a stage (e.g. In Design -> To Be Scheduled)
      stuck         same pre-construction status in >= stuck_plans plans in a row
      disappeared   in an earlier plan, not in FY27 (last status shown; 'In Construction' may mean finished)
    """
    cfgs = load_rules()["slippage"]
    stage = cfgs["status_stage"]
    plans = {fy: capital_plan(fy).drop_duplicates("project_number").set_index("project_number") for fy in PLAN_YEARS}
    numbers = sorted(set().union(*(set(p.index) for p in plans.values())))
    out = []
    for pn in numbers:
        years = [fy for fy in PLAN_YEARS if pn in plans[fy].index]
        rows = {fy: plans[fy].loc[pn] for fy in years}
        last = rows[years[-1]]
        flags, changes = [], []
        for a, b in zip(years, years[1:]):
            ra, rb = rows[a], rows[b]
            ba, bb = ra["total_budget"], rb["total_budget"]
            sa, sb = stage.get(ra["status"]), stage.get(rb["status"])
            if pd.notna(ba) and pd.notna(bb) and ba > 0:
                pct = 100 * (bb - ba) / ba
                if pct >= cfgs["grew_pct"]:
                    flags.append("grew")
                    changes.append(f"FY{a}→FY{b}: budget +{pct:.0f}% (${ba:,.0f} → ${bb:,.0f})")
                elif pct <= -cfgs["scaled_back_pct"] and (sb is None or sb < stage["In Construction"]):
                    flags.append("scaled_back")
                    changes.append(f"FY{a}→FY{b}: budget {pct:.0f}% (${ba:,.0f} → ${bb:,.0f}), status {rb['status']}")
            if sa is not None and sb is not None and sb < sa:
                flags.append("moved_later")
                changes.append(f"FY{a}→FY{b}: status {ra['status']} → {rb['status']}")
        run, best = 1, 1
        for a, b in zip(years, years[1:]):
            same = rows[a]["status"] == rows[b]["status"] and stage.get(rows[b]["status"], 99) < stage["In Construction"] and b - a == 1
            run = run + 1 if same else 1
            best = max(best, run)
        if best >= cfgs["stuck_plans"]:
            flags.append("stuck")
            changes.append(f"status '{last['status']}' in {best} plans in a row")
        if 27 not in years:
            flags.append("disappeared")
            changes.append(f"last seen FY{years[-1]} (status {last['status']}, ${last['total_budget']:,.0f})")
        certain, maybe = classify_scope(last["project_title"], last["project_description"])
        out.append({
            "project_number": pn, "project_title": last["project_title"], "location": last["location"],
            "scope": certain, "msba_fit": sorted({load_rules()["scope_to_program"][s] for s in certain
                                                  if s in load_rules()["scope_to_program"]}),
            "years": [f"FY{fy}" for fy in years],
            **{f"FY{fy}_budget": (None if fy not in rows or pd.isna(rows[fy]["total_budget"]) else float(rows[fy]["total_budget"]))
               for fy in PLAN_YEARS},
            **{f"FY{fy}_status": (rows[fy]["status"] if fy in rows else None) for fy in PLAN_YEARS},
            "flags": sorted(set(flags)), "changes": changes,
        })
    return out
