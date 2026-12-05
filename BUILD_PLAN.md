# Money on the Table — Build Plan for Claude Code

Team Hustlers · Grok Bot Hackathon: Massachusetts Infrastructure · Schools track · Dec 5, 2026

**How to use this file:** read it fully before writing any code. Build ONE phase at a time. At the end of each phase, stop, summarize what you built, and tell me exactly how to check it. Do not start the next phase until I say so.

---

## 1. What we are building

A Streamlit app that helps Boston Public Schools (BPS) facilities staff stop leaving state repair money on the table.

1. **Eligibility screen (plain Python).** Check all 141 BPS buildings against Massachusetts School Building Authority (MSBA) program rules.
2. **Money on the Table (plain Python, the headline).** Find projects in Boston's FY27 capital plan that the city plans to fund alone, that look eligible for MSBA co-funding, and that are NOT already in the MSBA pipeline. Show an estimated range of the potential state share.
3. **Evidence pack + SOI draft.** Collect cited facts per building. The Statement of Interest (SOI) draft is written by a **Grok Bot** (outside the app) from an exported evidence pack and pasted back in. A validator (plain Python) blocks uncited sentences and unknown numbers.

> **Change of plan (Dec 5, 2026): no Grok API key.** The app makes **no** Grok API calls. All Grok work is done by our Grok Bot outside the app, and its output comes back as files or pasted text:
> - SOI drafts → pasted into the app (Phase 6).
> - FCA rating conversions → `cache/fca_normalized.json`, created by hand from Grok Bot output (format: Appendix C).
> - Community concerns → `cache/concerns.json`, created by hand from Grok Bot output (format: Appendix C).
>
> Removed: `grok_client.py`, `drafter.py`, `agent.py`, the "Draft with Grok API" button, and the Ask-the-agent tab (old Phase 7). Facts from Grok Bot files are labeled **`SIMULATED`** with `produced_by: "Grok Bot"`, and they display as "SIMULATED · extracted by Grok Bot".
4. **Human review.** Staff approve / edit / reject with their name. Everything is logged. Approved drafts export as a list for City Council.

**Programs we target**
- **ARP (Accelerated Repair Program):** roof, window/door, and heat pump conversion projects in existing schools.
- **CORE (Core Program):** renovation, addition, new construction.

Confirm the current scope of each program from the documents in `DATA_DIR/rules/`. Do not assume.

---

## 2. Ground rules (apply to every phase)

1. **Never invent column names.** Read `DATA_DIR/DATA_DICTIONARY.md` and use `docs/column_map.md` (built in Phase 1).
2. **Never invent MSBA thresholds or rules.** Every rule in `config/rules.yaml` has a `source` (document in `rules/` + page/section, or a URL). If a value has no source, set `assumption: true` and the app must show it as an assumption.
3. **Code decides, Grok writes.** Eligibility pass/fail, capital plan matching, dollar estimates, the validator and the audit log are plain Python. Grok Bot output never decides eligibility or produces a dollar figure.
4. **Every fact shows its label:** `PUBLIC`, `DERIVED`, `SIMULATED` (from the file name prefix), or `EXTERNAL` (a web source we added). Facts from Grok Bot files also carry `produced_by: "Grok Bot"` and display as "SIMULATED · extracted by Grok Bot".
5. **Money is always a low–high range**, labeled "estimate from simulated assumptions."
6. **No names of members of the public** from meeting minutes. Any quote is under 15 words.
7. **Disclaimer banner on every page:** "Hackathon exercise using public and simulated data. Not Boston Public Schools policy or an official condition assessment. Simulated findings are not real conditions."
8. **No secrets in the repo.** `.env` holds only `DATA_DIR`. The repo is public.
9. **No network calls in the app.** Everything is read from `DATA_DIR` and `cache/`, so the demo works without Wi-Fi.
10. **Low-confidence matches never go into the headline.** They go to a "verify" list.
11. **When the data is unclear, stop and ask me.** Do not guess.

---

## 3. Environment

- OS: Windows. Python 3.11+.
- Data folder: path in `DATA_DIR` (contains `schools.sqlite`, the CSVs, `docs/`, `rules/`, `capital_plan_history/`, `DATA_DICTIONARY.md`, `SOURCES.csv`).
- No Grok API. Grok Bot output comes in as hand-made files in `cache/` and as pasted text.

**`.env.example`**
```
DATA_DIR=C:/path/to/data/schools
```

