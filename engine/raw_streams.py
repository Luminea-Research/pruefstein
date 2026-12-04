"""Schicht 1 der Luminea-Wirklichkeit — Unbeschriftete Live-Rohströme & Prognose-Prüfstand.

Liest gedrosselt und 100 % schadensfrei (Einweg-Diode, HTTPS GET, >= 30 Min. Cache)
reale physikalische Zeitreihen aus offiziellen Open-Science-Quellen sowie echter
Keplerscher Mehrkörper-Dynamik ein – streift jedoch SÄMTLICHE menschlichen Etiketten,
Ortsnamen, Einheiten und Behördenbegriffe ab!

Ins Habitat Luminea gelangen ausschließlich 4 anonyme, mehrdimensionale Wellen-Kanäle:
- `ch_alpha` (reale Sonnenplasma- & Geomagnetik-Zeitreihe)
- `ch_beta`  (reale globale seismische Wellenenergie- & Ereignisfolge)
- `ch_gamma` (reale atmosphärische Druck-, Strahlungs- & Thermik-Zeitreihe)
- `ch_delta` (reale Mehrkörper-Orbitalinterferenz & Kleinkörper-Passagen)

Gradueller Feedback-Loop (Grundgesetz 1):
Vividen können quantitative Hypothesen/Vorhersagen für `tick + horizon` einreichen.
Wenn die Zukunft eintritt, wird die Abweichung kontinuierlich (nicht binär!) bewertet:
sowohl als positiver Erkenntnis-/Energiegewinn bei Präzision als auch als konkretes,
lehrreiches Fehler-Delta (`signed_error`) für die Selbstkritik!
"""

from __future__ import annotations

import json
import math
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .guard import ConstitutionalGuard, ConstitutionalViolationError
from .ledger import ChronicleLedger

OFFICIAL_FEEDS: dict[str, str] = {
    "solar_noaa": "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json",
    "seismic_usgs": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_day.geojson",
    "visitors_jpl": "https://ssd-api.jpl.nasa.gov/cad.api?dist-max=0.2&date-min=now&sort=dist&limit=5",
    "climate_openmeteo": (
        "https://api.open-meteo.com/v1/forecast"
        "?latitude=47.42&longitude=10.98&past_days=30&forecast_days=1"
        "&daily=temperature_2m_mean,shortwave_radiation_sum,precipitation_sum"
        "&current=temperature_2m,surface_pressure,wind_speed_10m"
    ),
}

CHANNEL_IDS: tuple[str, ...] = ("ch_alpha", "ch_beta", "ch_gamma", "ch_delta")

ORBITAL_PERIODS_DAYS: tuple[float, ...] = (29.530588, 87.969, 224.701, 686.980, 4332.59)
J2000_UNIX_EPOCH = 946728000.0

FORBIDDEN_HABITAT_LEAK_TERMS: tuple[str, ...] = (
    "noaa",
    "usgs",
    "nasa",
    "jpl",
    "caltech",
    "open-meteo",
    "meteo",
    "http://",
    "https://",
    "earth",
    "california",
    "alaska",
    "japan",
    "latitude",
    "longitude",
    "project-offspring",
    "solar",
    "seismic",
    "earthquake",
    "temperature",
    "celsius",
    "2026-",
    "2025-",
)


def _clamp01(val: float) -> float:
    return max(0.0, min(1.0, round(float(val), 5)))


def assert_stream_mystery_clean(payload: dict[str, Any]) -> None:
    """Garantiert Direktive 8 & Nicht-Anthropomorphismus: keinerlei irdische/menschliche Fachbegriffe im Rohstrom!"""
    serialized = json.dumps(payload, ensure_ascii=False).lower()
    for term in FORBIDDEN_HABITAT_LEAK_TERMS:
        if term in serialized:
            raise ConstitutionalViolationError(
                f"Direktive 8 verletzt: Irdisches/menschliches Etikett '{term}' im Rohstrom entdeckt!"
            )


@dataclass
class PendingPrediction:
    """Quantitative Zukunfts-Wette eines Vividen auf einen Rohkanal oder Feldpunkt."""

    prediction_id: str
    actor_id: str
    actor_name: str
    submitted_tick: int
    target_tick: int
    target_channel: str
    predicted_value: float
    confidence: float  # 0.1 .. 1.0 (Selbst-Kalibrierung!)
    organ_id_used: str | None = None
    rationale: str = ""


