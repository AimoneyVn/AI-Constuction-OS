"""Phase 1: deterministic draft dossier completeness checks."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Document:
    project_id: str
    scope_id: str
    kind: str
    reference: str

def missing_documents(project_id, scope_id, required, documents):
    """Return missing kinds for an explicit project/scope checklist.

    Presence is not approval or verification of evidence.
    """
    if not project_id.strip() or not scope_id.strip():
        raise ValueError("project and scope required")
    kinds = set(required)
    if any(not isinstance(k, str) or not k.strip() for k in kinds):
        raise ValueError("invalid required kind")
    present = {d.kind for d in documents
               if d.project_id == project_id and d.scope_id == scope_id
               and d.reference.strip()}
    return sorted(kinds - present)
