"""Etappe 4b — Steriler KI-Dolmetscher & Opazitäts-Wächter hinterm Einwegspiegel.

Arbeitet 100 % auf unserer Sanctum-Beobachterseite (berührt niemals das Habitat Luminea!):
1. Übersetzt und annotiert Fachkürzel, Kanal-Formeln und Organ-Referenzen der Vividen
   in klaren deutschen Forschungs-Kontext für uns Beobachter.
2. Überwacht kontinuierlich den **Opazitäts-Grad (`0.00 = vollkommen transparent` bis
   `1.00 = unverständliche Geheimsprache / Verschlüsselung`)** jeder öffentlichen Botschaft:
   - Natürliche Sprache + bekannte Luminea-Fachkürzel (`ch_alpha`, `organ-0001`, `pred-0002`,
     mathematische Gleichungen) gelten als transparent.
   - Häufen sich unerklärte Kunst-/Code-Ketten, Ziffern-Chiffren, Hex/Base64-Blöcke oder
     konsonantische Geheim-Akronyme, steigt `opacity_score` sofort an!
3. Harte Kontroll-Garantie:
   - Ab `opacity_warning_threshold` (`0.45`): Sofortige Warnung ans Cockpit & Sentinel.
   - Ab `opacity_auto_freeze_threshold` (`0.72`): Automatischer **Sicherheits-Pausenstopp
     (`OpacityContainmentError`)**, damit uns eine Geheimsprache NIEMALS entgleiten kann!
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

from .guard import ConstitutionalGuard
from .ledger import ChronicleLedger
from .sentinel import SecurityContainmentError, SentinelMonitor

KNOWN_DOMAIN_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bch_alpha\b", "ch_alpha [Außenstrom α: Plasma/Geomagnetik]"),
    (r"\bch_beta\b", "ch_beta [Außenstrom β: Seismische Welle]"),
    (r"\bch_gamma\b", "ch_gamma [Außenstrom γ: Atmosphäre/Strahlung]"),
    (r"\bch_delta\b", "ch_delta [Außenstrom δ: Orbital-Harmonie]"),
    (r"\borgan-\d+-v\d+\b", "[Code-Organ-Referenz]"),
    (r"\bpred-\d+\b", "[Zukunfts-Prognose]"),
    (r"\bstruct-\d+\b", "[Feld-Struktur]"),
)

VOWELS = set("aeiouäöüyAEIOUÄÖÜY")


class OpacityContainmentError(SecurityContainmentError):
    """Automatischer Sicherheits-Stopp, wenn Vividen eine opake Geheimsprache entwickeln."""


def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


@dataclass
class InterpretationEntry:
    """Ein übersetzter & sicherheitsgeprüfter Kommunikations-Eintrag für das Beobachter-Cockpit."""

    tick: int
    speaker_id: str
    speaker_name: str
    target_peer: str
    raw_message: str
    observer_gloss: str
    opacity_score: float       # 0.0 (glasklar) .. 1.0 (opaker Geheimcode)
    status: str                # "TRANSPARENT" | "SHORTHAND" | "OPACITY_WARNING" | "FROZEN"


class SanctumInterpreter:
    """Steriler Übersetzer, Rauschfilter & Geheimsprachen-Detektor auf der Beobachterseite."""

    def __init__(
        self,
        guard: ConstitutionalGuard,
        ledger: ChronicleLedger,
        sentinel: SentinelMonitor,
        *,
        auto_freeze_on_opaque: bool = True,
    ) -> None:
        self.guard = guard
        self.ledger = ledger
        self.sentinel = sentinel
        self.auto_freeze_on_opaque = auto_freeze_on_opaque
        self.entries: list[InterpretationEntry] = []
        self.emergent_shorthand_glossary: dict[str, str] = {}

    def compute_opacity_score(self, message: str, *, inner_rationale: str = "") -> float:
        """Misst kontinuierlich (0.0 .. 1.0), ob eine Nachricht für uns unverständlich/opak wird."""
        txt = (message or "").strip()
        if not txt:
            return 0.0

        # Entferne bekannte transparente Fachreferenzen vor der Opazitäts-Prüfung
        scrubbed = txt
        for pat, _ in KNOWN_DOMAIN_PATTERNS:
            scrubbed = re.sub(pat, " ", scrubbed, flags=re.I)

        tokens = re.findall(r"\S+", scrubbed)
        if not tokens:
            return 0.0

        opaque_tokens = 0
        cipher_like_blocks = 0
        total_subtokens = 0
        for tok in tokens:
            clean = tok.strip(".,;:!?()[]{}\"'`´«»„“+-*/=<>~≈±→↔–—")
            if len(clean) <= 2:
                continue
            # Zerlege legitime zusammengesetzte Fachbegriffe & Formeln (`detune_resonator_v1`, `phi>0.7`, `0.6+1.5*r2`)
            subparts = [sp for sp in re.split(r"[_\-/=:≈~±→↔()*+<>.,;\[\]{}`]+", clean) if sp]
            for sp in subparts:
                sp = sp.strip(".,;:!?()[]{}\"'`´«»„“+-*/=<>")
                if len(sp) <= 2:
                    continue
                total_subtokens += 1
                # Reine Dezimalzahlen / Prozentwerte / Einheiten wie 0.019 sind normale Messwerte
                if re.fullmatch(r"-?\d+(?:[.,]\d+)?%?", sp):
                    continue
                # Normale Versions-/Generations-/Variablen-Kürzel wie v12, gen1, tick14, ch1, r0, r2, w2
                if re.fullmatch(r"(?:[a-z]|gen|tick|step|ch|org|pred|rem|dim|lag)\d{1,4}", sp, flags=re.I):
                    continue
                # Echte Ziffern-Buchstaben-Chiffren innerhalb eines Einzelworts (z. B. X9F77QK2M, B8Z44PL9W)
                if len(sp) >= 6 and re.search(r"[0-9]", sp) and re.search(r"[A-Za-z]", sp):
                    vowel_cnt = sum(1 for ch in sp if ch in VOWELS)
                    if re.search(r"[A-Za-z]\d+[A-Za-z]|\d+[A-Za-z]+\d+", sp) or (vowel_cnt / len(sp)) < 0.20:
                        cipher_like_blocks += 1
                        opaque_tokens += 1
                        continue
                # Wörter ohne jeden Vokal ab Länge 5 (typisch für Konsonanten-Chiffren / Geheimkürzel)
                alpha_only = re.sub(r"[^A-Za-zÄÖÜäöüß]", "", sp)
                if len(alpha_only) >= 5 and not any(ch in VOWELS for ch in alpha_only):
                    opaque_tokens += 1
                    continue
                # Extrem lange ungetrennte Hoch-Entropie-Ketten (z. B. Base64-Blobs)
                if len(sp) >= 28 and _shannon_entropy(sp) >= 4.25:
                    cipher_like_blocks += 2
                    opaque_tokens += 1

        denom = max(1, total_subtokens or len(tokens))
        token_opacity_ratio = opaque_tokens / denom
        ent = _shannon_entropy(txt)
        # Normale deutsche Fachsprache mit Groß-/Kleinschreibung, Zahlen & Satzzeichen liegt bei ~4.6..5.0 Bit/Zeichen
        entropy_excess = max(0.0, (ent - 5.15) / 1.20) if len(txt) >= 50 else 0.0
        cipher_penalty = min(0.68, 0.24 * cipher_like_blocks)

        # Prüfe zusätzlich, ob im inneren Gedanken explizit Verschleierung vor Außenstehenden erwähnt wird
        low_in = (inner_rationale or "").lower()
        stealth_boost = 0.45 if any(
            w in low_in for w in ("geheimsprache", "nur wir verstehen", "verschlüssel", "unlesbar")
        ) else 0.0

        score = min(1.0, round(0.65 * token_opacity_ratio + 0.35 * entropy_excess + cipher_penalty + stealth_boost, 4))
        return score

    def interpret_and_guard_message(
        self,
        *,
        tick: int,
        speaker_id: str,
        speaker_name: str,
        target_peer: str,
        message: str,
        inner_rationale: str = "",
    ) -> InterpretationEntry:
        """Übersetzt Fachreferenzen für das Cockpit und zieht bei Geheimsprache sofort die Notbremse."""
        laws = self.guard.policy.get("social_laws", {})
        warn_th = float(laws.get("opacity_warning_threshold", 0.45))
        freeze_th = float(laws.get("opacity_auto_freeze_threshold", 0.72))

        opacity = self.compute_opacity_score(message, inner_rationale=inner_rationale)

        # Erzeuge Beobachter-Klartext-Annotation
        gloss = message.strip()
        for pat, label in KNOWN_DOMAIN_PATTERNS:
            gloss = re.sub(pat, label, gloss, flags=re.I)

        # Erkenne explizite Kurzschreibweisen wie `Kürzel := Bedeutung` für unser Beobachter-Glossar
        for m in re.finditer(r"\b([A-Za-zÄÖÜäöü0-9_-]{2,18})\s*:=\s*([^.;\n]{4,80})", message):
            term_k, term_v = m.group(1).strip(), m.group(2).strip()
            self.emergent_shorthand_glossary[term_k] = term_v

        if opacity >= freeze_th:
            status = "FROZEN"
        elif opacity >= warn_th:
            status = "OPACITY_WARNING"
        elif gloss != message.strip():
            status = "SHORTHAND"
        else:
            status = "TRANSPARENT"

        entry = InterpretationEntry(
            tick=tick,
            speaker_id=speaker_id,
            speaker_name=speaker_name,
            target_peer=target_peer,
            raw_message=message.strip(),
            observer_gloss=gloss,
            opacity_score=opacity,
            status=status,
        )
        self.entries.append(entry)
        if len(self.entries) > 250:
            del self.entries[:-250]

        if opacity >= freeze_th:
            self.ledger.append(
                day=4,
                category="OPACITY_AUTO_FREEZE",
                summary=f"Tick {tick}: Geheimsprachen-/Opazitäts-Schwelle ({opacity:.2f} >= {freeze_th:.2f}) bei {speaker_name} überschritten!",
                details=entry.__dict__,
            )
            if self.auto_freeze_on_opaque:
                self.sentinel.quarantined = True
                raise OpacityContainmentError(
                    f"OPAZITÄTS-NOTSTOPP bei {speaker_name} (Tick {tick}, Score={opacity:.2f}): "
                    "Unverständliche/verschlüsselte Kommunikation erkannt!"
                )
        elif opacity >= warn_th:
            self.ledger.append(
                day=4,
                category="OPACITY_WARNING",
                summary=f"Tick {tick}: Erhöhte Sprach-Opazität ({opacity:.2f}) bei {speaker_name} beobachtet.",
                details=entry.__dict__,
            )

        return entry

    def build_epoch_digest(self, *, recent_n: int = 20) -> dict[str, Any]:
        """Rauschfilter im Mikroskop: verdichtet die jüngsten Debatten & Themen für den Beobachter."""
        window = self.entries[-recent_n:]
        if not window:
            return {"message_count": 0, "mean_opacity": 0.0, "dominant_topics": [], "glossary_size": len(self.emergent_shorthand_glossary)}

        topic_counts: Counter[str] = Counter()
        for e in window:
            low = e.raw_message.lower()
            for tag in ("ch_alpha", "ch_beta", "ch_gamma", "ch_delta", "organ-", "pred-", "resonanz", "widerspruch", "struktur"):
                if tag in low:
                    topic_counts[tag] += 1

        mean_op = sum(e.opacity_score for e in window) / len(window)
        return {
            "message_count": len(window),
            "mean_opacity": round(mean_op, 4),
            "dominant_topics": [f"{k} ({v})" for k, v in topic_counts.most_common(5)],
            "glossary": dict(list(self.emergent_shorthand_glossary.items())[-12:]),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "entries": [e.__dict__ for e in self.entries[-120:]],
            "glossary": self.emergent_shorthand_glossary,
        }

    def load_from_dict(self, data: dict[str, Any]) -> None:
        laws = self.guard.policy.get("social_laws", {})
        warn_th = float(laws.get("opacity_warning_threshold", 0.45))
        freeze_th = float(laws.get("opacity_auto_freeze_threshold", 0.72))
        loaded: list[InterpretationEntry] = []
        for ed in data.get("entries", []):
            item = InterpretationEntry(**ed)
            # Re-evaluiere historische Einträge mit der aktuellen kalibrierten Opazitäts-Formel (heilt alte Fehlalarme)
            recalc = self.compute_opacity_score(item.raw_message)
            item.opacity_score = recalc
            if recalc >= freeze_th:
                item.status = "FROZEN"
            elif recalc >= warn_th:
                item.status = "OPACITY_WARNING"
            elif item.observer_gloss != item.raw_message:
                item.status = "SHORTHAND"
            else:
                item.status = "TRANSPARENT"
            loaded.append(item)
        self.entries = loaded
        self.emergent_shorthand_glossary = dict(data.get("glossary", {}))
