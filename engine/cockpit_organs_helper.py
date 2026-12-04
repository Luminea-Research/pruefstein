"""Kleiner geteilter Klartext-Helfer für Organ-Beschreibungen (genutzt von Cockpit & Meilenstein-Chronik)."""

from __future__ import annotations

import re
from typing import Any


def summarize_organ_short(organ: Any) -> str:
    kind_labels = {
        "sensor": "Sinnes- & Mess-Organ",
        "predictor": "Zukunfts-Prognose-Organ",
        "actuator_tuner": "Feld- & Resonanz-Steuerungsorgan",
    }
    role = kind_labels.get(getattr(organ, "kind", ""), "Python-Organ")
    code = str(getattr(organ, "source_code", "") or "")
    read_keys: list[str] = []
    for ch in ("ch_alpha", "ch_beta", "ch_gamma", "ch_delta", "impedance", "local_wave", "trace_12"):
        if ch in code and ch not in read_keys:
            read_keys.append(ch)
    out_keys: list[str] = []
    for m in re.finditer(r"['\"]([a-zA-Z0-9_]+)['\"]\s*:", code):
        k = m.group(1)
        if k not in ("ch_alpha", "ch_beta", "ch_gamma", "ch_delta", "current", "trace_12", "state") and k not in out_keys:
            out_keys.append(k)
    in_d = ", ".join(read_keys[:4]) if read_keys else "Sinnesdaten"
    out_d = ", ".join(out_keys[:3]) if out_keys else "Kalibrierwert"
    return f"{role}: liest {in_d} → berechnet {out_d}."
