from __future__ import annotations
from datetime import datetime, timezone
from uuid import uuid4

STATES = {"OBSERVED", "INFERRED", "USER_PARAMETER", "UNKNOWN"}

def make_evidence(claim: str, state: str, source: str | None = None, timestamp_seconds: float | None = None, confidence: float | None = None, details: dict | None = None) -> dict:
    if state not in STATES:
        raise ValueError(f"Estado de evidência inválido: {state}")
    if confidence is not None and not 0 <= confidence <= 1:
        raise ValueError("confidence deve estar entre 0 e 1")
    if timestamp_seconds is not None and timestamp_seconds < 0:
        raise ValueError("timestamp não pode ser negativo")
    return {"claim": claim, "state": state, "source": source, "timestamp_seconds": timestamp_seconds, "confidence": confidence, "details": details or {}}

def make_procedure(title: str, category: str, goal: str, steps: list, evidence: list, tags: list | None = None) -> dict:
    if not title.strip() or not category.strip() or not goal.strip():
        raise ValueError("title, category e goal são obrigatórios")
    return {"id": f"tutorial.{uuid4().hex}", "title": title, "category": category, "goal": goal, "steps": steps, "evidence": evidence, "tags": tags or [], "created_at": datetime.now(timezone.utc).isoformat()}