**`requirements.txt`**
```
streamlit
pandas
python-dotenv
pyyaml
rapidfuzz
pypdf
```

**`.gitignore`** must include: `.env`, `.venv/`, `cache/`, `exports/`, `__pycache__/`. Exceptions: `cache/fca_normalized.json` and `cache/concerns.json` are hand-made inputs, not generated files, so they ARE committed (`!cache/fca_normalized.json`, `!cache/concerns.json`).

---

## 4. Repo structure (target)

```
MoneyOnTheTable/
├─ app.py                    # Streamlit app, 4 tabs
├─ requirements.txt
├─ .env.example
├─ .gitignore
├─ README.md
├─ config/
│  ├─ rules.yaml             # eligibility rules, each with a source
│  └─ soi_prompt.md          # SOI drafting instructions for the Grok Bot
├─ docs/
│  └─ column_map.md          # real column names per file
├─ src/
│  ├─ db.py                  # data loading (sqlite + CSVs)
│  ├─ rules.py               # eligibility screen
│  ├─ evidence.py            # evidence pack per building
│  ├─ pipeline.py            # MSBA pipeline check
│  ├─ capital_plan.py        # FY27 matching + slippage
│  ├─ money.py               # state-share range
│  ├─ docs_index.py          # read FCA reports, minutes, rules docs
│  ├─ fca_normalize.py       # load + validate Grok Bot FCA file; flag conflicts
│  ├─ concerns.py            # load + validate Grok Bot concerns file
│  ├─ validator.py           # citation + number checks
│  └─ audit.py               # approvals log
├─ scripts/
│  └─ precompute.py          # builds cache/candidates.json end to end
├─ cache/                    # generated, not committed (except the 2 Grok Bot input files)
└─ exports/                  # evidence packs, council list, not committed
```

---

## 5. The shared data contract: `cache/candidates.json`

A list with one object per building. Every part of the app reads this file.

```json
{
  "building_id": "BPS-49",
  "school_name": "...",
  "programs": ["ARP_ROOF", "CORE"],
  "eligibility": [
    {"rule_id": "...", "program": "ARP_ROOF", "passed": true, "detail": "...", "evidence_ids": ["E1", "E3"]}
  ],
  "evidence": [
    {"id": "E1", "fact": "...", "value": "...", "file": "...", "key": "...", "column": "...", "label": "SIMULATED", "produced_by": null}
  ],
  "in_msba_pipeline": false,
  "pipeline_match": {"pipeline_text": "...", "match_confidence": 0},
  "capital_plan_matches": [
    {"project_name": "...", "fy27_amount": 0, "scope": "roof", "match_confidence": 92}
  ],
  "money_on_table": true,
  "est_state_share_low": 0,
  "est_state_share_high": 0,
  "priority_score": 0,
  "verify_list": []
}
```

`produced_by` is `null` for facts read by Python and `"Grok Bot"` for facts from the Grok Bot files.

Hand-made Grok Bot inputs (format in Appendix C): `cache/fca_normalized.json`, `cache/concerns.json`.
Generated files: `cache/capital_plan_matches.json`, `cache/fca_status.json` (accepted, rejected, warnings, conflicts), `cache/concerns_status.json`, `cache/docs_text.json`, `cache/drafts/<building_id>.json`, `cache/audit_log.csv`.

---

## 6. Phases

### Phase 0 — Setup

**Build**
- Create the repo structure above (empty modules with docstrings are fine), `requirements.txt`, `.env.example`, `.gitignore`.
- `src/db.py`: load `DATA_DIR` from `.env`; function to open `schools.sqlite` and list its tables; helper to read any CSV by file name.
- Print Windows setup commands for me:
  `python -m venv .venv`, `.venv\Scripts\activate`, `pip install -r requirements.txt`.

**Check**
- `python -c "from src.db import list_tables; print(list_tables())"` prints the sqlite tables.

---

### Phase 1 — Data map

