"""Unveränderliches Chronik-Notarbuch mit SHA-256-Hash-Kette (Direktive 12).

Jeder Eintrag im Ledger verweist kryptografisch auf den Hash des Vorgängers.
Dadurch ist die Entwicklungs- und Evolutionsgeschichte von PROJECT-OFFSPRING
lückenlos nachvollziehbar und gegen nachträgliche Manipulation geschützt.
"""

from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GENESIS_PREV_HASH = "0" * 64


class LedgerIntegrityError(RuntimeError):
    """Wird ausgelöst, wenn die kryptografische Hash-Kette beschädigt wurde."""


def _canonical_payload(record_without_hash: dict[str, Any]) -> bytes:
    return json.dumps(
        record_without_hash,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def compute_entry_hash(record_without_hash: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_payload(record_without_hash)).hexdigest()


class ChronicleLedger:
    """Append-Only-Ereignisprotokoll für Konstruktions- und Evolutionsschritte."""

    def __init__(self, ledger_path: Path) -> None:
        self.ledger_path = Path(ledger_path)
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()

    def read_all(self) -> list[dict[str, Any]]:
        if not self.ledger_path.exists():
            return []
        entries: list[dict[str, Any]] = []
        with self.ledger_path.open("r", encoding="utf-8") as fh:
            for line_no, raw_line in enumerate(fh, start=1):
                stripped = raw_line.strip()
                if not stripped:
                    continue
                try:
                    entries.append(json.loads(stripped))
                except json.JSONDecodeError as exc:
                    raise LedgerIntegrityError(
                        f"Ungültiges JSON in Zeile {line_no} von {self.ledger_path}: {exc}"
                    ) from exc
        return entries

    def verify_chain(self) -> tuple[bool, int]:
        """Prüft die gesamte Hash-Kette und gibt (ok, anzahl_eintraege) zurück."""
        entries = self.read_all()
        expected_prev = GENESIS_PREV_HASH

        for idx, entry in enumerate(entries, start=1):
            if entry.get("seq") != idx:
                raise LedgerIntegrityError(
                    f"Sequenzbruch bei Eintrag {idx}: erwartet seq={idx}, gefunden {entry.get('seq')}"
                )
            if entry.get("prev_hash") != expected_prev:
                raise LedgerIntegrityError(
                    f"Verkettungsbruch bei Eintrag {idx}: prev_hash stimmt nicht mit Vorgänger überein."
                )
            stored_hash = entry.get("entry_hash")
            body = {k: v for k, v in entry.items() if k != "entry_hash"}
            recalculated = compute_entry_hash(body)
            if stored_hash != recalculated:
                raise LedgerIntegrityError(
                    f"Manipulationsverdacht bei Eintrag {idx}: gespeicherter Hash weicht ab."
                )
            expected_prev = stored_hash

        return True, len(entries)

    def append(
        self,
        *,
        day: int,
        category: str,
        summary: str,
        details: dict[str, Any] | None = None,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        """Prüft die bestehende Kette und hängt einen neuen signierten Eintrag an."""
        with self._lock:
            self.verify_chain()
            entries = self.read_all()
            next_seq = len(entries) + 1
            prev_hash = entries[-1]["entry_hash"] if entries else GENESIS_PREV_HASH

            body: dict[str, Any] = {
                "seq": next_seq,
                "timestamp": timestamp or datetime.now(timezone.utc).isoformat(),
                "day": int(day),
                "category": category,
                "summary": summary,
                "details": details or {},
                "prev_hash": prev_hash,
            }
            entry_hash = compute_entry_hash(body)
            full_entry = {**body, "entry_hash": entry_hash}

            with self.ledger_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(full_entry, ensure_ascii=False) + "\n")

            return full_entry
