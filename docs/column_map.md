# Column map

The exact column names we use from each file in `DATA_DIR`, and what they mean. Sources: `DATA_DICTIONARY.md`, `SOURCES.csv`, and the files themselves (checked Dec 5, 2026). Loader functions are in `src/db.py`. Codes (`BUILDING_ID`, DESE codes, `MSBA_ID`) are always read as **strings** so leading zeros are kept.

Labels: **PUBLIC** = real published data · **DERIVED** = built from public sources · **SIMULATED** = synthetic stand-in for internal data. The label comes from the file name prefix.

## Condition scale (confirmed)

`SIMULATED_building_systems.CONDITION_1_TO_5`: **1 = Excellent, 2 = Good, 3 = Fair, 4 = Poor, 5 = Critical. Higher is worse; 5 is the worst.**
Source: DATA_DICTIONARY.md ("1 Excellent, 2 Good, 3 Fair, 4 Poor, 5 Critical"). Checked in the data: every value maps 1-to-1 to `CONDITION_LABEL` with those exact words.

`SIMULATED_building_attributes.FCI_SIM`: repair cost / replacement cost. **Lower is better.**

## Join keys

| Join | Key | Rows that match |
|---|---|---|
| master → attributes, systems, work orders, cost options | `BUILDING_ID` (e.g. `BPS-031`, `BPS-022A`) | 100% for every file |
| master → BuildBPS 2015-16 | `"BPS-" + SMMA_Identifier` (`SMMA_Identifier` is `031`, keep as text) | 141/141 |
| master → FCA reports | `BUILDING_ID` = file name before the first `_` (`BPS-049_consultant_A_2024-10-17.pdf`) | 30/30 |
| master → enrollment history | `DESE_SCHOOL_CODE` = `org_code` (8 digits) | 111/141 for sy=2026; 129/141 any year |
| master → enrollment projection | `DESE_SCHOOL_CODE` = `DESE_SCHOOL_CODE` | 111/141 |
| master → MSBA pipeline | `DESE_SCHOOL_CODE` = last 8 digits of `MSBA_ID` | 44/46 Boston MSBA rows |
| master → capital plans | none. Matched by school name in `location` / `project_title` (Phase 3, rapidfuzz) | — |

`DESE_SCHOOL_CODE` problems:
- **7 buildings have no code.** These are BPS-050, BPS-024, BPS-039, BPS-038, BPS-022B, BPS-022C and BPS-053: closed, in construction, or leased.
- **23 buildings share 11 codes.** Codes are per school, not per building. For example, the Curley Lower and Upper schools share `00350020`, and Gardner Pilot and Dearborn STEM share `00350326`. Enrollment for a code is the whole school's, so it cannot be split by building.
- **30 buildings have a code but no SY2026 enrollment.** All 23 with a code (plus the 7 without one) are non-school use in `BUILDING_STATUS_SIM`: vacant, swing space, admin, or leased. This is consistent: 111 occupied schools match 111 enrollment rows.

---

## DERIVED_school_buildings.csv: master, 141 rows, one per building · DERIVED
Loader: `buildings()`

| Column | Meaning |
|---|---|
| `BUILDING_ID` | Building key, `BPS-` + BuildBPS SMMA id |
| `SCHOOL_NAME_BUILDBPS` | Building/school name as in BuildBPS 2015 (used for name matching) |
| `DESE_SCHOOL_CODE` | 8-digit DESE school code (blank for 7) |
| `DESE_SCHOOL_NAME_SY2026` | Current DESE school name (2nd name for matching) |
| `ADDRESS`, `NEIGHBORHOOD`, `LAT`, `LON` | Location |
| `TYPOLOGY` | Elementary / K-8 / Middle / High / Early Learning / Special |
| `PROPERTY_STATUS_2015` | Owned / Leased / Part Leased / Closed / In Construction (2015 status) |
| `YEAR_BUILT` | Year built (blank for 5 buildings) |
| `MSBA_YEAR_RENOVATED` | Year of a past MSBA renovation (31 buildings) |
| `TOTAL_GSF` | Gross square feet |
| `OVERALL_BUILDING_CONDITION_2015` | BuildBPS 2015 overall rating: Excellent/Good/Fair/Poor (real) |
| `ENROLLMENT_2015`, `ENROLLMENT_SY2026` | Enrollment (SY2026 is the real DESE total; blank for 30 buildings) |
| `LOW_INCOME_PCT_SY2026` | Share of low-income students (0–1) |

