"""House hack test, exit test, self-sufficiency, verdict."""
from __future__ import annotations

from typing import List

from . import financing
from .fill import SCENARIOS, Filled, SkipDeal, fill
from .schema import Deal

SELF_SUFFICIENCY_FACTOR = 0.75  # FHA rule for 3 to 4 units
FHA_RISK_NOTE = "may need cash or a 203(k)"


def owner_index(filled: Filled) -> int:
    """Smallest unit. Ties go to a unit with no rent, then the lowest rent."""
    return min(
        range(filled.units),
        key=lambda i: (filled.beds[i], filled.rents[i] is not None, filled.rents[i] or 0),
    )


def cash_flow(rent_in: float, piti: float, config: dict) -> float:
    reserves = config["reserves"]
    held_back = rent_in * (reserves["vacancy_pct"] + reserves["repairs_capex_pct"])
    return rent_in - piti - held_back - reserves["landlord_utilities_monthly"]


def run_scenario(filled: Filled, config: dict) -> dict:
    quote = financing.get(config["financing"]["active"]).quote(filled.price, config)
    insurance = config["insurance"]
    insurance_mo = (
        insurance["base_annual"] + insurance["per_extra_unit"] * (filled.units - 1)
    ) / 12
    piti = quote.monthly_debt_cost + filled.annual_taxes / 12 + insurance_mo

    owner = owner_index(filled)
    others = [r for i, r in enumerate(filled.rents) if i != owner]
    if None in others:
        raise SkipDeal("rent is missing for a unit that would be rented out")
    bar = config["house_hack"]["max_net_housing_cost"]
    flow = cash_flow(sum(others), piti, config)

    all_known = None not in filled.rents
    exit_flow = cash_flow(sum(filled.rents), piti, config) if all_known else None

    self_sufficient = None
    if filled.units >= 3:
        if not all_known:
            raise SkipDeal("self-sufficiency test needs a rent for every unit")
        self_sufficient = SELF_SUFFICIENCY_FACTOR * sum(filled.rents) >= piti

    house_hack = -flow <= bar
    return {
        "piti": piti,
        "rent_in": sum(others),
        "owner_unit": owner,
        "cash_flow": flow,
        "net_housing_cost": -flow,
        "house_hack_pass": house_hack,
        "exit_cash_flow": exit_flow,
        "exit_pass": None if exit_flow is None else -exit_flow <= bar,
        "self_sufficiency_pass": self_sufficient,
        "passes": house_hack and self_sufficient is not False,
        "cash_needed": quote.cash_needed,
        "fills_used": filled.fills_used,
    }


def _verify_items(opt: dict, cons: dict) -> List[str]:
    """Conservative fills that differ from the optimistic ones."""
    optimistic = {f["field"]: f for f in opt["fills_used"]}
    items = []
    for f in cons["fills_used"]:
        other = optimistic.get(f["field"])
        if other is None or other["value"] != f["value"]:
            items.append(f["field"])
    return items


def score_deal(deal: Deal, config: dict) -> dict:
    result = {
        "id": deal.id,
        "source": deal.source,
        "address": deal.address,
        "url": deal.url,
        "price": deal.price.value,
        "units": deal.units.value,
        "auction_date": deal.auction_date,
    }
    try:
        opt, cons = (run_scenario(fill(deal, config, s), config) for s in SCENARIOS)
    except SkipDeal as reason:
        return {**result, "verdict": "Skipped", "skip_reason": str(reason)}

    rehab = config["rehab"]
    cap_ok = deal.price.value + rehab["stress_case"] <= config["search"]["all_in_cap"]
    if not cap_ok:
        verdict = "Fail"
    elif cons["passes"]:
        verdict = "Pass"
    elif opt["passes"]:
        verdict = "Maybe"
    else:
        verdict = "Fail"

    if verdict == "Maybe":
        verify = _verify_items(opt, cons)
    elif verdict == "Pass":
        verify = [f["field"] for f in cons["fills_used"]]
    else:
        verify = []

    return {
        **result,
        "verdict": verdict,
        "cap_pass": cap_ok,
        "cash_needed": cons["cash_needed"],
        "cash_needed_light_rehab": cons["cash_needed"]
        - rehab["stress_case"]
        + rehab["light_case"],
        "verify": verify,
        "fha_risk_flags": deal.fha_risk_flags,
        "fha_risk_note": FHA_RISK_NOTE if deal.fha_risk_flags else None,
        "optimistic": opt,
        "conservative": cons,
    }


def rank(results: List[dict]) -> List[dict]:
    """Pass then Maybe, each by conservative cash flow, highest first."""
    order = {"Pass": 0, "Maybe": 1}
    keep = [r for r in results if r["verdict"] in order]
    return sorted(
        keep, key=lambda r: (order[r["verdict"]], -r["conservative"]["cash_flow"])
    )
