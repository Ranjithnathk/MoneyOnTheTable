# Evidence pack: Brighton High (BPS-060)

Pack version: `PACK BPS-060 v0e5194`

**Start your draft with this exact line: PACK BPS-060 v0e5194**

Prepared 2026-12-05 for the Grok Bot "SOI Drafter". Hackathon exercise using public and simulated data. Not Boston Public Schools policy or an official condition assessment. Simulated findings are not real conditions.

Use only the facts in the Evidence list below and cite them by ID, like [E2].

## Programs this building qualifies for
- ARP_ROOF: Accelerated Repair Program: roof

## Eligibility results (rule, result, supporting evidence)
- COMMON_IN_SCHOOL_USE: PASS; evidence [E1]
- COMMON_NOT_IN_MSBA_PIPELINE: PASS (team assumption); evidence [E47]
- COMMON_NOT_CONSOLIDATION: NOT CHECKED (advisory); evidence no evidence
- ARP_NOT_OVERCROWDED: PASS (team assumption); evidence [E7][E9][E11]
- ARP_SUPPORTS_PROGRAM: PASS; evidence [E6]
- ARP_ROOF_AGE: PASS; evidence [E13]
- ARP_ROOF_COST: PASS; evidence [E16]
- ARP_ROOF_CONDITION: FAIL (team assumption) (advisory); evidence [E14]
- ARP_WINDOWS_AGE: FAIL; evidence [E17]
- ARP_WINDOWS_COST: PASS; evidence [E22]
- ARP_WINDOWS_CONDITION: FAIL (team assumption) (advisory); evidence [E18]
- ARP_HEAT_PUMP_WINDOWS_NEWER: PASS; evidence [E17]
- ARP_HEAT_PUMP_HVAC_BEFORE_2010: PASS; evidence [E2][E3][E23]
- ARP_HEAT_PUMP_NOT_STEAM: FAIL (team assumption); evidence [E29][E44]
- ARP_HEAT_PUMP_COST: PASS; evidence [E26]
- ARP_HEAT_PUMP_PLANT_CONDITION: FAIL (team assumption) (advisory); evidence [E24]
- CORE_RENOVATION_SCALE_NEED: FAIL (team assumption); evidence [E8]
- CORE_STATUTORY_PRIORITY: FAIL (team assumption); evidence [E5][E7][E9][E10][E11][E12][E45][E46]

