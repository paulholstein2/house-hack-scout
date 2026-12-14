from pathlib import Path

import pytest
import yaml

from scout import financing
from scout.financing import fha

CONFIG = yaml.safe_load((Path(__file__).parent.parent / "config.yaml").read_text())


def test_loan_includes_upfront_mip():
    assert fha.quote(165000, CONFIG).loan == pytest.approx(162011.4375)


def test_principal_and_interest():
    assert fha.quote(165000, CONFIG).principal_interest == pytest.approx(1077.87, abs=0.05)


def test_monthly_mip_is_on_base_loan():
    assert fha.quote(165000, CONFIG).mortgage_insurance == pytest.approx(72.98, abs=0.01)


def test_cash_needed_is_down_plus_closing_plus_stress_rehab():
    assert fha.quote(165000, CONFIG).cash_needed == pytest.approx(90725)


def test_monthly_debt_cost():
    q = fha.quote(165000, CONFIG)
    assert q.monthly_debt_cost == q.principal_interest + q.mortgage_insurance


def test_standard_amortization_reference():
    # $100,000 at 7% for 30 years
    assert fha.amortized_payment(100000, 0.07, 30) == pytest.approx(665.30, abs=0.01)


def test_zero_rate():
    assert fha.amortized_payment(36000, 0, 30) == pytest.approx(100)


def test_registry():
    assert financing.get("fha") is fha
    with pytest.raises(ValueError):
        financing.get("friend")
