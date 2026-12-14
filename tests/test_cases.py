"""The spec's Test cases section.

Verdicts come from the "Engine results with the $700 bar" table. All five are City
of Buffalo properties. Rents are Zillow estimates, so the conservative pass
haircuts them.
"""
import json
from pathlib import Path

import pytest
import yaml

from scout.cli import main
from scout.schema import Deal
from scout.scoring import score_deal

ROOT = Path(__file__).parent.parent
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text())


def deal(number, price, units, beds, rents, taxes=None, flags=()):
    def f(value, src):
        return {"value": value, "src": None if value is None else src,
                "conf": None if value is None else "high"}

    return {
        "id": f"case-{number}",
        "source": "zillow",
        "address": f"{number} Example St, Buffalo, NY 14213",
        "url": f"https://example.com/{number}",
        "price": f(price, "listing"),
        "units": f(units, "listing"),
        "unit_beds": f(beds, "listing"),
        "annual_taxes": f(taxes, "listing"),
        "unit_rents": f(rents, "zillow_rent_estimate"),
        "fha_risk_flags": list(flags),
    }


CASES = {
    1: deal(1, 165000, 2, [2, 3], [None, 1250], taxes=4800),
    2: deal(2, 185000, 2, [2, 2], [None, 1150]),
    3: deal(3, 240000, 3, 7, [1000, 1150, 1150], taxes=7200),
    4: deal(4, 350000, 2, [3, 3], [None, 1600], taxes=9000),
    5: deal(5, 210000, 4, [1, 1, 1, 1], [850, 850, 850, 850], flags=["cash only"]),
}

# case: (verdict, optimistic monthly cost, conservative monthly cost)
EXPECTED = {
    1: ("Fail", 738, 883),
    2: ("Fail", 724, 919),
    3: ("Maybe", 686, 952),
    4: ("Fail", 2109, 2294),
    5: ("Pass", -20, 450),
}


def score(number):
    return score_deal(Deal.from_dict(CASES[number]), CONFIG)


@pytest.mark.parametrize("number", EXPECTED)
def test_verdict(number):
    assert score(number)["verdict"] == EXPECTED[number][0]


@pytest.mark.parametrize("number", EXPECTED)
def test_monthly_cost(number):
    result = score(number)
    _, optimistic, conservative = EXPECTED[number]
    assert result["optimistic"]["net_housing_cost"] == pytest.approx(optimistic, abs=5)
    assert result["conservative"]["net_housing_cost"] == pytest.approx(conservative, abs=5)


def test_case_3_self_sufficiency_and_verify_items():
    result = score(3)
    assert result["optimistic"]["self_sufficiency_pass"] is True
    assert result["conservative"]["self_sufficiency_pass"] is False
    assert "unit_rents" in result["verify"]


def test_case_4_fails_on_the_cap():
    assert score(4)["cap_pass"] is False


def test_case_5_carries_fha_risk_note():
    assert score(5)["fha_risk_note"] == "may need cash or a 203(k)"


def run_cli(tmp_path, deals):
    source = tmp_path / "deals.json"
    source.write_text(json.dumps(deals))
    out = tmp_path / "results"
    assert main(["score", "--input", str(source), "--config", str(ROOT / "config.yaml"),
                 "--out", str(out)]) == 0
    return json.loads((out / "results.json").read_text()), (out / "digest.md").read_text()


def test_cli_and_digest(tmp_path):
    results, text = run_cli(tmp_path, list(CASES.values()))
    assert len(results) == 5
    assert text.index("5 Example St") < text.index("3 Example St")  # Pass before Maybe
    assert "1 Example St" not in text
    assert text.strip().splitlines()[-1] == "Scanned 5: 1 passed, 1 maybe, 3 failed, 0 skipped."


def test_digest_lists_at_most_five(tmp_path):
    deals = [{**CASES[5], "id": f"copy-{i}"} for i in range(7)]
    _, text = run_cli(tmp_path, deals)
    assert text.count("## ") == 5


def test_digest_with_no_results(tmp_path):
    _, text = run_cli(tmp_path, [])
    assert "No deals passed" in text
    assert text.strip().endswith("Scanned 0: 0 passed, 0 maybe, 0 failed, 0 skipped.")


def test_sample_deals_run(tmp_path):
    sample = json.loads((ROOT / "examples" / "sample_deals.json").read_text())
    results, _ = run_cli(tmp_path, sample)
    assert all(r["verdict"] != "Skipped" for r in results)