The BERDO energy columns are not used.

## SIMULATED_building_attributes.csv: 141 rows · SIMULATED
Loader: `building_attributes()`

| Column | Meaning |
|---|---|
| `BUILDING_ID` | Key |
| `DESIGN_CAPACITY_SIM` | Design capacity (students) |
| `BUILDING_STATUS_SIM` | **Current use.** `Occupied - school` (111), `Administrative/other use` (12), `Vacant` (9), `Swing space` (5), `Leased to partner` (4) |
| `FCI_SIM` | Facility condition index, 0–1, lower is better |
| `YEAR_BUILT_IS_SIMULATED` | True for 5 buildings. Those 5 have a blank `YEAR_BUILT` in the master, so no simulated year is actually provided. |

## SIMULATED_building_systems.csv: 2,538 rows = 141 buildings × 18 systems · SIMULATED
Loader: `building_systems()`. It adds `SYSTEM_KEY`.

| Column | Meaning |
|---|---|
| `BUILDING_ID` | Key |
| `SYSTEM` | One of 18 system names (exact text below) |
| `SYSTEM_GROUP` | Envelope, etc. |
| `INSTALL_OR_LAST_REPLACED` | Year |
| `EXPECTED_LIFE_YRS` | Expected life in years |
| `CONDITION_1_TO_5` | 1 Excellent … 5 Critical (**5 = worst**) |
| `CONDITION_LABEL` | Word for the above |
| `DEFICIENCY` | Short description of the problem (blank if none) |
| `REPAIR_COST_USD` | Planning-level repair cost |
| `REPLACEMENT_COST_USD` | System replacement cost |
| `URGENCY` | `Immediate` / `Within 2 years` / `Within 5 years` / blank |
| `ASSESSED_BY` | `Consultant A (2024)`, `Consultant B (2024)`, `Consultant C (2025)` |
| `CONDITION_BASIS` | How the simulated rating was derived from BuildBPS 2015 |

`SYSTEM` → `SYSTEM_KEY`. Systems relevant to MSBA ARP are in **bold**; the program scope will be confirmed from `rules/` in Phase 2.

| SYSTEM (exact) | key |
|---|---|
| **Roof** | `roof` |
| **Windows & exterior doors** | `windows_doors` |
| **Boiler / heating plant** | `boiler` |
| Heating distribution (piping, radiators) | `heating_distribution` |
| Ventilation / air handling | `ventilation` |
| Cooling | `cooling` |
| Controls / building automation | `controls` |
| Exterior walls & masonry | `exterior_walls` |
| Electrical service & distribution | `electrical` |
| Lighting | `lighting` |
| Fire alarm & life safety | `fire_alarm` |
| Fire sprinklers | `sprinklers` |
| Toilets & plumbing fixtures | `plumbing_fixtures` |
| Plumbing distribution | `plumbing_distribution` |
| Elevator / vertical access | `elevator` |
| Accessibility (entrances, toilets, routes) | `accessibility` |
| Secure entry | `secure_entry` |
| Site paving, play areas & drainage | `site` |

There is no separate "heat pump" system. Heat pump conversion would be judged from `boiler`, and possibly `heating_distribution` and `cooling`. To be decided in Phase 2 from the rules documents.

## SIMULATED_work_orders.csv: 18,969 rows, 2021-12-01 to 2026-11-29 · SIMULATED
Loader: `work_orders()`. It adds `SYSTEM_KEY`.

