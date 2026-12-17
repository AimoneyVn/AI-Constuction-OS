"""Read-only missing-field checks for Phase 1 quality drafts."""

REQUIRED_FIELDS = ("inspection_date", "actual_quantity", "accepted_quantity",
                   "evidence_ref", "reviewer")


def missing_quality_fields(documents):
    """Report missing fields without approving or modifying any record.

    Zero quantities are present, not missing. Presence is not validation.
    """
    issues = []
    for document in documents:
        missing = tuple(
            field for field in REQUIRED_FIELDS
            if document.get(field) is None
            or (isinstance(document.get(field), str)
                and not document[field].strip())
        )
        if missing:
            issues.append(dict(document_id=document["document_id"],
                               contract_ref=document["contract_ref"],
                               boq_code=document["boq_code"],
                               missing_fields=missing))
    return issues
