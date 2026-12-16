"""Draft VND reconciliation for one project. No implied rates or approvals."""
import re
from decimal import Decimal, Inexact, localcontext

from .final_account import _field


def _money(value):
    # Accommodate products of two ledger inputs and aggregated quantities.
    if not isinstance(value, str) or not re.fullmatch(
            r"[+-]?[0-9]{1,96}(?:\.[0-9]{1,36})?", value):
        raise ValueError("Số tiền không hợp lệ")
    return Decimal(value)


def settlement(finance, events):
    """Use summarize() output. Its periods record allocations, not eligibility."""
    with localcontext() as ctx:
        ctx.prec = 192
        ctx.traps[Inexact] = True
        periods: dict[str, dict] = {}

        def bucket(period):
            return periods.setdefault(period, dict(
                period=period, allocated=Decimal(0), adjustments=Decimal(0), refs=[]))

        gross = allocated = adjustments = Decimal(0)
        for row in finance:
            gross += _money(row["final_amount"])
            allocated += _money(row["amount"])
            price = _money(row["price"])
            subtotal = Decimal(0)
            for period, quantity in row["periods"].items():
                amount = _money(quantity) * price
                bucket(period)["allocated"] += amount
                subtotal += amount
            if subtotal != _money(row["amount"]):
                raise ValueError("Phân bổ theo kỳ không khớp tổng thanh toán")

        seen = set()
        for event in events:
            if event.get("kind") != "adjustment":
                continue
            ref = _field(event, "ref")
            if ref.casefold() in seen:
                raise ValueError("Trùng chứng từ điều chỉnh")
            seen.add(ref.casefold())
            if event.get("confirmed") is not True:
                raise ValueError("Chưa xác nhận điều chỉnh")
            if _field(event, "category") not in ("tax", "retention", "advance", "other"):
                raise ValueError("Sai loại điều chỉnh")
            amount = _money(_field(event, "amount"))
            item = bucket(_field(event, "period"))
            item["refs"].append(ref)
            item["adjustments"] += amount
            adjustments += amount

        net = gross + adjustments
        totals = dict(gross=gross, allocated=allocated, adjustments=adjustments,
                      net=net, balance=net - allocated)
        for item in periods.values():
            for key in ("allocated", "adjustments"):
                item[key] = format(item[key], "f")
        return {**{k: format(v, "f") for k, v in totals.items()},
                "periods": list(periods.values())}
