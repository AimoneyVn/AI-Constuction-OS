"""Phase 1 draft dossier pipeline, with no inferred actuals or approvals."""
from src.modules.quality_missing import missing_quality_fields
from src.modules.quality_validation import invalid_quality_quantities
from src.modules.inspection_plan import build_register
from src.modules.dossier_schedule import build_schedule, diary_forms

def build_dossier(rows, contract_ref, sequence, start, durations):
    register = build_register(rows, contract_ref, sequence)
    schedule = build_schedule(register, start, durations)
    documents = []
    for item, plan in zip(register, schedule):
        for index, title in enumerate(item["documents"], 1):
            documents.append(dict(
                document_id=f"NT-{item['number']:04d}-{index}",
                title=title, contract_ref=item["contract_ref"],
                boq_code=item["boq_code"], work=item["work"],
                unit=item["unit"], planned_quantity=item["planned_quantity"],
                planned_start=plan["planned_start"], planned_end=plan["planned_end"],
                inspection_date=None, actual_quantity=None, accepted_quantity=None,
                evidence_ref=None, reviewer=None, status="draft"))
    return dict(register=register, schedule=schedule,
                diary=diary_forms(schedule), documents=documents,
                **review_quality(documents))


def review_quality(documents):
    """Recompute draft diagnostics after data entry; never approve records."""
    records = list(documents)
    return dict(missing_quality=missing_quality_fields(records),
                invalid_quality=invalid_quality_quantities(records))
