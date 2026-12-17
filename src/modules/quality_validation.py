"""Read-only validation of supplied quality quantities; not approval."""
from decimal import Decimal, InvalidOperation


def _quantity(value):
    if value is None or isinstance(value, str) and not value.strip():
        return None
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        raise ValueError("invalid quantity")
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("invalid quantity") from exc
    if not number.is_finite() or number < 0:
        raise ValueError("invalid quantity")
    return number


def invalid_quality_quantities(documents):
    """Report invalid supplied values separately from missing fields."""
    issues = []
    for doc in documents:
        values = {}
        errors = []
        for field in ("actual_quantity", "accepted_quantity"):
            try:
                values[field] = _quantity(doc.get(field))
            except ValueError:
                errors.append(field + "_invalid")
        actual = values.get("actual_quantity")
        accepted = values.get("accepted_quantity")
        if actual is not None and accepted is not None and accepted > actual:
            errors.append("accepted_exceeds_actual")
        if errors:
            issues.append(dict(document_id=doc["document_id"],
                               contract_ref=doc["contract_ref"],
                               boq_code=doc["boq_code"], errors=tuple(errors)))
    return issues
