"""MSBA pipeline check: match Boston rows of the MSBA project list to buildings.

Match method (plain Python, explainable):
1. DESE code: the last 8 digits of MSBA_ID are the DESE school code. Buildings with
   that DESE_SCHOOL_CODE are the candidates.
2. Name: rapidfuzz token_set_ratio between the MSBA school text (with "Boston"
   removed) and each building's two names (BuildBPS name and SY2026 DESE name).
   We keep the best score.

Confidence:
- code match:     (100 + best name score among the code's buildings) / 2
                  (a code match alone is never 100%, because buildings can share or reuse a code)
- no code match:  best name score over all 141 buildings
A building is "in the MSBA pipeline" when it has a match >= the headline threshold
and the project phase is active (config/rules.yaml -> pipeline).
Matches between the verify and headline thresholds go to the verify list.
"""
from __future__ import annotations

import re
from functools import lru_cache

import pandas as pd
import yaml
from rapidfuzz import fuzz

from src.db import REPO_ROOT, buildings, msba_projects

MSBA_FILE = "DERIVED_msba_project_list.csv"


@lru_cache(maxsize=None)
def pipeline_config() -> dict:
    with open(REPO_ROOT / "config" / "rules.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)["pipeline"]


_STOP = re.compile(r"\b(boston|school|of|the)\b")


def _clean(s: str | float) -> str:
    if not isinstance(s, str):
        return ""
    s = s.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = _STOP.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def _name_score(msba_text: str, bldg: pd.Series) -> int:
    t = _clean(msba_text)
    return int(max(fuzz.token_set_ratio(t, _clean(bldg["SCHOOL_NAME_BUILDBPS"])),
                   fuzz.token_set_ratio(t, _clean(bldg["DESE_SCHOOL_NAME_SY2026"]))))


@lru_cache(maxsize=None)
def match_msba_rows() -> pd.DataFrame:
    """One row per (MSBA Boston row, matched building)."""
    cfg = pipeline_config()
    b = buildings()
    rows = []
    for _, m in msba_projects().iterrows():
        text = m["DISTRICT_AND_SCHOOL_AS_PRINTED"]
        code = m["DESE_SCHOOL_CODE_FROM_MSBA_ID"]
        cands = b[b["DESE_SCHOOL_CODE"] == code]
        if len(cands) == 1:
            r = cands.iloc[0]
            s = _name_score(text, r)
            rows.append((m, r["BUILDING_ID"], "dese_code", s, round((100 + s) / 2)))
        elif len(cands) > 1:
            # Shared code: buildings on one code share the DESE name, so compare the
            # BuildBPS building name only, and keep the best-scoring building(s).
            t = _clean(text)
            scored = [(r["BUILDING_ID"], int(fuzz.token_set_ratio(t, _clean(r["SCHOOL_NAME_BUILDBPS"]))))
                      for _, r in cands.iterrows()]
            best = max(s for _, s in scored)
            picks = [(bid, s) for bid, s in scored if s == best]
            method = f"dese_code_shared({len(cands)})+buildbps_name"
            if len(picks) > 1:
                method += f"_tie({len(picks)})"
            for bid, s in picks:
                conf = round((100 + s) / 2)
                if len(picks) > 1:  # name cannot tell the buildings apart -> verify list
                    conf = min(conf, cfg["match_confidence_headline"] - 1)
                rows.append((m, bid, method, s, conf))
        else:
            scored = sorted(((r["BUILDING_ID"], _name_score(text, r)) for _, r in b.iterrows()),
                            key=lambda x: -x[1])
            bid, s = scored[0]
            rows.append((m, bid, "name_only", s, s))
    out = pd.DataFrame([{
        "MSBA_ID": m["MSBA_ID"], "SOI": m["SOI"], "msba_text": m["DISTRICT_AND_SCHOOL_AS_PRINTED"],
        "Project_Phase": m["Project_Phase"], "Project_Type": m["Project_Type"],
        "Project_Scope": m["Project_Scope"], "BUILDING_ID": bid, "match_method": method,
        "name_score": s, "match_confidence": conf,
        "active": m["Project_Phase"] in cfg["active_phases"],
    } for m, bid, method, s, conf in rows])
    unknown = set(msba_projects()["Project_Phase"]) - set(cfg["active_phases"]) - set(cfg["completed_phases"])
    if unknown:
        raise ValueError(f"Project_Phase values not listed in rules.yaml pipeline: {unknown}")
    return out


def pipeline_status(building_id: str) -> dict:
    """Pipeline status for one building.

    Returns in_msba_pipeline, pipeline_match (best active match), all matches
    (incl. completed projects as history), and verify items.
    """
    cfg = pipeline_config()
    hi, lo = cfg["match_confidence_headline"], cfg["match_confidence_verify"]
    m = match_msba_rows()
    m = m[m["BUILDING_ID"] == building_id].sort_values(["active", "match_confidence"], ascending=False)
    confident_active = m[m["active"] & (m["match_confidence"] >= hi)]
    verify = m[(m["match_confidence"] >= lo) & (m["match_confidence"] < hi)]
    best = confident_active.iloc[0] if len(confident_active) else None
    return {
        "in_msba_pipeline": best is not None,
        "pipeline_match": ({"pipeline_text": best["msba_text"], "msba_id": best["MSBA_ID"],
                            "phase": best["Project_Phase"], "type": best["Project_Type"],
                            "scope": best["Project_Scope"], "match_method": best["match_method"],
                            "match_confidence": int(best["match_confidence"])}
                           if best is not None else {"pipeline_text": None, "match_confidence": 0}),
        "all_matches": m[m["match_confidence"] >= lo].to_dict("records"),
        "verify": [f"MSBA {r['MSBA_ID']} '{r['msba_text']}' ({r['Project_Phase']}, {r['Project_Scope']}): "
                   f"match confidence {r['match_confidence']} via {r['match_method']}; check by hand"
                   for _, r in verify.iterrows()],
    }


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    pd.set_option("display.max_colwidth", 48)
    m = match_msba_rows().merge(buildings()[["BUILDING_ID", "SCHOOL_NAME_BUILDBPS"]], on="BUILDING_ID")
    print(m[["MSBA_ID", "msba_text", "Project_Phase", "Project_Scope", "BUILDING_ID",
             "SCHOOL_NAME_BUILDBPS", "match_method", "name_score", "match_confidence", "active"]]
          .to_string(index=False))
