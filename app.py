"""Money on the Table - Streamlit app (Phase 4: first working version).

Reads only generated files in cache/ (plus config/rules.yaml for the rules panel).
Build the cache first:  python -m scripts.precompute
Run:                    streamlit run app.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st
import yaml

from src import audit, soi, validator

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
DISCLAIMER = ("Hackathon exercise using public and simulated data. Not Boston Public Schools policy or an "
              "official condition assessment. Simulated findings are not real conditions.")
PAGES = ["Money on the Table", "Candidates", "Building detail", "Council list & audit"]
PROGRAMS = ["ARP_ROOF", "ARP_WINDOWS_DOORS", "ARP_HEAT_PUMP", "CORE"]
PROGRAM_NAMES = {"ARP_ROOF": "ARP roof", "ARP_WINDOWS_DOORS": "ARP windows/doors",
                 "ARP_HEAT_PUMP": "ARP heat pump", "CORE": "Core"}
LABEL_COLORS = {"PUBLIC": "#1b7f3b", "DERIVED": "#1f5fa8", "SIMULATED": "#b35c00", "EXTERNAL": "#6a3fa0"}
STATUS_ICON = {"pass": "✅", "fail": "❌", "verify": "❔"}

st.set_page_config(page_title="Money on the Table", page_icon="💲", layout="wide")


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def _mtime(p: Path) -> float:
    return p.stat().st_mtime if p.exists() else 0.0


@st.cache_data
def _load_json(path: str, mtime: float):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@st.cache_data
def _load_yaml(path: str, mtime: float):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def load():
    cand_p, sites_p, rules_p = CACHE / "candidates.json", CACHE / "capital_plan_matches.json", ROOT / "config" / "rules.yaml"
    if not cand_p.exists() or not sites_p.exists():
        st.error("cache/candidates.json not found. Run:  `python -m scripts.precompute`")
        st.stop()
    cands = _load_json(str(cand_p), _mtime(cand_p))
    sites = _load_json(str(sites_p), _mtime(sites_p))
    rules = _load_yaml(str(rules_p), _mtime(rules_p))
    return cands, sites, rules


def load_grok_status(name: str) -> dict:
    """cache/fca_status.json or cache/concerns_status.json, written by precompute. Missing -> not loaded."""
    p = CACHE / name
    if not p.exists():
        return {"status": "not loaded", "message": "Run python -m scripts.precompute after adding the Grok Bot file.",
                "accepted": [], "rejected": [], "warnings": [], "conflicts": [], "produced_by": None}
    return _load_json(str(p), _mtime(p))


def grok_badge(produced_by: str | None) -> str:
    who = produced_by or "Grok Bot"
    return (f"<span style='background:{LABEL_COLORS['SIMULATED']};color:white;padding:1px 7px;border-radius:8px;"
            f"font-size:0.8em;font-weight:600'>SIMULATED · extracted by {who}</span>")


def money(v) -> str:
    return "—" if v is None else f"${v:,.0f}"


def money_range(lo, hi) -> str:
    return money(lo) if lo == hi else f"{money(lo)}–{money(hi)}"


# ---------------------------------------------------------------------------
# Navigation (radio styled as tabs, so a row click can open Building detail)
# ---------------------------------------------------------------------------
if "page" not in st.session_state:
    st.session_state["page"] = PAGES[0]


def open_building(bid: str) -> None:
    st.session_state["building"] = bid
    st.session_state["page"] = "Building detail"


def _on_select(table_key: str, ids: list[str]):
    def cb():
        rows = st.session_state[table_key].selection.rows
        if rows:
            open_building(ids[rows[0]])
    return cb


cands, sites_meta, rules = load()
by_id = {c["building_id"]: c for c in cands}
sites = sites_meta["all_fy27_sites"]
label = rules["money"]["label"]

st.title("Money on the Table")
st.caption("Boston Public Schools · FY27 capital plan vs. MSBA state co-funding · Team Hustlers")
st.warning(DISCLAIMER, icon="⚠️")
st.radio("Section", PAGES, key="page", horizontal=True, label_visibility="collapsed")
st.divider()
page = st.session_state["page"]


# ---------------------------------------------------------------------------
# 1. Money on the Table
# ---------------------------------------------------------------------------
def page_money():
    mot = [s for s in sites if s["outcome"] == "money_on_table"]
    ver = [s for s in sites if s["outcome"] == "verify"]
    lo = sum(s["est_state_share_low"] for s in mot)
    hi = sum(s["est_state_share_high"] for s in mot)
    n_proj = len({s["project_number"] for s in mot})

    c1, c2, c3 = st.columns(3)
    c1.metric("FY27 projects the city plans to fund alone that look MSBA-eligible", n_proj,
              help="Match confidence >= 85, scope fits an MSBA program, building passes that program, "
                   "building not in the MSBA pipeline, project not already an MSBA project.")
    c2.metric("Estimated potential state share", money_range(lo, hi), help=label)
    c3.metric("Projects to verify by hand", len({s["project_number"] for s in ver}))
    st.caption(f"Money is a low–high range: **{label}**. Rate and method: `config/rules.yaml` → money.")

    def site_table(rows, key, with_money=True):
        if not rows:
            st.info("None.")
            return
        df = pd.DataFrame([{
            "Project": f"{r['project_number']} {r['project_name']}",
            "Site (as in plan)": r["site_text"],
            "Matched building": f"{r['building_id']} {r['school_name'] or ''}",
            "Confidence": r["match_confidence"],
            "Scope": ", ".join(r["scope"] + [f"{t} (tentative)" for t in r["tentative_scope"]]),
            "Plan amount (this school)": money(r["fy27_amount"]),
            **({"State share": money_range(r["est_state_share_low"], r["est_state_share_high"])
                if "est_state_share_low" in r else "—"} if with_money else {}),
            "Why": r["reason"],
        } for r in rows])
        st.dataframe(df, hide_index=True, width="stretch", on_select=_on_select(key, [r["building_id"] for r in rows]),
                     selection_mode="single-row", key=key)
        st.caption("Click a row to open the building.")

    st.subheader("Money on the Table projects")
    site_table(mot, "tbl_mot")
    if mot:
        with st.expander("How each estimate was calculated"):
            for r in mot:
                st.markdown(f"- **{r['project_number']} → {r['building_id']}**: {r['amount_basis']}. "
                            f"Total project budget {money(r['total_budget'])} across {r['n_sites']} school(s).")

    st.subheader("Verify list")
    st.caption("Not in the headline. Confidence 60–84, a tie between buildings, tentative scope, or missing data.")
    site_table(ver, "tbl_verify")

    with st.expander("FY27 projects with an MSBA-fitting scope that are not eligible (and why)"):
        ne = [s for s in sites if s["outcome"] == "not_eligible" and (s["programs_fit"] or s["tentative_scope"])]
        site_table(ne, "tbl_ne", with_money=False)

    with st.expander(f"All {len(sites)} FY27 BPS project-site rows"):
        st.dataframe(pd.DataFrame([{
            "Project": s["project_number"], "Title": s["project_name"], "Site": s["site_text"],
            "Building": s["building_id"], "Conf.": s["match_confidence"], "Scope": ", ".join(s["scope"]),
            "Outcome": s["outcome"], "Reason": s["reason"]} for s in sites]), hide_index=True, width="stretch")

    slippage_panel()

    st.subheader("MSBA rules used")
    scope = rules["msba_scope"]
    verified = scope.get("verified_on")
    if verified:
        st.success(f"Scope verified on {verified} against {scope.get('external_source')} (EXTERNAL)")
    else:
        st.warning("Program scope not yet verified against the MSBA SOI FAQ web page (verified_on is empty).")
    for key, p in scope["programs"].items():
        with st.container(border=True):
            st.markdown(f"**{p['name']} ({key})**: covers {', '.join(p['covers'])}")
            st.caption(f"Source: {p['source']}")
            if p.get("note"):
                st.caption(f"Note: {p['note']}")
            if p.get("next_opening"):
                st.caption(f"Next opening: {p['next_opening']} ({p['next_opening_source']})")
    mc = scope["minimum_project_cost_usd"]
    st.caption(f"Minimum project cost: {money(mc['value'])}. Source: {mc['source']}")
    st.subheader("Grok Bot files")
    st.caption("The app makes no Grok API calls. These files are made by hand from Grok Bot output and checked in Python.")
    for fname, title in (("fca_status.json", "FCA conversions (cache/fca_normalized.json)"),
                         ("concerns_status.json", "Community concerns (cache/concerns.json)")):
        gs = load_grok_status(fname)
        with st.expander(f"{title}: {gs['status']}"
                         + (f" · {len(gs['accepted'])} accepted, {len(gs['rejected'])} rejected" if gs["status"] == "loaded" else "")):
            if gs["status"] != "loaded":
                st.info(gs["message"])
                continue
            st.caption(f"produced_by: {gs['produced_by']}")
            if gs["rejected"]:
                st.markdown("**Rejected records**")
                st.dataframe(pd.DataFrame(gs["rejected"]), hide_index=True, width="stretch")
            if gs["warnings"]:
                st.markdown("**Warnings**")
                for w in gs["warnings"]:
                    st.markdown(f"- {w}")
            if not gs["rejected"] and not gs["warnings"]:
                st.success("All records passed the checks.")

    with st.expander("Thresholds and team assumptions"):
        rows = [{"Name": k, "Value": v["value"], "Assumption": "yes" if v.get("assumption") else "no", "Source": v["source"]}
                for k, v in rules["constants"].items() if isinstance(v, dict)]
        m = rules["money"]
        rows.append({"Name": "reimbursement rate (low–high)", "Value": f"{m['reimbursement_rate_low']}–{m['reimbursement_rate_high']}",
                     "Assumption": "yes" if m["rate_assumption"] else "no", "Source": m["rate_source"]})
        rows.append({"Name": "split multi-school budgets", "Value": rules["capital_plan"]["split_multi_school_budget"],
                     "Assumption": "yes", "Source": rules["capital_plan"]["split_source"]})
        rows.append({"Name": "priority weights", "Value": json.dumps(rules["priority_weights"]),
                     "Assumption": "yes", "Source": rules["priority_weights_source"]})
        st.dataframe(pd.DataFrame(rows).astype(str), hide_index=True, width="stretch")


FLAG_LABELS = {"scaled_back": "⬇️ scaled back / deferred", "moved_later": "⏪ moved later", "stuck": "⏸️ stuck",
               "grew": "⬆️ grew in cost", "disappeared": "❓ disappeared"}


def slippage_panel():
    p = CACHE / "slippage.json"
    st.subheader("Slippage: how BPS projects changed across the FY24–FY27 capital plans")
    if not p.exists():
        st.info("Run python -m scripts.precompute to build cache/slippage.json.")
        return
    slip = _load_json(str(p), _mtime(p))
    s_cfg = rules["slippage"]
    st.caption(f"Projects matched across plans by project number. The plans have no schedule dates, so 'moved later' "
               f"means the status went back a stage; 'scaled back' means the budget fell ≥ {s_cfg['scaled_back_pct']}% "
               f"before construction; 'stuck' means the same pre-construction status in ≥ {s_cfg['stuck_plans']} plans; "
               f"'grew' means +{s_cfg['grew_pct']}% or more. Thresholds are team assumptions. "
               "'Disappeared' projects last seen 'In Construction' may simply be finished.")
    counts = {k: sum(k in r["flags"] for r in slip) for k in FLAG_LABELS}
    cols = st.columns(len(FLAG_LABELS))
    for col, (k, lab) in zip(cols, FLAG_LABELS.items()):
        col.metric(lab, counts[k])
    c1, c2 = st.columns([3, 2])
    pick = c1.multiselect("Show flags", list(FLAG_LABELS), default=["scaled_back", "moved_later", "stuck"],
                          format_func=FLAG_LABELS.get, key="slip_flags")
    msba_only = c2.checkbox("Only projects whose scope fits an MSBA program", value=True, key="slip_msba")
    rows = [r for r in slip if set(pick) & set(r["flags"]) and (r["msba_fit"] or not msba_only)]
    if not rows:
        st.info("No projects match these filters.")
        return
    df = pd.DataFrame([{
        "Project": f"{r['project_number']} {r['project_title']}",
        **{f"FY{fy}": (money(r[f'FY{fy}_budget']) + f" · {r[f'FY{fy}_status']}") if r[f"FY{fy}_status"] else "—"
           for fy in (24, 25, 26, 27)},
        "Flags": ", ".join(FLAG_LABELS[f] for f in r["flags"]),
        "MSBA fit": ", ".join(r["msba_fit"]),
        "Change per year": " | ".join(r["changes"]),
    } for r in rows])
    st.dataframe(df, hide_index=True, width="stretch",
                 column_config={"Change per year": st.column_config.TextColumn(width="large")})


# ---------------------------------------------------------------------------
# 2. Candidates
# ---------------------------------------------------------------------------
def page_candidates():
    c1, c2, c3 = st.columns([3, 2, 2])
    progs = c1.multiselect("Passes program (any of)", PROGRAMS, format_func=PROGRAM_NAMES.get)
    only_mot = c2.checkbox("Money on the Table only")
    hide_pipe = c2.checkbox("Hide buildings in MSBA pipeline")
    q = c3.text_input("Search name or ID")

    rows = []
    for c in sorted(cands, key=lambda c: -c["priority_score"]):
        if progs and not set(progs) & set(c["programs"]):
            continue
        if only_mot and not c["money_on_table"]:
            continue
        if hide_pipe and c["in_msba_pipeline"]:
            continue
        if q and q.lower() not in f"{c['building_id']} {c['school_name']}".lower():
            continue
        rows.append(c)
    st.caption(f"{len(rows)} of {len(cands)} buildings · sorted by priority score (team-assumed weights) · "
               "click a row to open the building")
    df = pd.DataFrame([{
        "Building": c["building_id"], "School": c["school_name"],
        "Priority": c["priority_score"],
        **{PROGRAM_NAMES[p]: STATUS_ICON[c["program_status"][p]] for p in PROGRAMS},
        "MSBA pipeline": "in pipeline" if c["in_msba_pipeline"] else "",
        "Money on table": money_range(c["est_state_share_low"], c["est_state_share_high"]) if c["money_on_table"] else "",
        "To verify": str(len(c["verify_list"]) or ""),
    } for c in rows])
    if df.empty:
        st.info("No buildings match these filters.")
        return
    st.dataframe(df, hide_index=True, width="stretch", height=560,
                 column_config={"Priority": st.column_config.ProgressColumn("Priority", min_value=0, max_value=100, format="%.1f")},
                 on_select=_on_select("tbl_cand", [c["building_id"] for c in rows]), selection_mode="single-row", key="tbl_cand")
    st.caption("✅ passes · ❌ fails · ❔ data missing, verify by hand")


# ---------------------------------------------------------------------------
# 3. Building detail
# ---------------------------------------------------------------------------
def badge(lab: str) -> str:
    return (f"<span style='background:{LABEL_COLORS.get(lab, '#555')};color:white;padding:1px 7px;"
            f"border-radius:8px;font-size:0.8em;font-weight:600'>{lab}</span>")


def page_building():
    ids = [c["building_id"] for c in sorted(cands, key=lambda c: -c["priority_score"])]
    if st.session_state.get("building") not in ids:
        st.session_state["building"] = ids[0]
    st.selectbox("Building", ids, key="building",
                 format_func=lambda b: f"{b} · {by_id[b]['school_name']} · priority {by_id[b]['priority_score']}")
    c = by_id[st.session_state["building"]]

    st.header(f"{c['school_name']} ({c['building_id']})")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Programs passed", ", ".join(PROGRAM_NAMES[p] for p in c["programs"]) or "none")
    m2.metric("Priority score", c["priority_score"])
    m3.metric("MSBA pipeline", "in pipeline" if c["in_msba_pipeline"] else "not in pipeline")
    m4.metric("Est. state share", money_range(c["est_state_share_low"], c["est_state_share_high"])
              if c["money_on_table"] else "—", help=label)
    if c["money_on_table"]:
        st.success(f"Money on the Table: {money_range(c['est_state_share_low'], c['est_state_share_high'])} ({label})")
    if c["verify_list"]:
        with st.expander(f"Verify list ({len(c['verify_list'])})", expanded=True):
            for v in c["verify_list"]:
                st.markdown(f"- {v}")

    ev = {e["id"]: e for e in c["evidence"]}

    # Eligibility checklist
    st.subheader("Eligibility checklist")
    st.markdown(" · ".join(f"{STATUS_ICON[c['program_status'][p]]} **{PROGRAM_NAMES[p]}**: {c['program_status'][p]}"
                           for p in PROGRAMS))
    groups = rules["programs"]
    order = ["COMMON", "ARP", "ARP_ROOF", "ARP_WINDOWS_DOORS", "ARP_HEAT_PUMP", "CORE"]
    for g in order:
        rs = [r for r in c["eligibility"] if r["program"] == g]
        used_by = [PROGRAM_NAMES[p] for p, gs in groups.items() if g in gs]
        with st.expander(f"{g} rules (used by {', '.join(used_by)})",
                         expanded=g in ("COMMON",) or any(p in c["programs"] for p, gs in groups.items() if g in gs)):
            for r in rs:
                icon = {True: "✅", False: "❌", None: "❔"}[r["passed"]]
                tags = ""
                if r["assumption"]:
                    tags += " :orange-background[ASSUMPTION]"
                if not r["required"]:
                    tags += " :gray-background[advisory]"
                st.markdown(f"{icon} **{r['description']}**{tags}  \n"
                            f"<small>{r['detail']} · evidence: {', '.join(r['evidence_ids']) or '—'}</small>",
                            unsafe_allow_html=True)
                st.caption(f"Source: {r['source']}" + (f" · Data: {r['data_note']}" if r.get("data_note") else ""))

    # Evidence
    st.subheader("Evidence")
    labs = sorted({e["label"] for e in c["evidence"]})
    st.markdown("Labels: " + " ".join(badge(l) for l in ["PUBLIC", "DERIVED", "SIMULATED", "EXTERNAL"]) +
                " · Grok Bot facts will show as SIMULATED · extracted by Grok Bot", unsafe_allow_html=True)
    edf = pd.DataFrame([{"ID": e["id"], "Fact": e["fact"], "Value": e["value"],
                         "Label": e["label"] + (f" · {e['produced_by']}" if e.get("produced_by") else ""),
                         "File": e["file"], "Column": e["column"], "Key": e["key"]} for e in c["evidence"]])

    def color_label(v):
        return f"background-color:{LABEL_COLORS.get(v.split(' ·')[0], '#555')};color:white;font-weight:600"
    st.dataframe(edf.style.map(color_label, subset=["Label"]), hide_index=True, width="stretch",
                 height=min(38 + 35 * len(edf), 600))
    _ = labs

    # Capital plan + money
    st.subheader("FY27 capital plan matches")
    if not c["capital_plan_matches"]:
        st.info("No FY27 BPS capital project matched this building (confidence ≥ 60).")
    else:
        st.dataframe(pd.DataFrame([{
            "Project": f"{m['project_number']} {m['project_name']}", "Site": m["site_text"],
            "Confidence": m["match_confidence"], "Scope": ", ".join(m["scope"]),
            "Plan amount (this school)": money(m["fy27_amount"]), "Outcome": m["outcome"],
            "State share": money_range(m["est_state_share_low"], m["est_state_share_high"]) if "est_state_share_low" in m else "—",
            "Why": m["reason"]} for m in c["capital_plan_matches"]]), hide_index=True, width="stretch")
        for m in c["capital_plan_matches"]:
            if "amount_basis" in m:
                st.caption(f"{m['project_number']}: {m['amount_basis']} · {label}")

    st.subheader("MSBA pipeline")
    pm = c["pipeline_match"]
    if c["in_msba_pipeline"]:
        st.markdown(f"Active MSBA project **{pm.get('msba_id')}**: {pm.get('type')} / {pm.get('scope')} "
                    f"({pm.get('phase')}), matched '{pm.get('pipeline_text')}' via {pm.get('match_method')}, "
                    f"confidence {pm.get('match_confidence')}.")
    else:
        st.markdown("No active MSBA project found for this building.")

    with st.expander("Priority score breakdown (team-assumed weights)"):
        w = rules["priority_weights"]
        p = c["priority_parts"]
        st.dataframe(pd.DataFrame([{"Part": k, "Value (0-1)": p[k], "Weight": w[k], "Points": round(100 * w[k] * p[k], 1)}
                                   for k in w]), hide_index=True, width="stretch")
        st.caption(f"Worst relevant system condition: {p.get('_worst_condition')} · "
                   f"roof/window/boiler/heating/ventilation work orders since Dec 2021: {p.get('_work_orders_count')}")

    # FCA (Grok Bot file, checked in Python)
    st.subheader("Consultant report (FCA) vs. our systems data")
    fca = load_grok_status("fca_status.json")
    if fca["status"] != "loaded":
        st.info(fca["message"])
    else:
        mine = [r for r in fca["accepted"] if r["building_id"] == c["building_id"]]
        if not mine:
            st.caption("No consultant report for this building in the FCA file (30 of 141 buildings have one).")
        else:
            r0 = mine[0]
            st.markdown(f"{grok_badge(fca['produced_by'])} &nbsp; Consultant {r0['consultant']} · {r0['firm']} · "
                        f"site visit {r0['site_visit_date']} · scale: *{r0['rating_scale']}*", unsafe_allow_html=True)
            conf = [r for r in mine if r["conflict"]]
            if conf:
                st.error(f"{len(conf)} conflict(s) of 2+ points: "
                         + "; ".join(f"{r['system']} FCA {r['normalized_1_to_5']} vs data {r['data_condition_1_to_5']}" for r in conf))
            fdf = pd.DataFrame([{
                "System": r["system"], "Original rating": r["original_rating"],
                "Normalized (1-5)": r["normalized_1_to_5"], "Our data (1-5)": r["data_condition_1_to_5"],
                "Difference": r["difference"], "Conflict": "⚠️ yes" if r["conflict"] else "",
                "Conversion reason": r["conversion_reason"], "Python checks": "; ".join(r["warnings"]),
            } for r in mine])
            st.dataframe(fdf, hide_index=True, width="stretch")
            st.caption("Ratings converted by the Grok Bot outside the app; conflicts (difference ≥ 2) flagged by Python. "
                       "1 = Excellent, 5 = Critical.")

    # Community concerns (Grok Bot file, checked in Python)
    st.subheader("Community concerns")
    cc = load_grok_status("concerns_status.json")
    if cc["status"] != "loaded":
        st.info(cc["message"])
    else:
        mine = sorted((x for x in cc["accepted"] if x["building_id"] == c["building_id"]), key=lambda x: x["meeting_date"])
        if not mine:
            st.caption("No concerns about this building in the Facilities Subcommittee minutes file.")
        else:
            st.markdown(grok_badge(cc["produced_by"]), unsafe_allow_html=True)
            for x in mine:
                quote = f' — "{x["quote"]}"' if x.get("quote") else ""
                st.markdown(f"- **{x['meeting_date']}** · {x['speaker_role']} · {x['topic']}: {x['concern_summary']}{quote}")
            st.caption("Extracted by the Grok Bot from SIMULATED minutes. Python matched the school, checked each quote "
                       "against the minutes text and the 15-word limit, and rejected any record with a name field.")
    soi_section(c)


# ---------------------------------------------------------------------------
# Statement of Interest: export pack -> paste Grok Bot draft -> validate -> approve / edit / reject
# ---------------------------------------------------------------------------
def _draft_source(bid: str, text: str) -> str:
    saved = audit.load_draft(bid)
    if saved is None:
        return "grok_bot"           # first paste is the bot's draft
    return saved["source"] if saved.get("text") == text else "human_edit"


def _act(bid: str, action: str, evidence: list, school: str):
    text = st.session_state.get(f"draft_{bid}", "")
    reviewer = st.session_state.get("reviewer", "")
    note = st.session_state.get(f"note_{bid}", "")
    res = validator.validate(text, evidence, bid, school, soi.pack_code({'building_id': bid, 'evidence': evidence}))
    try:
        if action == "save_draft":
            audit.save_draft(bid, text, "grok_bot", res, "draft")
            audit.log_action(bid, "save_draft", reviewer, "grok_bot", res["overall"], text, res["word_count"], "pasted Grok Bot draft")
            st.session_state["soi_msg"] = ("success", "Saved as the Grok Bot draft.")
        elif action == "edit":
            audit.save_draft(bid, text, "human_edit", res, "draft", reviewer)
            audit.log_action(bid, "edit", reviewer, "human_edit", res["overall"], text, res["word_count"], note)
            st.session_state["soi_msg"] = ("success", f"Edit saved by {reviewer} (validation {res['overall']}).")
        else:
            src = _draft_source(bid, text)
            status = "approved" if action == "approve" else "rejected"
            audit.log_action(bid, action, reviewer, src, res["overall"], text, res["word_count"], note)
            audit.save_draft(bid, text, src, res, status, reviewer)
            st.session_state["soi_msg"] = ("success" if action == "approve" else "warning",
                                           f"{status.capitalize()} by {reviewer}. Logged in cache/audit_log.csv.")
    except ValueError as e:
        st.session_state["soi_msg"] = ("error", str(e))


def soi_section(c: dict):
    bid, school = c["building_id"], c["school_name"]
    st.subheader("Statement of Interest")
    st.caption("The SOI is drafted by our Grok Bot \"SOI Drafter\" outside the app (instructions: config/soi_prompt.md). "
               "The app exports the evidence pack, checks the pasted draft in plain Python, and records the review.")

    # 1. Export
    pack = soi.evidence_pack_md(c)
    st.download_button("1 · Export evidence pack", pack, file_name=f"evidence_{bid}.md", mime="text/markdown",
                       on_click=soi.export_pack, args=(c,), key=f"dl_{bid}", type="primary")
    st.caption(f"Pack code **{soi.pack_code(c)}**. Also saved to exports/evidence_{bid}.md. Send the Grok Bot the file, the pasted text, "
               f"or the GitHub link {soi.RAW_BASE}/evidence_{bid}.md (after pushing evidence_packs/). The draft must start with the pack code.")
    with st.expander("Preview evidence pack"):
        st.code(pack, language="markdown")

    # Saved state
    saved = audit.load_draft(bid)
    if saved:
        chip = {"approved": "green", "rejected": "red", "draft": "gray"}[saved["status"]]
        st.markdown(f":{chip}-background[{saved['status'].upper()}] source **{saved['source']}** · validation "
                    f"**{saved['validation_result']}** · {saved.get('reviewer') or 'no reviewer'} · {saved['updated_at']}")

    # 2. Paste
    key = f"draft_{bid}"
    if key not in st.session_state:
        st.session_state[key] = saved["text"] if saved else ""
    text = st.text_area("2 · Paste the SOI draft from the Grok Bot (or edit it here)", key=key, height=300)
    st.button("Save as Grok Bot draft", key=f"save_{bid}", disabled=not text.strip(),
              on_click=_act, args=(bid, "save_draft", c["evidence"], school))

    if not text.strip():
        return

    # 3. Validate (live, plain Python)
    res = validator.validate(text, c["evidence"], bid, school, soi.pack_code(c))
    st.markdown("**3 · Validation**")
    if res["overall"] == "PASS":
        st.success(f"PASS: {res['summary']} · {res['word_count']} words")
    else:
        st.error(f"FAIL: {res['summary']} · {res['word_count']} words. Approve stays disabled until every sentence passes.")
    for w in res["warnings"]:
        st.warning(w)
    vdf = pd.DataFrame([{
        "Result": {True: "✅ PASS", False: "❌ FAIL", None: "·"}[it["passed"]],
        "Kind": it["kind"], "Text": it["text"],
        "Why": "; ".join(it["reasons"] + [f"(warning) {w}" for w in it.get("warnings", [])]),
    } for it in res["items"]])
    st.dataframe(vdf, hide_index=True, width="stretch",
                 column_config={"Text": st.column_config.TextColumn(width="large"), "Why": st.column_config.TextColumn(width="medium")})
    if res["appendix_text"]:
        with st.expander("Bot's unused-evidence list (shown, not validated, not part of the approved SOI)"):
            st.text(res["appendix_text"])

    # 4. Review
    st.markdown("**4 · Review**")
    src = _draft_source(bid, text)
    c1, c2 = st.columns([2, 3])
    reviewer = c1.text_input("Reviewer name (required)", key="reviewer")
    c2.text_input("Note (optional; reason for an edit or reject)", key=f"note_{bid}")
    st.caption(f"Draft source if acted on now: **{src}** (text differs from the saved Grok Bot draft → human_edit)")
    b1, b2, b3, _ = st.columns([1, 1, 1, 3])
    has_name = bool(reviewer.strip())
    b1.button("✅ Approve", key=f"approve_{bid}", type="primary", disabled=not (has_name and res["overall"] == "PASS"),
              on_click=_act, args=(bid, "approve", c["evidence"], school),
              help="Needs a reviewer name and a PASS result.")
    b2.button("✏️ Save edit", key=f"edit_{bid}", disabled=not has_name,
              on_click=_act, args=(bid, "edit", c["evidence"], school), help="Always allowed with a reviewer name.")
    b3.button("❌ Reject", key=f"reject_{bid}", disabled=not has_name,
              on_click=_act, args=(bid, "reject", c["evidence"], school))
    msg = st.session_state.pop("soi_msg", None)
    if msg:
        getattr(st, msg[0])(msg[1])

    rows = [r for r in audit.read_log() if r["building_id"] == bid]
    if rows:
        with st.expander(f"Review history for {bid} ({len(rows)} entries)"):
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


# ---------------------------------------------------------------------------
# 4. Council list & audit (full exports come in Phase 8)
# ---------------------------------------------------------------------------
def page_council():
    approved = []
    for c in cands:
        d = audit.load_draft(c["building_id"])
        if d and d["status"] == "approved":
            approved.append((c, d))
    st.subheader(f"Approved SOI drafts ({len(approved)})")
    if not approved:
        st.info("No approved drafts yet. Approve one in Building detail → Statement of Interest.")
    for c, d in approved:
        with st.expander(f"{c['building_id']} · {c['school_name']} · approved by {d['reviewer']} · {d['updated_at']}"):
            st.markdown(d["approved_text"] or d["text"])
    if approved:
        if st.button("Export City Council list", type="primary", key="export_council"):
            csv_p, md_p, n = audit.export_council_list(cands)
            st.session_state["council_export"] = (str(csv_p), str(md_p), n)
        exp = st.session_state.get("council_export")
        if exp:
            st.success(f"Wrote {exp[2]} approved draft(s) to exports/council_list.csv and exports/council_list.md")
            d1, d2 = st.columns(2)
            d1.download_button("Download council_list.csv", Path(exp[0]).read_bytes(), "council_list.csv", "text/csv")
            d2.download_button("Download council_list.md", Path(exp[1]).read_bytes(), "council_list.md", "text/markdown")
    st.subheader("Audit log")
    rows = audit.read_log()
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    else:
        st.info("No review actions yet. Every approve / edit / reject is logged here and in cache/audit_log.csv.")


{"Money on the Table": page_money, "Candidates": page_candidates,
 "Building detail": page_building, "Council list & audit": page_council}[page]()