**Build**
- Read `DATA_DIR/DATA_DICTIONARY.md`, `SOURCES.csv`, and the first rows of each file below.
- Write `docs/column_map.md`: for each file, the exact columns we need and what each means.
- Files we use:
  - `DERIVED_school_buildings.csv` (master, 141 buildings; join key `BUILDING_ID`, `DESE_SCHOOL_CODE`)
  - `SIMULATED_building_systems.csv` (18 systems per building: condition 1–5, deficiency, repair cost)
  - `SIMULATED_building_attributes.csv` (design capacity, current use, FCI)
  - `DERIVED_msba_project_list.csv` (statewide MSBA pipeline; district and school share one column)
  - `PUBLIC_capital_plan_fy27.csv` (all departments; filter to schools/BPS)
  - `capital_plan_history/PUBLIC_capital_plan_fy24.csv`, `fy25`, `fy26`
  - `PUBLIC_enrollment_history.csv` (join `org_code` = `DESE_SCHOOL_CODE`)
  - `SIMULATED_enrollment_projection.csv`
  - `SIMULATED_cost_options.csv`
  - `SIMULATED_district_context.json` (budget, MSBA assumptions, School Committee priorities)
  - `SIMULATED_work_orders.csv`
  - `PUBLIC_schools_buildbps_2015-16.csv` (uses `SMMA_Identifier` = `BUILDING_ID` without "BPS-")
  - `docs/SIMULATED_fca_reports/`, `docs/SIMULATED_meeting_minutes/`, `rules/`
- **Confirm which direction the 1–5 condition scale runs** (is 1 worst or best?) and write it in the column map.
- Add loader functions in `src/db.py` that return clean DataFrames using the column map.

**Check**
- 141 buildings load.
- Every join key works (report how many rows match on each join).
- List any assumptions you made and any columns you could not find.

---

### Phase 2 — Eligibility rules

**Build**
- Read the documents in `DATA_DIR/rules/` (MSBA regulations, SOI guide, process notes). Write `config/rules.yaml`.
- Each rule:
  ```yaml
  - rule_id: ARP_ROOF_CONDITION
    program: ARP_ROOF
    description: "Roof system in poor condition"
    check: {file: building_systems, system: roof, column: <from column map>, op: "<=", value: <from source or assumption>}
    source: "rules/<document>, section/page"
    assumption: false
  ```
- Rules to cover (only where the source supports them):
  - ARP_ROOF, ARP_WINDOWS_DOORS, ARP_HEAT_PUMP (system condition / age / deficiency)
  - CORE (overall building condition such as FCI, age, enrollment vs capacity)
  - Common: building is in active school use; building is not already in the MSBA pipeline.
- Add an `msba_scope` block at the top of `rules.yaml` listing which systems each program covers, with `source` and a `verified_on` field. I will check the MSBA SOI FAQ web page and give you the URL and date to add as an `EXTERNAL` source. Do not add web content yourself.
- `src/pipeline.py`: filter `DERIVED_msba_project_list.csv` to Boston rows (district and school are in one column; split or fuzzy-match carefully). Match to buildings with `rapidfuzz`. Return `in_msba_pipeline`, matched text, and confidence.
- `src/rules.py`: apply every rule to every building. Each result: `rule_id`, `program`, `passed`, `detail`, `evidence_ids`.
- `src/evidence.py`: build the evidence list per building (IDs `E1`, `E2`, ... stable per building). Include: system conditions + deficiencies + repair costs for relevant systems, current use, capacity, FCI, enrollment (latest actual and projected), MSBA pipeline status, and **work-order counts by system since Dec 2021** (e.g. roof-leak tickets). Every evidence item has `file`, `column`, `key`, `label`.

**Check**
- Print the count of buildings passing each program and the count already in the MSBA pipeline.
- Print the full eligibility + evidence for one building so I can verify it by hand.
- Counts should be neither 0 nor 141. If they are, stop and explain.

---

### Phase 3 — Money on the Table headline

**Build**
- `src/capital_plan.py`:
  - Filter `PUBLIC_capital_plan_fy27.csv` to school / BPS projects (use the department column from the column map).
  - Match each project to a building by school name with `rapidfuzz`; record `match_confidence` (0–100).
  - Classify scope from the project name/description: roof, windows/doors, heat pump, boiler, HVAC, renovation, new construction, other.
  - A project is **Money on the Table** when: confidence ≥ 85, scope fits an MSBA program per `msba_scope`, the building passes that program's rules, and the building is NOT in the MSBA pipeline.
  - Confidence 60–84 → `verify_list`. Below 60 → ignore.
- `src/money.py`:
  - State share = project cost × MSBA reimbursement rate range from `SIMULATED_district_context.json`. If the plan has no usable amount, use the range for that building and scope from `SIMULATED_cost_options.csv` and say so.
  - Always output low and high. Label: "estimate from simulated assumptions."
