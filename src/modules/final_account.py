"""Replay one project's externally confirmed events in recording order.

No approval is inferred here. The caller must restrict inputs to confirmed
records. Each ref identifies one document line per kind, code and zone.
Variations adjust the BOQ ceiling at its original unit price. Amounts are
gross projections before taxes, retention and other contractual adjustments.
"""

import re
from collections import defaultdict
from decimal import Decimal, localcontext


def _field(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Thiếu hoặc sai {key}")
    return value.strip()


def _number(record, key):
    value = _field(record, key)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", value):
        raise ValueError(f"Sai số thập phân {key}")
    return Decimal(value)


def summarize(rows, events, *, ceiling_at="execution"):
    """Return JSON-safe balances or reject the entire invalid event stream."""
    # Preserve the original library contract. Web projects use DATA_V02.
    if ceiling_at not in ("execution", "eligibility"):
        raise ValueError("Sai bước kiểm soát trần")
    with localcontext() as ctx:
        # 48 digits per input, room for aggregation and multiplication.
        ctx.prec = 128
        totals = {}
        zones: defaultdict[tuple, defaultdict[str, Decimal]] = defaultdict(lambda: defaultdict(Decimal))
        periods: defaultdict[str, defaultdict[str, Decimal]] = defaultdict(lambda: defaultdict(Decimal))
        seen = set()
        for row in rows:
            code = _field(row, "code")
            quantity = _number(row, "quantity")
            price = _number(row, "price")
            if code in totals or quantity <= 0 or price < 0:
                raise ValueError(f"BOQ trùng hoặc không hợp lệ: {code}")
            totals[code] = dict(quantity=quantity, price=price, ceiling=quantity,
                                variation=Decimal(0), executed=Decimal(0),
                                accepted=Decimal(0), eligible=Decimal(0), allocated=Decimal(0))

        fields = {"execution": "executed", "acceptance": "accepted",
                  "eligibility": "eligible", "payment": "allocated", "variation": "variation"}
        for event in events:
            kind = event.get("kind")
            if kind not in fields:
                continue
            # Older library callers supply preconfirmed entries without a flag.
            if kind != "execution" and event.get("confirmed", True) is not True:
                raise ValueError("Chứng từ chưa được xác nhận")
            code = _field(event, "code")
            zone = _field(event, "zone")
            ref = _field(event, "ref")
            key = kind, code, zone, ref.casefold()
            if code not in totals or key in seen:
                raise ValueError(f"Mã BOQ lạ hoặc chứng từ trùng: {code}, {ref}")
            seen.add(key)
            qty = _number(event, "quantity")
            if not qty or (qty < 0 and kind != "variation"):
                raise ValueError(f"Khối lượng không hợp lệ: {ref}")
            total = totals[code]
            local = zones[code, zone]
            field = fields[kind]
            total[field] += qty
            local[field] += qty
            total["ceiling"] = total["quantity"] + total["variation"]
            limit_field = "eligible" if ceiling_at == "eligibility" else "executed"
            if total[limit_field] > total["ceiling"]:
                raise ValueError(f"Vượt khối lượng hợp đồng đã điều chỉnh: {code}")
            if not local["allocated"] <= local["eligible"] <= local["accepted"] <= local["executed"]:
                raise ValueError(f"Vượt khối lượng tại {code}, {zone}")
            if kind == "payment":
                periods[code][_field(event, "period")] += qty

        result = []
        for code, total in totals.items():
            # Inputs are confirmed and checked against the adjusted ceiling.
            total["remaining"] = total["eligible"] - total["allocated"]
            total["amount"] = total["allocated"] * total["price"]
            total["final_amount"] = total["eligible"] * total["price"]
            result.append({
                "code": code,
                **{key: format(value, "f") for key, value in total.items()},
                "periods": {k: format(v, "f") for k, v in periods[code].items()},
            })
        return result
