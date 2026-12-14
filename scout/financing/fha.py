"""FHA v1."""
from __future__ import annotations

from .base import Quote


def amortized_payment(loan: float, annual_rate: float, term_years: int) -> float:
    months = term_years * 12
    r = annual_rate / 12
    if r == 0:
        return loan / months
    return loan * r / (1 - (1 + r) ** -months)


def quote(price: float, config: dict) -> Quote:
    fha = config["financing"]["fha"]
    base_loan = price * (1 - fha["down_pct"])
    loan = base_loan * (1 + fha["upfront_mip_pct"])
    return Quote(
        loan=loan,
        principal_interest=amortized_payment(loan, fha["rate"], fha["term_years"]),
        mortgage_insurance=base_loan * fha["annual_mip_pct"] / 12,
        cash_needed=price * fha["down_pct"]
        + price * fha["closing_cost_pct"]
        + config["rehab"]["stress_case"],
    )
