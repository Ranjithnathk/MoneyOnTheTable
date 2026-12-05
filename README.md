# Money on the Table

**Team Hustlers · Grok Bot Hackathon: Massachusetts Infrastructure · Schools track · Dec 5, 2026**

> Hackathon exercise using public and simulated data. Not Boston Public Schools policy or an official condition assessment. Simulated findings are not real conditions.

## The problem

The Massachusetts School Building Authority (MSBA) co-funds school roofs, windows/doors, heat pump conversions (Accelerated Repair Program) and major renovations (Core Program). Boston's FY27–31 capital plan has school repair projects that the city plans to pay for alone. Some of them look eligible for state co-funding, and the school is not already in the MSBA pipeline. That is state money left on the table. This app finds those projects, shows the evidence for each building, and helps staff turn that evidence into a reviewed Statement of Interest (SOI) for MSBA.

## How it works

1. **Screen.** Every one of 141 BPS buildings is checked against MSBA program rules in [config/rules.yaml](config/rules.yaml). Each rule cites a page in `rules/` or is marked as a team assumption.
2. **Match.** FY27 BPS capital projects are matched to buildings by name. Matches with confidence ≥ 85 can count toward the headline; 60–84 go to a verify list. Each project's scope (roof, windows, heat pump, renovation, …) is classified, and the projects that fit a program the building passes, outside the MSBA pipeline, become **Money on the Table**. The estimated state share is always a **low–high range, an estimate from simulated assumptions**.
3. **Evidence → SOI.** Each building gets an evidence pack: numbered facts `[E1]…`, each with its file, column and label. Our Grok Bot drafts the SOI from that pack outside the app. Staff paste the draft back in, and a plain-Python validator blocks any sentence with no evidence tag, an unknown tag, or a number that is not in the pack.
4. **Review.** A named reviewer approves, edits or rejects. Every action is logged in `cache/audit_log.csv`. Approved drafts export as a list for City Council.

## How Grok is used: code decides, Grok writes

The app makes **no Grok API calls**. Eligibility, matching, dollar estimates, the validator and the audit log are plain Python. Grok output never decides eligibility or produces a dollar figure.

Our Grok Bot does three reading and writing jobs outside the app. A teammate brings the results back in:

| Grok Bot | Input | Output back into the app |
|---|---|---|
| **SOI Drafter** | `exports/evidence_<BUILDING_ID>.md` + instructions in [config/soi_prompt.md](config/soi_prompt.md) | Pasted into Building detail → Statement of Interest, then validated |
| **FCA Reader** | 30 consultant reports in 3 rating scales | `cache/fca_normalized.json`: Python validates it and flags conflicts of 2+ points with our systems data |
| **Minutes Reader** | 12 Facilities Subcommittee minutes | `cache/concerns.json`: Python matches schools, checks quotes against the source and the 15-word limit, and rejects names |

Exact JSON formats are in [BUILD_PLAN.md](BUILD_PLAN.md), Appendix C. Facts from these files show as **SIMULATED · extracted by Grok Bot**.

## Setup (Windows)

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env          # set DATA_DIR to the data folder
python -m scripts.precompute    # builds cache/ (re-run after changing rules or adding Grok Bot files)
streamlit run app.py
```

After `precompute`, the app runs offline: it reads only `cache/` and `config/`.

Useful checks:

```
python -m src.db                    # data join report
python -m src.rules BPS-055         # one building's eligibility + evidence
python -m src.pipeline              # MSBA pipeline matches
python -m scripts.check_phase5      # Grok Bot file validators (uses tests/fixtures)
python -m scripts.check_phase6      # evidence pack, SOI validator, approval
```

## Data labels

| Label | Meaning |
|---|---|
| **PUBLIC** | Real published data, as published (DESE enrollment, BuildBPS 2015-16, City capital plans, MSBA rules) |
| **DERIVED** | Built from public sources (joined, parsed, summarized) |
| **SIMULATED** | Synthetic stand-in for internal data (system conditions, costs, work orders, FCA reports, minutes) |
| **EXTERNAL** | A web source the team added and dated |

The label comes from the file name prefix. Column meanings are in [docs/column_map.md](docs/column_map.md).

## Main assumptions (all in `config/rules.yaml`, shown in the app)

- MSBA reimbursement rate 0.55 (from `SIMULATED_district_context.json`). The low end counts only the eligible system's simulated replacement cost; the high end counts the whole allocated plan amount.
- A project at several schools is split evenly across them. The plan repeats the full budget on each row.
- A building is "in the MSBA pipeline" only while an MSBA project there is not complete.
- "Overcrowded" means enrollment above simulated design capacity. Heat pump eligibility assumes no steam distribution unless the data mentions steam.
- Core Program thresholds (FCI ≥ 0.30, statutory-priority indicators) and priority score weights are team assumptions.

## Repo layout

```
app.py                Streamlit app (4 sections)
config/rules.yaml     rules, sources, thresholds, assumptions
config/soi_prompt.md  SOI Drafter instructions
docs/column_map.md    real column names per file
src/                  db, rules, evidence, pipeline, capital_plan (incl. slippage), money,
                      docs_index, fca_normalize, concerns, validator, soi, audit
scripts/              precompute, phase checks
tests/fixtures/       hand-written test files (not Grok Bot output)
cache/, exports/      generated, not committed (except the 2 Grok Bot input files)
```