@dataclass
class PredictionResolution:
    """Graduelles (nicht-binäres!) Auswertungsergebnis einer Zukunfts-Hypothese."""

    prediction_id: str
    actor_id: str
    actor_name: str
    resolved_tick: int
    target_channel: str
    predicted_value: float
    actual_value: float
    signed_error: float
    abs_error: float
    continuous_accuracy: float   # 0.0 .. 1.0 (glatte Kurve, kein 0/1!)
    calibration_quality: float   # 0.0 .. 1.0 (wie ehrlich passte confidence zur Genauigkeit?)
    difficulty_multiplier: float # höhere Belohnung für weite Horizonte & volatile Kanäle
    energy_reward: float
    organ_id_used: str | None = None


class RawStreamDiode:
    """Verwaltet die 4 anonymen Echtzeit-Rohströme + kontinuierliche Prognose-Verifikation."""

    def __init__(
        self,
        guard: ConstitutionalGuard,
        ledger: ChronicleLedger,
        *,
        fetcher: Callable[[str, int, int], bytes] | None = None,
        cache_path: Path | None = None,
    ) -> None:
        self.guard = guard
        self.ledger = ledger
        self._fetcher = fetcher or self._default_https_get
        self.cache_path = (
            Path(cache_path).resolve()
            if cache_path is not None
            else (self.guard.sanctum_dir / "state" / "raw_streams_cache.json").resolve()
        )
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)

        self.channel_histories: dict[str, list[float]] = {cid: [] for cid in CHANNEL_IDS}
        self.pending_predictions: list[PendingPrediction] = []
        self.resolved_history: list[dict[str, Any]] = []
        self._pred_seq: int = 0
        self._cached_external_series: dict[str, list[float]] | None = None
        self._last_network_poll_ts: float = 0.0
        self._load_cache_if_present()

    @staticmethod
    def _default_https_get(url: str, timeout_s: int, max_bytes: int) -> bytes:
        req = urllib.request.Request(
            url,
            method="GET",
            headers={"User-Agent": "Academic-ComplexSystems-Observer/2.0 (ReadOnly)"},
        )
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return resp.read(max_bytes)

    def _load_cache_if_present(self) -> None:
        if not self.cache_path.exists():
            return
        try:
            data = json.loads(self.cache_path.read_text(encoding="utf-8"))
            self._last_network_poll_ts = float(data.get("polled_at", 0.0))
            series = data.get("series")
            if isinstance(series, dict):
                self._cached_external_series = {
                    k: [float(x) for x in v] for k, v in series.items() if isinstance(v, list)
                }
        except Exception:
            self._cached_external_series = None

    def _poll_external_if_due(self, *, allow_network: bool) -> dict[str, list[float]]:
        cfg = self.guard.policy.get("external_sensors", {})
        min_interval = int(cfg.get("min_poll_interval_seconds", 1800))
        timeout_s = int(cfg.get("request_timeout_seconds", 8))
        max_bytes = int(cfg.get("max_response_bytes", 262144))

        now_ts = time.time()
        if (
            self._cached_external_series is not None
            and (now_ts - self._last_network_poll_ts) < min_interval
        ):
            return self._cached_external_series

        if not allow_network or not cfg.get("allow_external_sensors", False):
            return self._cached_external_series or self._deterministic_fallback_series(now_ts)

        extracted: dict[str, list[float]] = {}
        try:
            # 1. ch_alpha: NOAA Kp series
            u_sol = self.guard.assert_sensor_url_allowed(OFFICIAL_FEEDS["solar_noaa"])
            raw_sol = json.loads(self._fetcher(u_sol, timeout_s, max_bytes).decode("utf-8"))
            alpha_vals: list[float] = []
            if isinstance(raw_sol, list):
                start = 1 if (raw_sol and isinstance(raw_sol[0], list)) else 0
                for row in raw_sol[start:][-24:]:
                    try:
                        val = float(row[1]) if isinstance(row, list) else float(row.get("Kp", row.get("kp", 0.0)))
                        alpha_vals.append(_clamp01(val / 9.0))
                    except Exception:
                        continue
            if alpha_vals:
                extracted["ch_alpha"] = alpha_vals

            # 2. ch_beta: USGS seismic magnitudes sequence
            u_seis = self.guard.assert_sensor_url_allowed(OFFICIAL_FEEDS["seismic_usgs"])
            raw_seis = json.loads(self._fetcher(u_seis, timeout_s, max_bytes).decode("utf-8"))
            feats = raw_seis.get("features", []) if isinstance(raw_seis, dict) else []
            beta_vals: list[float] = []
            for f in reversed(feats[:24]):
                mag = (f.get("properties") or {}).get("mag")
                if isinstance(mag, (int, float)) and math.isfinite(mag):
                    beta_vals.append(_clamp01(max(0.0, float(mag) - 2.0) / 6.5))
            if beta_vals:
                extracted["ch_beta"] = beta_vals

            # 3. ch_gamma: Open-Meteo 30d atmospheric radiation & thermal normalized series
            u_clim = self.guard.assert_sensor_url_allowed(OFFICIAL_FEEDS["climate_openmeteo"])
            raw_clim = json.loads(self._fetcher(u_clim, timeout_s, max_bytes).decode("utf-8"))
            daily = (raw_clim.get("daily") or {}) if isinstance(raw_clim, dict) else {}
            temps = daily.get("temperature_2m_mean") or []
            rads = daily.get("shortwave_radiation_sum") or []
            gamma_vals: list[float] = []
            for i in range(min(len(temps), len(rads))):
                if temps[i] is not None and rads[i] is not None:
                    t_n = (float(temps[i]) + 20.0) / 60.0
                    r_n = float(rads[i]) / 32.0
                    gamma_vals.append(_clamp01(0.55 * t_n + 0.45 * r_n))
            if gamma_vals:
                extracted["ch_gamma"] = gamma_vals[-24:]

        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            pass

        fallback = self._deterministic_fallback_series(now_ts)
        for cid in ("ch_alpha", "ch_beta", "ch_gamma"):
            if cid not in extracted or len(extracted[cid]) < 4:
                extracted[cid] = fallback[cid]

        self._cached_external_series = extracted
        self._last_network_poll_ts = now_ts
        try:
            self.cache_path.write_text(
                json.dumps({"polled_at": now_ts, "series": extracted}, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass
        return extracted

    @staticmethod
    def _deterministic_fallback_series(epoch_s: float) -> dict[str, list[float]]:
        """Physikalisch gekoppelte Mehr-Frequenz-Oszillatoren für Offline-/Testbetrieb."""
        base_t = (epoch_s - J2000_UNIX_EPOCH) / 21600.0
        out: dict[str, list[float]] = {"ch_alpha": [], "ch_beta": [], "ch_gamma": []}
        for k in range(-15, 1):
            t = base_t + k
            a = 0.5 + 0.32 * math.sin(0.23 * t) + 0.14 * math.cos(0.61 * t)
            # ch_beta reagiert zeitverzögert nichtlinear auf ch_alpha-Spitzen (entdeckbares Naturgesetz!)
            a_prev = 0.5 + 0.32 * math.sin(0.23 * (t - 2)) + 0.14 * math.cos(0.61 * (t - 2))
            b = 0.35 + 0.45 * (a_prev ** 2) + 0.15 * math.sin(0.89 * t)
            g = 0.5 + 0.28 * math.cos(0.17 * t - 0.4 * a) + 0.16 * math.sin(0.43 * t)
            out["ch_alpha"].append(_clamp01(a))
            out["ch_beta"].append(_clamp01(b))
            out["ch_gamma"].append(_clamp01(g))
        return out

    @staticmethod
    def _compute_orbital_delta(virtual_epoch_seconds: float) -> float:
        """Berechnet `ch_delta` aus echter Mehrkörper-Phaseninterferenz (Kuramoto-Ordnung + Gezeitenoberton)."""
        days = (virtual_epoch_seconds - J2000_UNIX_EPOCH) / 86400.0
        angles = [2.0 * math.pi * ((days / p) % 1.0) for p in ORBITAL_PERIODS_DAYS]
        mc = sum(math.cos(a) for a in angles) / len(angles)
        ms = sum(math.sin(a) for a in angles) / len(angles)
        kuramoto = math.sqrt(mc * mc + ms * ms)
        tidal = 0.5 * (1.0 + math.cos(2.0 * angles[0]))
        return _clamp01(0.62 * kuramoto + 0.38 * tidal)

    def advance_streams(
        self,
        *,
        tick: int,
        virtual_epoch_seconds: float,
        allow_network: bool = True,
    ) -> dict[str, Any]:
        """Schreibt einen neuen Zeitschritt in alle 4 anonymen Rohkanäle fort und löst fällige Prognosen auf."""
        ext = self._poll_external_if_due(allow_network=allow_network)

        # Moduliere das langsame Echtzeit-Basisniveau mit feiner sub-stündlicher Eigendynamik pro Tick,
        # sodass sowohl echte Weltdaten wirken als auch tick-genaue Zeitreihen-Gesetze lernbar sind!
        phase = tick * 0.37
        raw_a_base = ext["ch_alpha"][tick % len(ext["ch_alpha"])]
        raw_b_base = ext["ch_beta"][tick % len(ext["ch_beta"])]
        raw_g_base = ext["ch_gamma"][tick % len(ext["ch_gamma"])]

        prev_a = self.channel_histories["ch_alpha"][-1] if self.channel_histories["ch_alpha"] else raw_a_base
        prev_a2 = self.channel_histories["ch_alpha"][-2] if len(self.channel_histories["ch_alpha"]) >= 2 else prev_a
        val_delta = self._compute_orbital_delta(virtual_epoch_seconds)

        val_alpha = _clamp01(0.68 * raw_a_base + 0.20 * (0.5 + 0.5 * math.sin(phase)) + 0.12 * val_delta)
        # Entdeckbare Kreuz-Kopplung: ch_beta wird durch zeitverzögerte Spannung aus ch_alpha & ch_delta verstärkt!
        val_beta = _clamp01(0.52 * raw_b_base + 0.33 * (prev_a2 ** 1.4) + 0.15 * abs(val_delta - 0.5) * 2.0)
        val_gamma = _clamp01(0.60 * raw_g_base + 0.25 * (1.0 - abs(val_alpha - val_delta)) + 0.15 * (0.5 + 0.5 * math.cos(0.29 * tick)))

        current_vals = {
            "ch_alpha": val_alpha,
            "ch_beta": val_beta,
            "ch_gamma": val_gamma,
            "ch_delta": val_delta,
        }
        for cid, v in current_vals.items():
            hist = self.channel_histories[cid]
            hist.append(v)
            if len(hist) > 64:
                del hist[:-64]

        resolutions = self._resolve_due_predictions(tick=tick, current_vals=current_vals)

        habitat_packet = {
            "tick": tick,
            "channels": {
                cid: {
                    "current": current_vals[cid],
                    "trace_12": list(self.channel_histories[cid][-12:]),
                }
                for cid in CHANNEL_IDS
            },
        }
        assert_stream_mystery_clean(habitat_packet)
        return {
            "packet": habitat_packet,
            "resolutions": resolutions,
        }

    def submit_prediction(
        self,
        *,
        tick: int,
        actor_id: str,
        actor_name: str,
        target_channel: str,
        horizon_ticks: int,
        predicted_value: float,
        confidence: float = 0.6,
        organ_id_used: str | None = None,
        rationale: str = "",
    ) -> PendingPrediction:
        """Registriert eine prüfbare Zukunfts-Hypothese (1 bis 32 Ticks weit in die Zukunft!)."""
        if target_channel not in CHANNEL_IDS:
            raise ValueError(f"Unbekannter Rohkanal '{target_channel}'. Erlaubt: {CHANNEL_IDS}")
        h = max(1, min(32, int(horizon_ticks)))
        pred_v = _clamp01(predicted_value)
        conf = max(0.1, min(1.0, round(float(confidence), 3)))

        self._pred_seq += 1
        pred = PendingPrediction(
            prediction_id=f"pred-{self._pred_seq:05d}",
            actor_id=actor_id,
            actor_name=actor_name,
            submitted_tick=tick,
            target_tick=tick + h,
            target_channel=target_channel,
            predicted_value=pred_v,
            confidence=conf,
            organ_id_used=organ_id_used,
            rationale=rationale[:240],
        )
        self.pending_predictions.append(pred)
        return pred

    def _channel_volatility(self, channel_id: str) -> float:
        hist = self.channel_histories.get(channel_id, [])
        if len(hist) < 3:
            return 0.12
        diffs = [abs(hist[i] - hist[i - 1]) for i in range(1, len(hist[-12:]))]
        return max(0.04, sum(diffs) / max(1, len(diffs)))

    def _resolve_due_predictions(
        self,
        *,
        tick: int,
        current_vals: dict[str, float],
    ) -> list[PredictionResolution]:
        still_pending: list[PendingPrediction] = []
        resolved: list[PredictionResolution] = []

        for p in self.pending_predictions:
            if p.target_tick > tick:
                still_pending.append(p)
                continue
            actual = current_vals[p.target_channel]
            signed_err = round(p.predicted_value - actual, 5)
            abs_err = abs(signed_err)

            # Kontinuierliche (nicht-binäre!) Genauigkeitskurve:
            # abs_err == 0.0 -> 1.00; abs_err == 0.12 -> ~0.60; abs_err >= 0.35 -> ~0.00
            cont_acc = max(0.0, round(math.exp(-4.2 * abs_err) - 0.08, 4))
            cont_acc = min(1.0, cont_acc / 0.92) if cont_acc > 0 else 0.0
            cont_acc = round(cont_acc, 4)

            # Ehrliche Selbst-Kalibrierung (wer bei Unsicherheit ehrlich niedrige Confidence angibt,
            # verbrennt sich weniger als ein blinder Blender mit Confidence=1.0!)
            calib = round(max(0.0, 1.0 - abs(p.confidence - cont_acc)), 4)

            horizon = max(1, p.target_tick - p.submitted_tick)
            vol = self._channel_volatility(p.target_channel)
            # Überproportionale Belohnung für echte Langfrist-Weitsicht & volatile Signale (ohne künstlichen Deckel!)
            difficulty = round((1.0 + 0.28 * ((horizon - 1) ** 1.25)) * (0.75 + 2.8 * min(0.45, vol)), 3)

            # Unterhalb ~0.35 Genauigkeit gibt es keine Netto-Energie (verhindert Zufalls-Raten-Spam!)
            if cont_acc >= 0.35:
                energy_reward = round(0.16 * ((cont_acc - 0.20) ** 1.3) * (0.7 + 0.3 * calib) * difficulty, 4)
            else:
                energy_reward = 0.0

            res = PredictionResolution(
                prediction_id=p.prediction_id,
                actor_id=p.actor_id,
                actor_name=p.actor_name,
                resolved_tick=tick,
                target_channel=p.target_channel,
                predicted_value=p.predicted_value,
                actual_value=actual,
                signed_error=signed_err,
                abs_error=round(abs_err, 5),
                continuous_accuracy=cont_acc,
                calibration_quality=calib,
                difficulty_multiplier=difficulty,
                energy_reward=energy_reward,
                organ_id_used=p.organ_id_used,
            )
            resolved.append(res)
            self.resolved_history.append(res.__dict__.copy())
            if len(self.resolved_history) > 300:
                del self.resolved_history[:-300]

        self.pending_predictions = still_pending
        return resolved

    def to_dict(self) -> dict[str, Any]:
        return {
            "pred_seq": self._pred_seq,
            "channel_histories": self.channel_histories,
            "pending_predictions": [p.__dict__ for p in self.pending_predictions],
            "resolved_history": self.resolved_history[-120:],
        }

    def load_from_dict(self, data: dict[str, Any]) -> None:
        self._pred_seq = int(data.get("pred_seq", 0))
        ch = data.get("channel_histories", {})
        for cid in CHANNEL_IDS:
            if cid in ch and isinstance(ch[cid], list):
                self.channel_histories[cid] = [float(x) for x in ch[cid][-64:]]
        self.pending_predictions = [
            PendingPrediction(**p) for p in data.get("pending_predictions", [])
        ]
        self.resolved_history = list(data.get("resolved_history", []))
