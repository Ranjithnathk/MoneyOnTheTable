# Evidence pack: Blackstone, William Elementary (BPS-079)

Pack version: `PACK BPS-079 vfbce09`

**Start your draft with this exact line: PACK BPS-079 vfbce09**

Prepared 2026-12-05 for the Grok Bot "SOI Drafter". Hackathon exercise using public and simulated data. Not Boston Public Schools policy or an official condition assessment. Simulated findings are not real conditions.

Use only the facts in the Evidence list below and cite them by ID, like [E2].

## Programs this building qualifies for
- ARP_ROOF: Accelerated Repair Program: roof
- ARP_HEAT_PUMP: Accelerated Repair Program: heat pump conversion

## Eligibility results (rule, result, supporting evidence)
- COMMON_IN_SCHOOL_USE: PASS; evidence [E1]
- COMMON_NOT_IN_MSBA_PIPELINE: PASS (team assumption); evidence [E43]
- COMMON_NOT_CONSOLIDATION: NOT CHECKED (advisory); evidence no evidence
- ARP_NOT_OVERCROWDED: PASS (team assumption); evidence [E7][E9][E11]
- ARP_SUPPORTS_PROGRAM: PASS; evidence [E6]
- ARP_ROOF_AGE: PASS; evidence [E13]
- ARP_ROOF_COST: PASS; evidence [E16]
- ARP_ROOF_CONDITION: FAIL (team assumption) (advisory); evidence [E14]
- ARP_WINDOWS_AGE: FAIL; evidence [E17]
- ARP_WINDOWS_COST: PASS; evidence [E20]
- ARP_WINDOWS_CONDITION: FAIL (team assumption) (advisory); evidence [E18]
- ARP_HEAT_PUMP_WINDOWS_NEWER: PASS; evidence [E17]
- ARP_HEAT_PUMP_HVAC_BEFORE_2010: PASS; evidence [E2][E3][E21]
- ARP_HEAT_PUMP_NOT_STEAM: PASS (team assumption); evidence [E40]
- ARP_HEAT_PUMP_COST: PASS; evidence [E26]
- ARP_HEAT_PUMP_PLANT_CONDITION: FAIL (team assumption) (advisory); evidence [E22]
- CORE_RENOVATION_SCALE_NEED: FAIL (team assumption); evidence [E8]
- CORE_STATUTORY_PRIORITY: FAIL (team assumption); evidence [E5][E7][E9][E10][E11][E12][E41][E42]