## Evidence
[E1] Current building use: Occupied - school (SIMULATED, SIMULATED_building_attributes.csv, BUILDING_STATUS_SIM)
[E2] Year built: 1930 (DERIVED, DERIVED_school_buildings.csv, YEAR_BUILT)
[E3] Year of past MSBA renovation: 1997 (DERIVED, DERIVED_school_buildings.csv, MSBA_YEAR_RENOVATED)
[E4] Gross floor area (sq ft): 216,213 (DERIVED, DERIVED_school_buildings.csv, TOTAL_GSF)
[E5] BuildBPS 2015-16 overall building condition: Fair (DERIVED, DERIVED_school_buildings.csv, OVERALL_BUILDING_CONDITION_2015)
[E6] BuildBPS 2015-16: building suitable as a school: Yes (PUBLIC, PUBLIC_schools_buildbps_2015-16.csv, SMMA_FA_Building_suitability_school)
[E7] Design capacity (students): 1240 (SIMULATED, SIMULATED_building_attributes.csv, DESIGN_CAPACITY_SIM)
[E8] Facility condition index (repair / replacement cost; lower is better): 0.201 (SIMULATED, SIMULATED_building_attributes.csv, FCI_SIM)
[E9] Enrollment SY2026 (school-level): 609 (PUBLIC, PUBLIC_enrollment_history.csv, total_cnt)
[E10] Projected enrollment SY2031 (school-level): 625 (SIMULATED, SIMULATED_enrollment_projection.csv, PROJECTED_ENROLLMENT)
[E11] Ratio of SY2026 enrollment to design capacity: 0.49 (SIMULATED, computed from PUBLIC_enrollment_history.csv and SIMULATED_building_attributes.csv, SY2026 enrollment / capacity)
[E12] Ratio of projected SY2031 enrollment to design capacity: 0.50 (SIMULATED, computed from SIMULATED_enrollment_projection.csv and SIMULATED_building_attributes.csv, projected SY2031 enrollment / capacity)
[E13] Roof: installed or last replaced: 2001 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E14] Roof: condition (1 Excellent ... 5 Critical): 2 (Good) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E15] Roof: repair cost (planning level): $186,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E16] Roof: replacement cost: $3,718,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E17] Windows & exterior doors: installed or last replaced: 2000 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E18] Windows & exterior doors: condition (1 Excellent ... 5 Critical): 3 (Fair) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E19] Windows & exterior doors: deficiency: Single-glazed steel windows; several inoperable (SIMULATED, SIMULATED_building_systems.csv, DEFICIENCY)
[E20] Windows & exterior doors: urgency: Within 5 years (SIMULATED, SIMULATED_building_systems.csv, URGENCY)
[E21] Windows & exterior doors: repair cost (planning level): $4,640,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E22] Windows & exterior doors: replacement cost: $18,561,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E23] Boiler / heating plant: installed or last replaced: 1992 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E24] Boiler / heating plant: condition (1 Excellent ... 5 Critical): 2 (Good) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E25] Boiler / heating plant: repair cost (planning level): $218,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E26] Boiler / heating plant: replacement cost: $4,363,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E27] Heating distribution (piping, radiators): installed or last replaced: 1973 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E28] Heating distribution (piping, radiators): condition (1 Excellent ... 5 Critical): 3 (Fair) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E29] Heating distribution (piping, radiators): deficiency: Steam traps failing; uneven heat in the cafeteria (SIMULATED, SIMULATED_building_systems.csv, DEFICIENCY)
[E30] Heating distribution (piping, radiators): urgency: Within 5 years (SIMULATED, SIMULATED_building_systems.csv, URGENCY)
[E31] Heating distribution (piping, radiators): repair cost (planning level): $1,748,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E32] Heating distribution (piping, radiators): replacement cost: $6,994,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E33] Ventilation / air handling: installed or last replaced: 2004 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E34] Ventilation / air handling: condition (1 Excellent ... 5 Critical): 3 (Fair) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E35] Ventilation / air handling: deficiency: No mechanical ventilation in classrooms; relies on windows (SIMULATED, SIMULATED_building_systems.csv, DEFICIENCY)
[E36] Ventilation / air handling: urgency: Within 5 years (SIMULATED, SIMULATED_building_systems.csv, URGENCY)
[E37] Ventilation / air handling: repair cost (planning level): $2,414,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E38] Ventilation / air handling: replacement cost: $9,654,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E39] Work orders opened since Dec 2021: roof (leaks, drains, skylights): 22 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E40] Work orders opened since Dec 2021: window and door: 35 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E41] Work orders opened since Dec 2021: boiler: 18 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E42] Work orders opened since Dec 2021: heating distribution (radiators, steam traps, no heat): 68 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E43] Work orders opened since Dec 2021: unit ventilator: 31 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E44] Evidence of steam heating distribution: yes: heating_distribution deficiency mentions steam (SIMULATED, computed from SIMULATED_building_systems.csv and SIMULATED_work_orders.csv, DEFICIENCY text + work order DESCRIPTION contains 'steam')
[E45] Life-safety/structural systems rated Critical with Immediate urgency: 0 (SIMULATED, computed from SIMULATED_building_systems.csv, count of CONDITION_1_TO_5 = 5 and URGENCY = Immediate)
[E46] Roof, window, boiler, heating and ventilation systems rated Poor or Critical: 0 (SIMULATED, computed from SIMULATED_building_systems.csv, count of CONDITION_1_TO_5 >= 4)
[E47] Active project in the MSBA pipeline (Oct 2026 list): no active MSBA project found (DERIVED, DERIVED_msba_project_list.csv, MSBA_ID, Project_Phase, Project_Type, Project_Scope)
[E48] FY27-31 City capital plan project CPS25260: HVAC Repairs at Various Schools: HVAC repairs and upgrades at Bates, Lee Pilot Academy, Kenny, and Brighton High School. Future schools may include Lee K-8, Curley, English High School, and Josiah Quincy Elementary School. Total budget $10,000,000; status Annual Program; 4 schools share the project (PUBLIC, PUBLIC_capital_plan_fy27.csv, project_title, project_description, total_budget, publish_status)
[E49] FY27-31 City capital plan project CPS25367: Brighton High School: Renovations and upgrades to accommodate increased student enrollment from closure and reconfiguration of other neighborhood schools. Upgrades may include auditorium, bathroom, HVAC, and roof replacement. Total budget $10,000,000; status In Design (PUBLIC, PUBLIC_capital_plan_fy27.csv, project_title, project_description, total_budget, publish_status)
[E50] MSBA Accelerated Repair Program scope: roofs, windows/doors and heat pump conversions in existing school buildings (PUBLIC, rules/PUBLIC_msba_soi_process_roundtable_2025-01.pdf, slide 18)
[E51] MSBA ARP roof age criterion: roof installed in or before 2006 (20 years as of 2026) (PUBLIC, rules/PUBLIC_msba_soi_process_roundtable_2025-01.pdf, slide 11)
[E52] MSBA ARP window age criterion: windows installed in or before 1996 (30 years as of 2026) (PUBLIC, rules/PUBLIC_msba_soi_process_roundtable_2025-01.pdf, slide 11)
[E53] MSBA minimum project budget: projects under $250,000 are not eligible (PUBLIC, rules/PUBLIC_963_cmr_2_msba_regulations.pdf, 963 CMR 2.03(2))
[E54] MSBA Core Program scope: new construction, addition and/or renovation projects (PUBLIC, rules/PUBLIC_msba_statement_of_interest_user_guide.pdf, p.33)
