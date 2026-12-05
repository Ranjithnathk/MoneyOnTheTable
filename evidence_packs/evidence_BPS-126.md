# Evidence pack: Quincy, Josiah Upper (Modulars) (BPS-126)

Pack version: `PACK BPS-126 v51cd74`

**Start your draft with this exact line: PACK BPS-126 v51cd74**

Prepared 2026-12-05 for the Grok Bot "SOI Drafter". Hackathon exercise using public and simulated data. Not Boston Public Schools policy or an official condition assessment. Simulated findings are not real conditions.

Use only the facts in the Evidence list below and cite them by ID, like [E2].

## Programs this building qualifies for
- CORE: Core Program

## Eligibility results (rule, result, supporting evidence)
- COMMON_IN_SCHOOL_USE: PASS; evidence [E1]
- COMMON_NOT_IN_MSBA_PIPELINE: PASS (team assumption); evidence [E51]
- COMMON_NOT_CONSOLIDATION: NOT CHECKED (advisory); evidence no evidence
- ARP_NOT_OVERCROWDED: PASS (team assumption); evidence [E7][E9][E11]
- ARP_SUPPORTS_PROGRAM: NOT CHECKED; evidence [E6]
- ARP_ROOF_AGE: PASS; evidence [E13]
- ARP_ROOF_COST: PASS; evidence [E18]
- ARP_ROOF_CONDITION: PASS (team assumption) (advisory); evidence [E14]
- ARP_WINDOWS_AGE: FAIL; evidence [E19]
- ARP_WINDOWS_COST: PASS; evidence [E24]
- ARP_WINDOWS_CONDITION: FAIL (team assumption) (advisory); evidence [E20]
- ARP_HEAT_PUMP_WINDOWS_NEWER: PASS; evidence [E19]
- ARP_HEAT_PUMP_HVAC_BEFORE_2010: PASS; evidence [E2][E3][E25]
- ARP_HEAT_PUMP_NOT_STEAM: FAIL (team assumption); evidence [E33][E48]
- ARP_HEAT_PUMP_COST: PASS; evidence [E30]
- ARP_HEAT_PUMP_PLANT_CONDITION: PASS (team assumption) (advisory); evidence [E26]
- CORE_RENOVATION_SCALE_NEED: PASS (team assumption); evidence [E8]
- CORE_STATUTORY_PRIORITY: PASS (team assumption); evidence [E14][E26][E38][E49][E50]

