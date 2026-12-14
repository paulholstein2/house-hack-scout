"""Markdown digest."""
from __future__ import annotations

from typing import List

from .scoring import rank

MAX_DEALS = 5


def money(amount: float) -> str:
    return f"-${-amount:,.0f}" if round(amount) < 0 else f"${amount:,.0f}"


def render(results: List[dict]) -> str:
    lines = ["# House Hack Scout digest", ""]
    top = rank(results)[:MAX_DEALS]
    if not top:
        lines += ["No deals passed or came close this run.", ""]
    for i, r in enumerate(top, 1):
        risk = r["fha_risk_note"]
        if risk:
            risk = f"{risk} ({', '.join(r['fha_risk_flags'])})"
        lines += [
            f"## {i}. {r['verdict']}: {r['address']}",
            f"- Link: {r['url'] or 'none'}",
            f"- Price: {money(r['price'])}, {r['units']} units",
            f"- Cash flow per month: {money(r['conservative']['cash_flow'])} conservative, "
            f"{money(r['optimistic']['cash_flow'])} optimistic",
            f"- Cash needed: {money(r['cash_needed'])}",
            f"- Verify: {', '.join(r['verify']) or 'nothing'}",
            f"- FHA risk: {risk or 'none flagged'}",
            "",
        ]
    count = {v: 0 for v in ("Pass", "Maybe", "Fail", "Skipped")}
    for r in results:
        count[r["verdict"]] += 1
    lines.append(
        f"Scanned {len(results)}: {count['Pass']} passed, {count['Maybe']} maybe, "
        f"{count['Fail']} failed, {count['Skipped']} skipped."
    )
    return "\n".join(lines) + "\n"
