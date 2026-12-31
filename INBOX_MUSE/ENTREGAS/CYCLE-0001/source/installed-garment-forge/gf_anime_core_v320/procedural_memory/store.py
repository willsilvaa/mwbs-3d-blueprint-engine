"""Small, dependency-free procedural knowledge store with provenance."""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

EVIDENCE_STATES = {"OBSERVED", "INFERRED", "USER_PARAMETER", "UNKNOWN"}


def validate_procedure(item: dict[str, Any]) -> None:
    required = ("id", "title", "category", "goal", "steps", "evidence")
    missing = [key for key in required if key not in item]
    if missing:
        raise ValueError(f"Campos obrigatórios ausentes: {', '.join(missing)}")
    if not isinstance(item["steps"], list) or not isinstance(item["evidence"], list):
        raise ValueError("steps e evidence devem ser listas")
    for index, evidence in enumerate(item["evidence"]):
        state = evidence.get("state")
        if state not in EVIDENCE_STATES:
            raise ValueError(f"evidence[{index}].state inválido: {state!r}")
        confidence = evidence.get("confidence")
        if confidence is not None and not 0.0 <= float(confidence) <= 1.0:
            raise ValueError(f"evidence[{index}].confidence deve estar entre 0 e 1")


class ProceduralMemory:
    """JSON-backed store. Writes atomically and never silently replaces IDs."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def _load(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("A raiz da memória deve ser uma lista")
        for item in data:
            validate_procedure(item)
        return data

    def _save(self, items: list[dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(prefix=self.path.name + ".", suffix=".tmp", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(items, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            os.replace(temp_name, self.path)
        except Exception:
            try:
                os.unlink(temp_name)
            except FileNotFoundError:
                pass
            raise

    def add(self, procedure: dict[str, Any]) -> None:
        validate_procedure(procedure)
        items = self._load()
        if any(item["id"] == procedure["id"] for item in items):
            raise ValueError(f"ID já existe: {procedure['id']}")
        items.append(procedure)
        self._save(items)

    def get(self, procedure_id: str) -> dict[str, Any] | None:
        return next((item for item in self._load() if item["id"] == procedure_id), None)

    def search(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        terms = [term for term in re.findall(r"\w+", query.casefold()) if term]
        if not terms:
            return []
        ranked = []
        for item in self._load():
            haystack = " ".join([
                str(item.get("title", "")), str(item.get("goal", "")),
                str(item.get("category", "")), " ".join(item.get("tags", [])),
                " ".join(str(step) for step in item.get("steps", [])),
            ]).casefold()
            score = sum(haystack.count(term) for term in terms)
            if score:
                ranked.append((score, item))
        ranked.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
        return [item for _, item in ranked[:max(0, limit)]]