## Evidence
[E1] Current building use: Occupied - school (SIMULATED, SIMULATED_building_attributes.csv, BUILDING_STATUS_SIM)
[E2] Year built: 1999 (DERIVED, DERIVED_school_buildings.csv, YEAR_BUILT)
[E3] Year of past MSBA renovation: none recorded (DERIVED, DERIVED_school_buildings.csv, MSBA_YEAR_RENOVATED)
[E4] Gross floor area (sq ft): 16,960 (DERIVED, DERIVED_school_buildings.csv, TOTAL_GSF)
[E5] BuildBPS 2015-16 overall building condition: Not Assessed (DERIVED, DERIVED_school_buildings.csv, OVERALL_BUILDING_CONDITION_2015)
[E6] BuildBPS 2015-16: building suitable as a school: not recorded (PUBLIC, PUBLIC_schools_buildbps_2015-16.csv, SMMA_FA_Building_suitability_school)
[E7] Design capacity (students): 90 (SIMULATED, SIMULATED_building_attributes.csv, DESIGN_CAPACITY_SIM)
[E8] Facility condition index (repair / replacement cost; lower is better): 0.448 (SIMULATED, SIMULATED_building_attributes.csv, FCI_SIM)
[E9] Enrollment SY2026 (school-level): 719 (PUBLIC, PUBLIC_enrollment_history.csv, total_cnt)
[E10] Projected enrollment SY2031 (school-level): 673 (SIMULATED, SIMULATED_enrollment_projection.csv, PROJECTED_ENROLLMENT)
[E11] Ratio of SY2026 enrollment to design capacity of 2 buildings sharing DESE code 00350286 (BPS-123, BPS-126): 0.52 (SIMULATED, computed from PUBLIC_enrollment_history.csv and SIMULATED_building_attributes.csv, SY2026 enrollment / capacity)
[E12] Ratio of projected SY2031 enrollment to design capacity of 2 buildings sharing DESE code 00350286 (BPS-123, BPS-126): 0.49 (SIMULATED, computed from SIMULATED_enrollment_projection.csv and SIMULATED_building_attributes.csv, projected SY2031 enrollment / capacity)
[E13] Roof: installed or last replaced: 1999 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E14] Roof: condition (1 Excellent ... 5 Critical): 5 (Critical) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E15] Roof: deficiency: Membrane blistering and open seams (SIMULATED, SIMULATED_building_systems.csv, DEFICIENCY)
[E16] Roof: urgency: Immediate (SIMULATED, SIMULATED_building_systems.csv, URGENCY)
[E17] Roof: repair cost (planning level): $391,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E18] Roof: replacement cost: $391,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E19] Windows & exterior doors: installed or last replaced: 1999 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E20] Windows & exterior doors: condition (1 Excellent ... 5 Critical): 3 (Fair) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E21] Windows & exterior doors: deficiency: Failed seals and air leakage; classrooms drafty (SIMULATED, SIMULATED_building_systems.csv, DEFICIENCY)
[E22] Windows & exterior doors: urgency: Within 5 years (SIMULATED, SIMULATED_building_systems.csv, URGENCY)
[E23] Windows & exterior doors: repair cost (planning level): $466,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E24] Windows & exterior doors: replacement cost: $1,864,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E25] Boiler / heating plant: installed or last replaced: 1999 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E26] Boiler / heating plant: condition (1 Excellent ... 5 Critical): 4 (Poor) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E27] Boiler / heating plant: deficiency: Boiler past service life; frequent lockouts (SIMULATED, SIMULATED_building_systems.csv, DEFICIENCY)
[E28] Boiler / heating plant: urgency: Within 2 years (SIMULATED, SIMULATED_building_systems.csv, URGENCY)
[E29] Boiler / heating plant: repair cost (planning level): $226,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E30] Boiler / heating plant: replacement cost: $376,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E31] Heating distribution (piping, radiators): installed or last replaced: 1999 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E32] Heating distribution (piping, radiators): condition (1 Excellent ... 5 Critical): 3 (Fair) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E33] Heating distribution (piping, radiators): deficiency: Steam traps failing; uneven heat in the boiler room (SIMULATED, SIMULATED_building_systems.csv, DEFICIENCY)
[E34] Heating distribution (piping, radiators): urgency: Within 5 years (SIMULATED, SIMULATED_building_systems.csv, URGENCY)
[E35] Heating distribution (piping, radiators): repair cost (planning level): $125,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E36] Heating distribution (piping, radiators): replacement cost: $499,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E37] Ventilation / air handling: installed or last replaced: 1999 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E38] Ventilation / air handling: condition (1 Excellent ... 5 Critical): 4 (Poor) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E39] Ventilation / air handling: deficiency: Unit ventilators past life; outside-air dampers fixed closed (SIMULATED, SIMULATED_building_systems.csv, DEFICIENCY)
[E40] Ventilation / air handling: urgency: Within 2 years (SIMULATED, SIMULATED_building_systems.csv, URGENCY)
[E41] Ventilation / air handling: repair cost (planning level): $345,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E42] Ventilation / air handling: replacement cost: $575,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E43] Work orders opened since Dec 2021: roof (leaks, drains, skylights): 4 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E44] Work orders opened since Dec 2021: window and door: 3 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E45] Work orders opened since Dec 2021: boiler: 1 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E46] Work orders opened since Dec 2021: heating distribution (radiators, steam traps, no heat): 4 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E47] Work orders opened since Dec 2021: unit ventilator: 3 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E48] Evidence of steam heating distribution: yes: heating_distribution deficiency mentions steam (SIMULATED, computed from SIMULATED_building_systems.csv and SIMULATED_work_orders.csv, DEFICIENCY text + work order DESCRIPTION contains 'steam')
[E49] Life-safety/structural systems rated Critical with Immediate urgency: 1 (roof) (SIMULATED, computed from SIMULATED_building_systems.csv, count of CONDITION_1_TO_5 = 5 and URGENCY = Immediate)
[E50] Roof, window, boiler, heating and ventilation systems rated Poor or Critical: 3 (roof, boiler, ventilation) (SIMULATED, computed from SIMULATED_building_systems.csv, count of CONDITION_1_TO_5 >= 4)
[E51] Active project in the MSBA pipeline (Oct 2026 list): no active MSBA project found (DERIVED, DERIVED_msba_project_list.csv, MSBA_ID, Project_Phase, Project_Type, Project_Scope)
[E52] MSBA Accelerated Repair Program scope: roofs, windows/doors and heat pump conversions in existing school buildings (PUBLIC, rules/PUBLIC_msba_soi_process_roundtable_2025-01.pdf, slide 18)
[E53] MSBA ARP roof age criterion: roof installed in or before 2006 (20 years as of 2026) (PUBLIC, rules/PUBLIC_msba_soi_process_roundtable_2025-01.pdf, slide 11)
[E54] MSBA ARP window age criterion: windows installed in or before 1996 (30 years as of 2026) (PUBLIC, rules/PUBLIC_msba_soi_process_roundtable_2025-01.pdf, slide 11)
[E55] MSBA minimum project budget: projects under $250,000 are not eligible (PUBLIC, rules/PUBLIC_963_cmr_2_msba_regulations.pdf, 963 CMR 2.03(2))
[E56] MSBA Core Program scope: new construction, addition and/or renovation projects (PUBLIC, rules/PUBLIC_msba_statement_of_interest_user_guide.pdf, p.33)
