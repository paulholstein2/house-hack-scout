"""Missing-data fills, optimistic and conservative."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .schema import Deal

SCENARIOS = ("optimistic", "conservative")
HARD_SOURCES = ("listing", "public_record")


class SkipDeal(Exception):
    """The deal cannot be scored."""


@dataclass
class Filled:
    price: float
    units: int
    beds: List[int]
    rents: List[Optional[float]]
    annual_taxes: float
    fills_used: List[dict]


def tax_area(address: str, units: int) -> str:
    parts = [p.strip().lower() for p in address.split(",")]
    if "buffalo" in parts[1:]:
        return "buffalo_4_units" if units == 4 else "buffalo_1to3_units"
    return "elsewhere_erie"


def fill(deal: Deal, config: dict, scenario: str) -> Filled:
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario}")
    conservative = scenario == "conservative"
    fallbacks = config["fallbacks"]
    search = config["search"]

    units = deal.units.value
    if units is None:
        raise SkipDeal("unit count is missing")
    if not search["units_min"] <= units <= search["units_max"]:
        raise SkipDeal(f"{units} units is outside the search range")
    price = deal.price.value
    if not price or price <= 0:
        raise SkipDeal("price is missing")

    used: List[dict] = []

    def record(name, method, value):
        used.append({"field": name, "method": method, "value": value})

    taxes = deal.annual_taxes.value
    if taxes is None:
        area = tax_area(deal.address, units)
        rate = fallbacks["tax_rates"][area][scenario]
        taxes = price * rate
        record("annual_taxes", f"price x {rate:.1%} ({area})", round(taxes, 2))

    beds = deal.unit_beds.value
    if isinstance(beds, list) and len(beds) == units and None not in beds:
        beds = list(beds)
    else:
        total = beds if isinstance(beds, int) else None
        if conservative or total is None:
            beds = [1] * units
            record("unit_beds", "every unit assumed 1BR", beds)
        else:
            each, extra = divmod(total, units)
            # Extra bedrooms go to the highest-rent units.
            rents_for_order = deal.unit_rents.value or []
            order = sorted(
                range(units),
                key=lambda i: (rents_for_order[i] or 0) if i < len(rents_for_order) else 0,
                reverse=True,
            )
            beds = [each] * units
            for i in order[:extra]:
                beds[i] += 1
            record("unit_beds", f"{total} total beds split evenly", beds)

    rents = deal.unit_rents.value
    if not isinstance(rents, list) or len(rents) != units:
        raise SkipDeal("need one rent entry per unit")
    rents = list(rents)
    if deal.unit_rents.src not in HARD_SOURCES:
        if conservative:
            haircut = fallbacks["rent_haircut_conservative"]
            rents = [None if r is None else r * haircut for r in rents]
            record("unit_rents", f"rent estimate x {haircut}", rents)
        else:
            record("unit_rents", "rent estimate", rents)

    return Filled(price, units, beds, rents, taxes, used)
