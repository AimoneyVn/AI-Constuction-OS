"""Phase 1 read-only presentation model for quality diagnostics."""
from src.modules.dossier_pipeline import review_quality


def quality_review_rows(documents):
    """Return one row per diagnostic, retaining traceability and draft semantics."""
    report = review_quality(documents)
    rows = []
    for group, field in (("missing_quality", "missing_fields"),
                         ("invalid_quality", "errors")):
        for issue in report[group]:
            for code in issue[field]:
                rows.append(dict(document_id=issue["document_id"],
                                 contract_ref=issue["contract_ref"],
                                 boq_code=issue["boq_code"],
                                 category=group, code=code))
    return rows
