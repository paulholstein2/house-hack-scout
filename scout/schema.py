"""Deal and Field dataclasses, JSON load/save."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any, List, Optional

SOURCED_FIELDS = ("price", "units", "unit_beds", "annual_taxes", "unit_rents", "year_built")


@dataclass
class Field:
    value: Any = None
    src: Optional[str] = None
    conf: Optional[str] = None


@dataclass
class Deal:
    id: str
    source: str
    address: str
    url: str = ""
    price: Field = field(default_factory=Field)
    units: Field = field(default_factory=Field)
    unit_beds: Field = field(default_factory=Field)
    annual_taxes: Field = field(default_factory=Field)
    unit_rents: Field = field(default_factory=Field)
    year_built: Field = field(default_factory=Field)
    condition_flags: List[str] = field(default_factory=list)
    fha_risk_flags: List[str] = field(default_factory=list)
    days_on_market: Optional[int] = None
    auction_date: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Deal":
        known = {f.name for f in fields(cls)}
        kwargs = {k: v for k, v in data.items() if k in known}
        for name in SOURCED_FIELDS:
            kwargs[name] = Field(**(kwargs.get(name) or {}))
        for name in ("condition_flags", "fha_risk_flags"):
            kwargs[name] = kwargs.get(name) or []
        return cls(**kwargs)

    def to_dict(self) -> dict:
        return asdict(self)


def load_deals(path) -> List[Deal]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Deal.from_dict(item) for item in data]


def save_deals(deals: List[Deal], path) -> None:
    text = json.dumps([d.to_dict() for d in deals], indent=2)
    Path(path).write_text(text + "\n", encoding="utf-8")
