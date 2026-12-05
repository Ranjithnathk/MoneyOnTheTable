"""Estimated state-share low-high range, from simulated assumptions (Phase 3).

Plain Python. Method and rates are in config/rules.yaml -> money:
  low  = rate_low  x min(allocated plan amount, SIMULATED replacement cost of the eligible systems)
  high = rate_high x allocated plan amount
CORE scope has no system cap: low = rate_low x amount.
No usable plan amount -> SIMULATED_cost_options.csv range (ARP option / 'Renovate in place').
Always labeled "estimate from simulated assumptions".
"""
from __future__ import annotations

import math

from src.db import building_systems, cost_options
from src.rules import load_rules

# Which system replacement cost caps the low end, per program.
PROGRAM_SYSTEMS = {"ARP_ROOF": ["roof"], "ARP_WINDOWS_DOORS": ["windows_doors"], "ARP_HEAT_PUMP": ["boiler"]}
COST_OPTION_FOR = {"ARP": "Repair: Poor/Critical systems only", "CORE": "Renovate in place"}


def money_cfg() -> dict:
    return load_rules()["money"]


def _system_cost(building_id: str, programs: list[str]) -> float | None:
    s = building_systems()
    s = s[s["BUILDING_ID"] == building_id].set_index("SYSTEM_KEY")
    keys = [k for p in programs for k in PROGRAM_SYSTEMS.get(p, [])]
    vals = [s.loc[k, "REPLACEMENT_COST_USD"] for k in keys if k in s.index]
    return float(sum(vals)) if vals else None


def state_share(building_id: str, programs: list[str], amount: float | None) -> dict:
    """Low-high state share for one project at one building, for the programs that fit and pass."""
    m = money_cfg()
    lo_r, hi_r = m["reimbursement_rate_low"], m["reimbursement_rate_high"]
    core_only = all(p == "CORE" for p in programs)
    if amount is not None and not (isinstance(amount, float) and math.isnan(amount)) and amount > 0:
        cap = None if core_only else _system_cost(building_id, [p for p in programs if p != "CORE"])
        if "CORE" in programs:
            cap = None  # Core covers the whole renovation; no single-system cap
        base_low = amount if cap is None else min(amount, cap)
        basis = ("plan amount" if cap is None or cap >= amount
                 else f"plan amount; low end capped at SIMULATED eligible system replacement cost ${cap:,.0f}")
        return {"est_state_share_low": round(lo_r * base_low), "est_state_share_high": round(hi_r * amount),
                "cost_basis_low": round(base_low), "cost_basis_high": round(amount), "amount_basis": basis,
                "label": m["label"]}
    co = cost_options()
    opt = COST_OPTION_FOR["CORE" if core_only else "ARP"]
    r = co[(co["BUILDING_ID"] == building_id) & (co["OPTION"] == opt)].iloc[0]
    return {"est_state_share_low": round(lo_r * r["COST_LOW_USD"]), "est_state_share_high": round(hi_r * r["COST_HIGH_USD"]),
            "cost_basis_low": round(r["COST_LOW_USD"]), "cost_basis_high": round(r["COST_HIGH_USD"]),
            "amount_basis": f"from cost options: no usable plan amount; SIMULATED_cost_options.csv '{opt}'",
            "label": m["label"]}
