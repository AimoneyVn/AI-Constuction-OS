"""Draft inspection register; sequence must be supplied by a reviewer."""
from src.modules.boq_import import validate_rows

def build_register(rows, contract_ref, sequence):
    if not isinstance(contract_ref, str) or not contract_ref.strip():
        raise ValueError("Missing contract reference")
    boq = {row["code"]: row for row in validate_rows(rows)}
    order = list(sequence)
    if len(order) != len(boq) or set(order) != set(boq):
        raise ValueError("Sequence must cover every BOQ code exactly once")
    return [dict(number=i, contract_ref=contract_ref, boq_code=code,
                 work=boq[code]["description"], unit=boq[code]["unit"],
                 planned_quantity=boq[code]["quantity"],
                 documents=["Phiếu yêu cầu nghiệm thu", "Dự thảo biên bản nghiệm thu công việc"],
                 status="draft", accepted_quantity=None, evidence_ref=None)
            for i, code in enumerate(order, 1)]