| Column | Meaning |
|---|---|
| `WORK_ORDER_ID` | Ticket id |
| `BUILDING_ID` | Key |
| `DATE_OPENED`, `DATE_CLOSED` | Dates |
| `TRADE` | HVAC, Plumbing, Electrical, Carpentry, Grounds, Roofing, Life safety, Elevator |
| `PRIORITY` | Low / Normal / High / Emergency |
| `DESCRIPTION` | Templated text, e.g. "Water coming through ceiling in the gym" |
| `STATUS` | Closed / Open / Waiting on parts / Assigned |
| `LABOR_HOURS`, `MATERIAL_COST_USD` | Effort and cost |

**There is no system column.** `SYSTEM_KEY` comes from a **team mapping (assumption)** in `db.WORK_ORDER_SYSTEM_RULES`, based on TRADE + DESCRIPTION:

| key | rule |
|---|---|
| `roof` | TRADE = Roofing (leaks, ceiling water, skylight leaks, roof drains) |
| `windows_doors` | Carpentry: "Window will not close…", "Door hardware broken…" |
| `heating_distribution` | HVAC: radiator, steam trap, "No heat in room", valve stuck, uneven heat |
| `boiler` | HVAC: any other "boiler" text (lockout, down, flame failure) |
| `ventilation` | HVAC: "Unit ventilator…" |
| `controls` | HVAC: "Thermostat…" |
| `other` | everything else (plumbing, electrical, elevator, grounds, life safety, ceiling tiles) |

Result: 9,544 of 18,969 tickets map to a system. Every HVAC, Roofing and window/door ticket is mapped.

## DERIVED_msba_project_list.csv: 394 statewide rows; 46 Boston · DERIVED (from MSBA PDF, Oct 2026)
Loader: `msba_projects(boston_only=True)`. It adds `DESE_SCHOOL_CODE_FROM_MSBA_ID` and `SCOPE_LIST`.

| Column | Meaning |
|---|---|
| `SOI` | Year the Statement of Interest was invited (= first 4 digits of `MSBA_ID`) |
| `MSBA_ID` | 12 digits = **SOI year (4) + DESE school code (8)**. Checked on all 394 rows. |
| `DISTRICT_AND_SCHOOL_AS_PRINTED` | District and school in one string. **Often scrambled** by the PDF conversion, e.g. "Albert D Holland Technology Boston School of" or "O'Donnell Elementary Boston School". |
| `DESE_DISTRICT_CODE_FROM_MSBA_ID` | District code; **Boston = `00350000`** (46 rows; only 37 rows start with "Boston" in the text) |
| `Project_Phase` | Eligibility Period, OPM/Designer Selection, Feasibility Study, Schematic Design, Design Development, Approved Project Vote Pending, Construction, Building Complete, Closeout, Final Audit Approved |
| `Project_Type` | `Accelerated Repair` or `Core Program` |
| `Project_Scope` | Roof / Windows / Doors / Boiler / Heat Pump / New Construction / Addition / Renovation. Can be comma-separated (e.g. "Heat Pump, Roof"); blank for early-phase Core projects. |

How we match Boston rows to buildings: use the last 8 digits of `MSBA_ID` against `DESE_SCHOOL_CODE`. This is exact for 44 of the 46 rows. Fuzzy name matching is the fallback.
- Unmatched: `201600350268` Dever Elementary (2016, Closeout) and `202400350328` Kenny Elementary (2024, Design Development). The master's Kenny building (BPS-037) uses code `00350167`, which it shares with UP Academy Holland. So Kenny needs a name match.
- Shared codes match several buildings. For example, Gardner `00350326` → BPS-064 Gardner and BPS-074 Dearborn STEM; Murphy `00350240` → BPS-001 Murphy and BPS-051 UP Academy Boston. These need a name check.
- Some codes match a building whose name has since changed, e.g. "Ruth Batson Academy" → BPS-068 McCormack and "John Marshall" → BPS-077 UP Academy Dorchester.

