"""Optional explicit allocations against individual external source lines."""
from decimal import Decimal, localcontext

PARENT = {"acceptance": "request", "eligibility": "acceptance", "payment": "eligibility"}


def link(events, item):
    """A source index is stable because the project event log is append-only."""
    index = item.pop("source_index", None)
    if index is None:
        return
    if type(index) is not int or index < 1 or index > len(events):
        raise ValueError("Không tìm thấy dòng chứng từ nguồn")
    source = events[index - 1]
    if (source["kind"] != PARENT.get(item["kind"]) or
            source["zone"] != item["zone"] or source["code"] != item["code"]):
        raise ValueError("Chứng từ nguồn sai loại, vị trí hoặc mã BOQ")
    if source["quantity"]:
        with localcontext() as ctx:
            ctx.prec = 128
            previous = sum((Decimal(row["quantity"]) for row in events
                            if row.get("source_index") == index), Decimal(0))
            if previous + Decimal(item["quantity"]) > Decimal(source["quantity"]):
                raise ValueError("Vượt khối lượng của dòng chứng từ nguồn")
    item.update(source_index=index, source_ref=source["ref"], source_period=source["period"])