- `priority_score`: simple, explainable weighted score (condition severity, work-order count, enrollment vs capacity, money on table). Put the weights in `config/rules.yaml` and mark them as team assumptions.
- `scripts/precompute.py`: runs Phases 2–3 end to end and writes `cache/candidates.json`.

**Check**
- Print the headline: "N FY27 projects, estimated potential state share $X–$Y."
- Print every Money on the Table project with: project name, matched school, confidence, scope, amount, state-share range. I will check each one by hand.
- Print the verify list separately.

---

### Phase 4 — App (first working version)

**Build `app.py` with 4 tabs.** Disclaimer banner on every tab. Read only from `cache/` files.

1. **Money on the Table:** headline metric (N projects, $ range), table of flagged projects, verify list, and an "MSBA rules used" panel listing `msba_scope` with sources and `verified_on`.
2. **Candidates:** all 141 buildings with program flags, priority score, MSBA pipeline status; filters by program; click a row to open Building Detail.
3. **Building detail:** eligibility checklist (pass/fail with rule source; assumptions highlighted), evidence table with colored label badges (PUBLIC / DERIVED / SIMULATED / EXTERNAL), capital plan matches, state-share range. Leave placeholders for FCA conflicts, community concerns, and the SOI section.
4. **Council list & audit:** placeholder for now.

**Check**
- `streamlit run app.py` works. I can go from the headline to a building and see its evidence.
- From here on we always have a demo.

---

### Phase 5 — Grok Bot files + reading layers (no API)

The Grok Bot does the reading outside the app (Appendix B, steps 5–8). A teammate saves its JSON output by hand as `cache/fca_normalized.json` and `cache/concerns.json`. The app never calls Grok.

**Build**
- `src/docs_index.py`: list and read files in `docs/SIMULATED_fca_reports/`, `docs/SIMULATED_meeting_minutes/`, and `rules/` (PDF via `pypdf`, plus text/markdown). Simple keyword search function. Used to check Grok Bot output against the source text.
- `src/fca_normalize.py` (plain Python):
  - Load `cache/fca_normalized.json`. **If missing:** return an empty result, log a warning, and show "FCA comparison not loaded yet" in the app. Never crash.
  - Validate the shape exactly as in Appendix C. Drop a bad record (unknown building ID, unknown file, `system` not one of the 18 exact names, `normalized_1_to_5` not an integer 1–5) and list it in a "rejected records" report with the reason. Never drop the whole file for one bad record.
  - Check that each `file` exists in `docs/SIMULATED_fca_reports/` and that its building ID matches the file name.
  - Python compares `normalized_1_to_5` with `CONDITION_1_TO_5` in `SIMULATED_building_systems.csv` (same building + system) and flags a **conflict when the difference is ≥ 2 points**. Write `cache/fca_status.json`.
  - Add FCA findings to the evidence pack: `label: "SIMULATED"`, `produced_by: "Grok Bot"`, `file` = the report PDF.
