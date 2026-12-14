from pathlib import Path

import pytest
import yaml

from scout.fill import SkipDeal, fill, tax_area
from scout.schema import Deal, load_deals, save_deals

CONFIG = yaml.safe_load((Path(__file__).parent.parent / "config.yaml").read_text())


def make(**overrides):
    def f(value, src="listing"):
        return {"value": value, "src": src, "conf": "high"}

    data = {
        "id": "t",
        "source": "zillow",
        "address": "1 Test St, Buffalo, NY 14213",
        "price": f(200000),
        "units": f(2),
        "unit_beds": f([2, 3]),
        "annual_taxes": f(4000),
        "unit_rents": f([1000, 1200], "zillow_rent_estimate"),
    }
    for key, value in overrides.items():
        data[key] = f(*value) if isinstance(value, tuple) else value
    return Deal.from_dict(data)


@pytest.mark.parametrize(
    "address, units, area",
    [
        ("1 A St, Buffalo, NY 14213", 2, "buffalo_1to3_units"),
        ("1 A St, Buffalo, NY 14213", 4, "buffalo_4_units"),
        ("1 Buffalo St, Hamburg, NY 14075", 2, "elsewhere_erie"),
    ],
)
def test_tax_area(address, units, area):
    assert tax_area(address, units) == area


def test_missing_taxes():
    deal = make(annual_taxes=(None, None))
    assert fill(deal, CONFIG, "optimistic").annual_taxes == pytest.approx(2200)
    assert fill(deal, CONFIG, "conservative").annual_taxes == pytest.approx(3000)


def test_listed_taxes_same_in_both():
    for scenario in ("optimistic", "conservative"):
        assert fill(make(), CONFIG, scenario).annual_taxes == 4000


def test_total_beds_split():
    deal = make(
        units=(3,),
        unit_beds=(7, "listing"),
        unit_rents=([1000, 1150, 1150], "zillow_rent_estimate"),
    )
    assert fill(deal, CONFIG, "optimistic").beds == [2, 3, 2]
    assert fill(deal, CONFIG, "conservative").beds == [1, 1, 1]


def test_rent_estimate_haircut_only_when_conservative():
    assert fill(make(), CONFIG, "optimistic").rents == [1000, 1200]
    assert fill(make(), CONFIG, "conservative").rents == pytest.approx([850, 1020])


def test_listed_rents_are_not_haircut():
    deal = make(unit_rents=([1000, 1200], "listing"))
    result = fill(deal, CONFIG, "conservative")
    assert result.rents == [1000, 1200]
    assert result.fills_used == []


def test_fills_are_recorded():
    deal = make(annual_taxes=(None, None))
    used = [f["field"] for f in fill(deal, CONFIG, "conservative").fills_used]
    assert used == ["annual_taxes", "unit_rents"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"units": (None,)},
        {"units": (5,)},
        {"price": (None,)},
        {"unit_rents": (None,)},
    ],
)
def test_skipped(overrides):
    with pytest.raises(SkipDeal):
        fill(make(**overrides), CONFIG, "optimistic")


def test_json_round_trip(tmp_path):
    path = tmp_path / "deals.json"
    save_deals([make()], path)
    assert load_deals(path) == [make()]