## PUBLIC_capital_plan_fy27.csv: 361 rows; 51 BPS rows / 39 BPS projects · PUBLIC
Loader: `capital_plan(27)`. The same loader serves FY24–26 with common column names.

| Common name | FY25/26/27 column | FY24 column | Meaning |
|---|---|---|---|
| `department` | `department` | `Department` | **Filter: `== "Boston Public Schools"`** |
| `project_number` | `project_number` | `Project_Number` | Project id (e.g. CPS25399). Repeats across rows. |
| `location` | `location` | `Location` | School/site name. Blank for district-wide projects. |
| `project_title` | `project_title` | `Project_Title__` | Title, often contains school name + scope |
| `project_description` | `project_description` | `Project_Description` | Scope text (roof, windows, HVAC…) |
| `status` | `publish_status` | `Status` | In Design / In Construction / Annual Program / To Be Scheduled / … |
| `total_budget` | `total_budget` | `Total_Budget` | **Total project budget in the FY27–31 plan (not an FY27-only amount)** |
| `sub_category` | `sub_category` | `Sub_Category` | e.g. `MSBA SOGR`, `MSBA Core`, `Capital Maintenance`, `Renovations & Reconfigurations`, `Studies & Planning` |
| `expended` | `expended` | `Expended` | Spent to date |

Not used: `cabinet` (all BPS rows are "Education"), `facility_id` (empty), and the coordinate and duplicate columns.

Important:
- **Multi-school projects repeat the full budget on each row.** Example: CPS25233 "Door Alarms Upgrades at 6 Schools" appears 6 times, each with $1,200,000. Summed by row, BPS = $659,927,256. Summed once per project, it is $579,188,087. `SIMULATED_district_context.json` → `real_anchor.bps_total_budget_usd` = 659,927,256, which is the row sum, so it double-counts.
- **Already-MSBA projects are labeled.** `sub_category` = `MSBA SOGR` / `MSBA Core`, and many titles start with "ARP 2024:" / "ARP 2025:". These match the MSBA pipeline rows, e.g. Adams, Everett, Murphy, Kenny, O'Donnell, Lyndon, Gardner, Orchard Gardens, Mildred Ave, Muniz, Madison Park, Ruth Batson, and Shaw/Taylor.
- 16 of the 51 BPS rows have no `location`. These are district-wide items such as "Roof Repairs at Various Schools" or "BPS: MSBA ARP Reserve".

## capital_plan_history/PUBLIC_capital_plan_fy24/25/26.csv · PUBLIC
Same loader and columns as above. BPS rows: FY24 152 rows / 54 projects; FY25 81 / 72; FY26 73 / 47.

## PUBLIC_enrollment_history.csv: Boston, SY1992–2026 · PUBLIC
Loader: `enrollment_history()`

| Column | Meaning |
|---|---|
| `sy` | School year; 2026 = 2025-26 |
| `org_code` | 8-digit DESE code (joins to `DESE_SCHOOL_CODE`) |
| `org_name`, `org_type` | Name; `School` or `District` |
| `total_cnt` | Total enrollment |
| `li_pct` | Low-income share |

Checked: `ENROLLMENT_SY2026` in the master equals `total_cnt` for sy=2026 on every matched row.

## SIMULATED_enrollment_projection.csv: SY2027–2036 · SIMULATED
Loader: `enrollment_projection()`. It **sums across `GRADE_BAND`** to give one row per school per year, because some schools have 2–3 bands (PK_5, G6_8, G9_12).

| Column | Meaning |
|---|---|
| `DESE_SCHOOL_CODE` | Key |
| `SCHOOL_YEAR` | 2027 … 2036 |
| `PROJECTED_ENROLLMENT` | Projected students (sum of bands) |
| `ACTUAL_SY2026` | Actual SY2026 (sum of bands) |
| `GRADE_BAND` | PK_5 / G6_8 / G9_12 (joined into `GRADE_BANDS`) |
| `METHOD` | "Damped linear trend of real SY2019-2026 enrollment" |