## Evidence
[E1] Current building use: Occupied - school (SIMULATED, SIMULATED_building_attributes.csv, BUILDING_STATUS_SIM)
[E2] Year built: 1975 (DERIVED, DERIVED_school_buildings.csv, YEAR_BUILT)
[E3] Year of past MSBA renovation: none recorded (DERIVED, DERIVED_school_buildings.csv, MSBA_YEAR_RENOVATED)
[E4] Gross floor area (sq ft): 194,260 (DERIVED, DERIVED_school_buildings.csv, TOTAL_GSF)
[E5] BuildBPS 2015-16 overall building condition: Good (DERIVED, DERIVED_school_buildings.csv, OVERALL_BUILDING_CONDITION_2015)
[E6] BuildBPS 2015-16: building suitable as a school: Yes (PUBLIC, PUBLIC_schools_buildbps_2015-16.csv, SMMA_FA_Building_suitability_school)
[E7] Design capacity (students): 1380 (SIMULATED, SIMULATED_building_attributes.csv, DESIGN_CAPACITY_SIM)
[E8] Facility condition index (repair / replacement cost; lower is better): 0.080 (SIMULATED, SIMULATED_building_attributes.csv, FCI_SIM)
[E9] Enrollment SY2026 (school-level): 572 (PUBLIC, PUBLIC_enrollment_history.csv, total_cnt)
[E10] Projected enrollment SY2031 (school-level): 562 (SIMULATED, SIMULATED_enrollment_projection.csv, PROJECTED_ENROLLMENT)
[E11] Ratio of SY2026 enrollment to design capacity: 0.41 (SIMULATED, computed from PUBLIC_enrollment_history.csv and SIMULATED_building_attributes.csv, SY2026 enrollment / capacity)
[E12] Ratio of projected SY2031 enrollment to design capacity: 0.41 (SIMULATED, computed from SIMULATED_enrollment_projection.csv and SIMULATED_building_attributes.csv, projected SY2031 enrollment / capacity)
[E13] Roof: installed or last replaced: 2000 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E14] Roof: condition (1 Excellent ... 5 Critical): 2 (Good) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E15] Roof: repair cost (planning level): $205,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E16] Roof: replacement cost: $4,106,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E17] Windows & exterior doors: installed or last replaced: 2011 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E18] Windows & exterior doors: condition (1 Excellent ... 5 Critical): 2 (Good) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E19] Windows & exterior doors: repair cost (planning level): $849,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E20] Windows & exterior doors: replacement cost: $16,979,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E21] Boiler / heating plant: installed or last replaced: 2009 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E22] Boiler / heating plant: condition (1 Excellent ... 5 Critical): 3 (Fair) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E23] Boiler / heating plant: deficiency: Burner controls obsolete; parts no longer available (SIMULATED, SIMULATED_building_systems.csv, DEFICIENCY)
[E24] Boiler / heating plant: urgency: Within 5 years (SIMULATED, SIMULATED_building_systems.csv, URGENCY)
[E25] Boiler / heating plant: repair cost (planning level): $963,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E26] Boiler / heating plant: replacement cost: $3,853,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E27] Heating distribution (piping, radiators): installed or last replaced: 1975 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E28] Heating distribution (piping, radiators): condition (1 Excellent ... 5 Critical): 2 (Good) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E29] Heating distribution (piping, radiators): repair cost (planning level): $261,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E30] Heating distribution (piping, radiators): replacement cost: $5,220,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E31] Ventilation / air handling: installed or last replaced: 2000 (SIMULATED, SIMULATED_building_systems.csv, INSTALL_OR_LAST_REPLACED)
[E32] Ventilation / air handling: condition (1 Excellent ... 5 Critical): 2 (Good) (SIMULATED, SIMULATED_building_systems.csv, CONDITION_1_TO_5)
[E33] Ventilation / air handling: repair cost (planning level): $336,000 (SIMULATED, SIMULATED_building_systems.csv, REPAIR_COST_USD)
[E34] Ventilation / air handling: replacement cost: $6,718,000 (SIMULATED, SIMULATED_building_systems.csv, REPLACEMENT_COST_USD)
[E35] Work orders opened since Dec 2021: roof (leaks, drains, skylights): 14 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E36] Work orders opened since Dec 2021: window and door: 26 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E37] Work orders opened since Dec 2021: boiler: 16 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E38] Work orders opened since Dec 2021: heating distribution (radiators, steam traps, no heat): 55 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E39] Work orders opened since Dec 2021: unit ventilator: 17 (SIMULATED, SIMULATED_work_orders.csv, TRADE + DESCRIPTION (team mapping to system))
[E40] Evidence of steam heating distribution: none found (SIMULATED, computed from SIMULATED_building_systems.csv and SIMULATED_work_orders.csv, DEFICIENCY text + work order DESCRIPTION contains 'steam')
[E41] Life-safety/structural systems rated Critical with Immediate urgency: 0 (SIMULATED, computed from SIMULATED_building_systems.csv, count of CONDITION_1_TO_5 = 5 and URGENCY = Immediate)
[E42] Roof, window, boiler, heating and ventilation systems rated Poor or Critical: 0 (SIMULATED, computed from SIMULATED_building_systems.csv, count of CONDITION_1_TO_5 >= 4)
[E43] Active project in the MSBA pipeline (Oct 2026 list): no active MSBA project found (DERIVED, DERIVED_msba_project_list.csv, MSBA_ID, Project_Phase, Project_Type, Project_Scope)
[E44] FY27-31 City capital plan project CPS24887: Blackstone School Renovation: Study and design of major renovations to the Blackstone School. Total budget $500,000; status To Be Scheduled (PUBLIC, PUBLIC_capital_plan_fy27.csv, project_title, project_description, total_budget, publish_status)
[E45] FY27-31 City capital plan project CPS25233: Door Alarms Upgrades at 6 Schools: Safety and security upgrades to the door alarms at the Charlestown High School, Curley, Blackstone, Condon, Higginson-Lewis, and Harvard Kent Schools. Total budget $1,200,000; status In Design; 6 schools share the project (PUBLIC, PUBLIC_capital_plan_fy27.csv, project_title, project_description, total_budget, publish_status)
[E46] MSBA Accelerated Repair Program scope: roofs, windows/doors and heat pump conversions in existing school buildings (PUBLIC, rules/PUBLIC_msba_soi_process_roundtable_2025-01.pdf, slide 18)
[E47] MSBA ARP roof age criterion: roof installed in or before 2006 (20 years as of 2026) (PUBLIC, rules/PUBLIC_msba_soi_process_roundtable_2025-01.pdf, slide 11)
[E48] MSBA ARP window age criterion: windows installed in or before 1996 (30 years as of 2026) (PUBLIC, rules/PUBLIC_msba_soi_process_roundtable_2025-01.pdf, slide 11)
[E49] MSBA minimum project budget: projects under $250,000 are not eligible (PUBLIC, rules/PUBLIC_963_cmr_2_msba_regulations.pdf, 963 CMR 2.03(2))
[E50] MSBA Core Program scope: new construction, addition and/or renovation projects (PUBLIC, rules/PUBLIC_msba_statement_of_interest_user_guide.pdf, p.33)