- `src/concerns.py` (plain Python):
  - Load `cache/concerns.json`. **If missing:** empty result, warning, and "Community concerns not loaded yet" in the app.
  - Validate the shape exactly as in Appendix C. Drop and report any record that has an unknown or null `building_id` that Python cannot fuzzy-match from `school_name_as_written` (≥ 85), an unknown `file`, a `quote` of 15 words or more, or any extra field (e.g. a person's name).
  - Check that each `quote` appears in the source minutes text (whitespace-normalized). If it doesn't, drop the quote and keep the summary.
  - Add to the evidence pack: `label: "SIMULATED"`, `produced_by: "Grok Bot"`.
- Show FCA conflicts and community concerns in Building Detail, with a "SIMULATED · extracted by Grok Bot" badge.

**Check**
- With both files missing, the app runs and shows the "not loaded yet" notes.
- With a sample file containing one bad record of each kind, the rejected-records report lists each with its reason.
- Show 3 FCA conversions and 3 concerns so I can verify them against the source documents.

---

### Phase 6 — SOI: evidence pack export, Grok Bot draft, validator, approval

The SOI draft is written by our **Grok Bot "SOI Drafter"** outside the app. The app exports the evidence pack, accepts the pasted draft, validates it, and records approval. There is no in-app drafter.

**Build**
- `config/soi_prompt.md`: the drafting instructions (copy the text in Appendix A exactly). This is what the Grok Bot gets.
- In Building Detail add:
  1. **Export evidence pack** button → writes and downloads `exports/evidence_<BUILDING_ID>.md` containing: building name and ID, programs it qualifies for, eligibility results, and every evidence item as `[E1] fact: value (LABEL, file, column)`. Grok Bot facts show as `(SIMULATED · extracted by Grok Bot, file)`.
  2. **Paste SOI draft** text box (draft from the Grok Bot).
  3. Validation result shown per sentence.
  4. **Approve / Edit / Reject** with a required reviewer name field.
- `src/validator.py` (plain Python, no LLM):
  - Split the draft into sentences.
  - FAIL a sentence with no `[E#]` tag.
  - FAIL any `[E#]` tag that does not exist in this building's evidence pack.
  - FAIL any number (including $, %, counts, years) in a sentence that does not appear in the evidence values.
  - Return per-sentence pass/fail with the reason, plus an overall result. Approve is disabled unless the overall result is PASS (Edit is always allowed).
- Save drafts to `cache/drafts/<building_id>.json` with source (`grok_bot`, or `human_edit` after an edit), text, validation result.
- `src/audit.py`: append every approve / edit / reject to `cache/audit_log.csv` (time, building, action, reviewer name, draft source, validation result).

**Check**
- Export a pack for one building and show me the file.
- Paste a draft with one uncited sentence and one invented number: the validator must catch both.
- Approve a valid draft and show the audit log row.

---

### Phase 7 — (removed: Ask the agent needed the Grok API)

---

### Phase 8 — Slippage, Council list, polish

**Build**
- **Slippage panel** (Money on the Table tab): compare FY24, FY25, FY26, FY27 plans; match projects across years by name; flag projects that moved later, grew in cost, or disappeared. Show the change per year.
- **Council list & audit tab:** approved drafts list; export `exports/council_list.csv` and a combined `exports/council_list.md`; full audit log table.
- Run `scripts/precompute.py` fully. Paste and validate Grok Bot drafts for the top 5 buildings.
- Confirm the app runs with Wi-Fi off (everything from `DATA_DIR` and `cache/`).
- `README.md`: one-paragraph problem, how it works (4 steps), how the Grok Bot is used (SOI drafts, FCA conversions, community concerns; no API), setup commands, data labels and disclaimer, "code decides, Grok writes."
- Final check: no `.env`, `exports/`, or generated `cache/` files in git (only the 2 Grok Bot input files); disclaimer on every tab; no public names in concerns.

**Check**
- Full demo path works: headline → building → evidence → export pack → paste draft → validator PASS → approve → Council list.

---

## 7. If we fall behind

Cut in this order: slippage panel → heat pump rules → FCA harmonization → community concerns.

**Never cut:** the headline, the evidence pack, the SOI draft + validator, the approval + audit log, the disclaimer.

---

## Appendix A — `config/soi_prompt.md` (use this text exactly)

```
You draft Massachusetts School Building Authority (MSBA) Statements of Interest
for Boston Public Schools facilities staff. Each request includes an evidence
pack: a list of facts, each with an ID like [E1] and a source label (PUBLIC,
DERIVED, SIMULATED or EXTERNAL).

Rules:
- Use only facts from the evidence pack. Add nothing from outside it.
- End every sentence with the evidence IDs it relies on, like [E2][E5].
- Never write a number that is not in the evidence pack.
- Sections: Building and program; Deficiencies; Impact on students and
  operations; Enrollment and capacity; Why now.
- Under 400 words. Plain, factual tone. No exaggeration.
- After the draft, list any evidence you did not use and why.

This is a hackathon exercise using public and simulated data. It is not
BPS policy, and simulated findings are not real conditions.
```

## Appendix B — Grok Bot "SOI Drafter" (done by a teammate, not by Claude Code)

1. In the Grok Bot app, create a bot named "SOI Drafter."
2. Send it the text of Appendix A as its standing instructions.
3. For each building: attach `exports/evidence_<BUILDING_ID>.md` and send "Draft the SOI."
4. Copy the bot's draft into the app's "Paste SOI draft" box. The validator checks it, and a reviewer approves.

**FCA conversions and community concerns (replace the old API calls)**

5. Create a second bot, "FCA Reader". Send it the FCA prompt in Appendix C.1.
6. Attach the 30 PDFs from `docs/SIMULATED_fca_reports/` (in batches if needed). Merge the JSON outputs into one `cache/fca_normalized.json`. Keep one top-level object and append to `reports`.
7. Create a third bot, "Minutes Reader". Send it the concerns prompt in Appendix C.2.
8. Attach the 12 PDFs from `docs/SIMULATED_meeting_minutes/`. Save the merged output as `cache/concerns.json`.
9. Run `python -m src.fca_normalize` and `python -m src.concerns`. They print accepted and rejected records. Fix or re-ask the bot for any rejected ones.

## Appendix C — Grok Bot JSON formats

Rules for both files: plain JSON (no comments, no trailing commas, no Markdown fences), UTF-8, and exact field names. Unknown values are `null`, never invented. Python validates every record and rejects bad ones with a reason.

### C.1 `cache/fca_normalized.json`

```json
{
  "produced_by": "Grok Bot",
  "source_label": "SIMULATED",
  "created_on": "2026-12-05",
  "reports": [
    {
      "file": "BPS-049_consultant_A_2024-10-17.pdf",
      "building_id": "BPS-049",
      "firm": "Harborline Facilities Consulting (fictional)",
      "consultant": "A",
      "site_visit_date": "2024-10-17",
      "rating_scale": "1-5 scale: 1 Excellent, 2 Good, 3 Fair, 4 Poor, 5 Critical",
      "findings": [
        {
          "system": "Roof",
          "original_rating": "4",
          "normalized_1_to_5": 4,
          "conversion_reason": "Already on the 1-5 scale where 5 is worst.",
          "deficiency": "Original 1998 built-up membrane at end of life; active leaks over the third-floor classrooms and gym"
        }
      ]
    }
  ]
}
```

Field rules:
- `file`: exact PDF file name. `building_id`: as printed in the report (`BPS-…`). `consultant`: `"A"`, `"B"` or `"C"` from the file name. `site_visit_date`: `YYYY-MM-DD`.
- `rating_scale`: the firm's scale definition, copied from the report.
- `findings`: **one per system row in the report** (normally 18).
- `system`: exactly one of: `Roof`, `Exterior walls & masonry`, `Windows & exterior doors`, `Boiler / heating plant`, `Heating distribution (piping, radiators)`, `Ventilation / air handling`, `Cooling`, `Controls / building automation`, `Electrical service & distribution`, `Lighting`, `Fire alarm & life safety`, `Fire sprinklers`, `Toilets & plumbing fixtures`, `Plumbing distribution`, `Elevator / vertical access`, `Accessibility (entrances, toilets, routes)`, `Secure entry`, `Site paving, play areas & drainage`.
- `original_rating`: the rating exactly as printed, as a string (`"4"`, `"Poor"`, `"20%"`, `"Not present"`).
- `normalized_1_to_5`: integer 1–5, where **1 = Excellent and 5 = Critical (higher is worse)**, or `null` if it cannot be converted.
- `conversion_reason`: one short sentence.
- `deficiency`: the report's text for that system, or `null`.

### C.2 `cache/concerns.json`

```json
{
  "produced_by": "Grok Bot",
  "source_label": "SIMULATED",
  "created_on": "2026-12-05",
  "concerns": [
    {
      "file": "facilities_subcommittee_2025-01-15.pdf",
      "meeting_date": "2025-01-15",
      "school_name_as_written": "Quincy, Josiah Elementary",
      "address_as_written": "885 Washington St Boston, MA 02111",
      "building_id": null,
      "speaker_role": "parent",
      "topic": "heating",
      "concern_summary": "Parents report upper-floor classrooms cold all winter while the first floor is overheated.",
      "quote": "the boiler must be broken again"
    }
  ]
}
```

Field rules:
- One record per concern **that names a school**. Skip comments that name no school.
- `school_name_as_written`, `address_as_written`: copied from the minutes (`address_as_written` can be `null`). `building_id`: leave `null`. Python matches it.
- `speaker_role`: one of `parent`, `student`, `teacher`, `staff`, `community member`, `committee member`, `other`. **Never a person's name.**
- `topic`: one of `roof`, `windows_doors`, `heating`, `ventilation`, `cooling`, `plumbing_water`, `accessibility`, `safety_security`, `capacity_enrollment`, `other`.
- `concern_summary`: one plain sentence, no names.
- `quote`: exact words from the minutes, **fewer than 15 words**, or `null`. No names inside the quote.
- Staff-report items (not public comment) may be included with `speaker_role: "staff"`.