## SIMULATED_cost_options.csv: 564 rows = 141 × 4 options · SIMULATED
Loader: `cost_options()`

| Column | Meaning |
|---|---|
| `BUILDING_ID` | Key |
| `OPTION` | `Repair: Poor/Critical systems only` (ARP), `Renovate in place`, `Addition / renovation`, `Replace (new building)` (Core) |
| `COST_LOW_USD`, `COST_HIGH_USD` | Cost range |
| `DURATION_YEARS_LOW/HIGH` | Duration range |
| `MSBA_PATH` | `Accelerated Repair Program (roof, windows, boilers)` or `Core Program` |
| `COST_BASIS` | "Assumed 2026 $/sf ranges for the exercise; not BPS or MSBA estimates" |

The ARP option is one combined range for all Poor/Critical systems, not one per system.

## SIMULATED_district_context.json · SIMULATED
Loader: `district_context()`

| Key | Meaning |
|---|---|
| `msba_assumptions_sim.reimbursement_rate_assumed` | **0.55, a single value, not a range** |
| `msba_assumptions_sim.note` | Real rates are set per district by formula (963 CMR 2.00) |
| `msba_assumptions_sim.next_soi_deadline_sim` | 2027-04-09 |
| `real_anchor` | 51 BPS projects, $659,927,256 (row sum, see above) |
| `new_capital_capacity_usd_per_year_sim`, `total_new_capacity_5yr_usd_sim` | $180M/yr, $900M/5 yr |
| `school_committee_priorities_sim` | 5 priority statements |

## PUBLIC_schools_buildbps_2015-16.csv: 141 rows · PUBLIC · **cp1252 encoding (not UTF-8)**
Loader: `buildbps_2015()`. It adds `BUILDING_ID`.

| Column | Meaning |
|---|---|
| `SMMA_Identifier` | `031` → `BPS-031` |
| `BPS_School_Name` | Name |
| `SMMA_FA_Roof_Membrane`, `SMMA_FA_Windows`, `SMMA_FA_Boilers`, `SMMA_FA_Heating_Distribution_Systems`, `SMMA_FA_Ventilation_Distribution_Systems` | Real 2015 ratings: Adequate / Minor / Moderate / Replace / Not Present |
| `SMMA_FA_Overall_Building_Condition` | Good / Fair / Poor |
| `SMMA_FA_Building_suitability_school` | Yes / No |
| `SMMA_FA_Visit_Date` | 2016 visit date |

Do not use `BPS_Principal`. It is a person's name.

## Documents (read in Phase 5)
Listed by `doc_files()`.
- `docs/SIMULATED_fca_reports/`: 30 PDFs, `<BUILDING_ID>_consultant_<A|B|C>_<date>.pdf`. All 30 IDs are in the master.
- `docs/SIMULATED_meeting_minutes/`: 12 PDFs, `facilities_subcommittee_<date>.pdf`, Jan 2025 – Nov 2026.
- `rules/`: 4 PDFs (963 CMR 2.00, SOI User Guide, Module 3 Feasibility, SOI roundtable Jan 2025) + `DERIVED_msba_process_notes.md`.

## Not in the folder, or not used
- These are in `SOURCES.csv` / `DATA_DICTIONARY.md` but not on disk: `docs/PUBLIC_*.pdf` (BuildBPS data key, MSBA overview and pipeline charts, BPS Long-Term Facilities Plan), `context/`, `statewide/`, `energy_berdo/`.
- These exist only as sqlite tables: `public_berdo_schools_2017–2023`, `public_energy_monthly_bps`, `public_schools_directory`. They are not used.
- DATA_DICTIONARY lists BuildBPS as 145 rows; the file has 141.

## Assumptions made in Phase 1
1. The work order → system mapping is a team assumption (table above).
2. Enrollment projections are summed across grade bands per school.
3. A shared DESE code gives the same school-level enrollment to every building on that code.
4. The MSBA pipeline match uses the code in `MSBA_ID` first, then a name match.
