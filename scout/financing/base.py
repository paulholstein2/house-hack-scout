"""Financing interface: price and config in, monthly debt cost and cash needed out."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class Quote:
    loan: float
    principal_interest: float
    mortgage_insurance: float
    cash_needed: float

    @property
    def monthly_debt_cost(self) -> float:
        return self.principal_interest + self.mortgage_insurance


class Financing(Protocol):
    def quote(self, price: float, config: dict) -> Quote: ...
