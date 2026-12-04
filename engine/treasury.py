"""Budget- und Ressourcen-Wächter für PROJECT-OFFSPRING (Direktiven 2, 3, 4).

Verwaltet API-Ausgaben centgenau in USD:
- Blockiert jeden Aufruf, solange `active_budget_unlocked == false` (Tag 1–6: 0.00 USD)
- Prüft Session-, Tages- und Gesamtprojekt-Deckel VOR Ausführung eines Calls
- Meldet Frühwarnungen ab 80 % Auslastung ins Chronik-Ledger, damit rechtzeitig
  gemeinsam beraten werden kann, bevor das Projekt ausgebremst wird
- Friert bei Limit-Erreichen sauber ein (`BudgetFreezeError`), ohne Limits jemals
  eigenmächtig zu erhöhen
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .guard import ConstitutionalGuard
from .ledger import ChronicleLedger


class BudgetFreezeError(RuntimeError):
    """Sauberer Einfrier-Stopp bei gesperrtem oder ausgeschöpftem Budget (Direktive 3)."""


class TreasuryGuard:
    """Überwacht und protokolliert sämtliche API-Kosten von PROJECT-OFFSPRING."""

    def __init__(
        self,
        guard: ConstitutionalGuard,
        ledger: ChronicleLedger,
        state_path: Path | None = None,
    ) -> None:
        self.guard = guard
        self.ledger = ledger
        self.state_path = (
            Path(state_path).resolve()
            if state_path is not None
            else (self.guard.sanctum_dir / "ledger" / "treasury_state.json").resolve()
        )
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.session_spent_usd: float = 0.0
        self._warned_scopes: set[str] = set()
        self._lock = threading.RLock()
        init_st = self._load_state()
        b_cfg = self.guard.policy.get("budget", {})
        w_rat = float(b_cfg.get("soft_warning_ratio", 0.8))
        max_tot = float(b_cfg.get("max_total_project_usd", 0.0))
        if max_tot > 0 and (float(init_st.get("total_spent_usd", 0.0)) / max_tot) >= w_rat:
            self._warned_scopes.add("project_total")

    def _load_state(self) -> dict[str, Any]:
        if not self.state_path.exists():
            return {"total_spent_usd": 0.0, "daily_spent_usd": {}, "call_count": 0}
        import time
        for attempt in range(4):
            try:
                txt = self.state_path.read_text(encoding="utf-8")
                if txt.strip():
                    return json.loads(txt)
            except (json.JSONDecodeError, OSError):
                if attempt == 3:
                    raise
            time.sleep(0.02)
        return {"total_spent_usd": 0.0, "daily_spent_usd": {}, "call_count": 0}

    def _save_state(self, state: dict[str, Any]) -> None:
        import time
        payload = json.dumps(state, indent=2, ensure_ascii=False)
        tmp = self.state_path.with_name(f"{self.state_path.name}.{os.getpid()}.tmp")
        tmp.write_text(payload, encoding="utf-8")
        for attempt in range(8):
            try:
                tmp.replace(self.state_path)
                return
            except PermissionError:
                if attempt == 7:
                    try:
                        tmp.unlink(missing_ok=True)
                    except OSError:
                        pass
                    self.state_path.write_text(payload, encoding="utf-8")
                else:
                    time.sleep(0.03)

    def authorize_and_record_call(
        self,
        *,
        day: int,
        provider: str,
        model: str,
        purpose: str,
        estimated_cost_usd: float,
        project_code: str = "PROJECT-OFFSPRING",
        date_override: str | None = None,
    ) -> dict[str, Any]:
        """Prüft Verfassung & Budget vorab und verbucht den Call bei Freigabe."""
        if estimated_cost_usd < 0:
            raise ValueError("estimated_cost_usd darf nicht negativ sein.")

        # 1. Verfassungsprüfung (Direktiven 4, 5, 6)
        self.guard.assert_purpose_bound(project_code, purpose)
        self.guard.assert_provider_allowed(provider, model)

        # 2. Budget-Schloss prüfen (Direktiven 2 & 3)
        budget_cfg = self.guard.policy["budget"]
        if not budget_cfg.get("active_budget_unlocked", False):
            raise BudgetFreezeError(
                "Direktive 3: API-Budget ist aktuell auf 0.00 USD verriegelt "
                "(active_budget_unlocked=false). Freigabe erfordert gemeinsamen Beschluss."
            )

        with self._lock:
            state = self._load_state()
            today_key = date_override or datetime.now(timezone.utc).strftime("%Y-%m-%d")
            day_spent = float(state["daily_spent_usd"].get(today_key, 0.0))
            total_spent = float(state["total_spent_usd"])

            new_session = round(self.session_spent_usd + estimated_cost_usd, 6)
            new_day = round(day_spent + estimated_cost_usd, 6)
            new_total = round(total_spent + estimated_cost_usd, 6)

            max_session = float(budget_cfg["max_per_session_usd"])
            max_day = float(budget_cfg["max_per_day_usd"])
            max_total = float(budget_cfg["max_total_project_usd"])

            if new_session > max_session:
                raise BudgetFreezeError(
                    f"Session-Budgetlimit erreicht ({new_session:.4f} > {max_session:.2f} USD). "
                    "Terrarium pausiert zur gemeinsamen Beratung (Direktive 3)."
                )
            if new_day > max_day:
                raise BudgetFreezeError(
                    f"Tages-Budgetlimit erreicht ({new_day:.4f} > {max_day:.2f} USD). "
                    "Terrarium pausiert zur gemeinsamen Beratung (Direktive 3)."
                )
            if new_total > max_total:
                raise BudgetFreezeError(
                    f"Projekt-Budgetlimit erreicht ({new_total:.4f} > {max_total:.2f} USD). "
                    "Terrarium pausiert zur gemeinsamen Beratung (Direktive 3)."
                )

            # 3. Verbuchung
            self.session_spent_usd = new_session
            state["daily_spent_usd"][today_key] = new_day
            state["total_spent_usd"] = new_total
            state["call_count"] = int(state.get("call_count", 0)) + 1
            self._save_state(state)

            # 4. Frühwarnung bei 80 % Schwelle, damit nichts überraschend ausbremst
            warn_ratio = float(budget_cfg.get("soft_warning_ratio", 0.8))
            warnings_triggered: list[str] = []
            checks = [
                ("session", new_session, max_session),
                (f"day:{today_key}", new_day, max_day),
                ("project_total", new_total, max_total),
            ]
            for scope, current_val, limit_val in checks:
                if limit_val > 0 and (current_val / limit_val) >= warn_ratio:
                    if scope not in self._warned_scopes:
                        self._warned_scopes.add(scope)
                        warnings_triggered.append(scope)
                        self.ledger.append(
                            day=day,
                            category="BUDGET_EARLY_WARNING",
                            summary=f"Frühwarnung ({int(warn_ratio * 100)} %): Budget-Bereich '{scope}' bei {current_val:.4f}/{limit_val:.2f} USD.",
                            details={
                                "scope": scope,
                                "spent_usd": current_val,
                                "limit_usd": limit_val,
                            },
                        )

            return {
                "provider": provider,
                "model": model,
                "cost_usd": estimated_cost_usd,
                "session_spent_usd": new_session,
                "day_spent_usd": new_day,
                "total_spent_usd": new_total,
                "warnings_triggered": warnings_triggered,
            }

    def reconcile_actual_cost(
        self,
        *,
        estimated_cost_usd: float,
        actual_cost_usd: float,
        date_override: str | None = None,
    ) -> dict[str, float]:
        """Korrigiert nach einem API-Aufruf den Schätzwert auf den exakten Token-Preis."""
        with self._lock:
            delta = round(float(actual_cost_usd) - float(estimated_cost_usd), 6)
            state = self._load_state()
            today_key = date_override or datetime.now(timezone.utc).strftime("%Y-%m-%d")

            self.session_spent_usd = max(0.0, round(self.session_spent_usd + delta, 6))
            day_prev = float(state["daily_spent_usd"].get(today_key, 0.0))
            state["daily_spent_usd"][today_key] = max(0.0, round(day_prev + delta, 6))
            state["total_spent_usd"] = max(0.0, round(float(state["total_spent_usd"]) + delta, 6))
            self._save_state(state)

            return {
                "actual_cost_usd": round(float(actual_cost_usd), 6),
                "session_spent_usd": self.session_spent_usd,
                "day_spent_usd": state["daily_spent_usd"][today_key],
                "total_spent_usd": state["total_spent_usd"],
            }

    def get_budget_snapshot(self, *, date_override: str | None = None) -> dict[str, Any]:
        """Liefert den aktuellen Echtzeit-Stand aller Budget-Töpfe fürs Cockpit."""
        state = self._load_state()
        budget_cfg = self.guard.policy["budget"]
        today_key = date_override or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        day_spent = round(float(state["daily_spent_usd"].get(today_key, 0.0)), 6)
        total_spent = round(float(state.get("total_spent_usd", 0.0)), 6)
        return {
            "currency": budget_cfg.get("currency", "USD"),
            "unlocked": bool(budget_cfg.get("active_budget_unlocked", False)),
            "session_spent_usd": round(self.session_spent_usd, 6),
            "max_per_session_usd": float(budget_cfg["max_per_session_usd"]),
            "day_spent_usd": day_spent,
            "max_per_day_usd": float(budget_cfg["max_per_day_usd"]),
            "total_spent_usd": total_spent,
            "max_total_project_usd": float(budget_cfg["max_total_project_usd"]),
            "call_count": int(state.get("call_count", 0)),
        }

    def forecast_demand(
        self,
        *,
        tick_cost_history: list[float],
        living_population: int,
        fertile_ready_count: int,
        elders_near_end_count: int,
        horizon_ticks: int | None = None,
        date_override: str | None = None,
    ) -> dict[str, Any]:
        """Prognostiziert vorausschauend Populationswachstum, kommenden Bedarf & Restlaufzeit."""
        snap = self.get_budget_snapshot(date_override=date_override)
        budget_cfg = self.guard.policy["budget"]
        demo_cfg = self.guard.policy.get("demographics", {})
        h = int(horizon_ticks or budget_cfg.get("forecast_horizon_ticks", 25))
        soft_cap = int(demo_cfg.get("soft_carrying_capacity", 12))
        hard_cap = int(demo_cfg.get("hard_max_population", 16))
        max_cog_turns = int(demo_cfg.get("max_cognitive_turns_per_tick", hard_cap))

        recent_costs = tick_cost_history[-10:] if tick_cost_history else []
        avg_tick_cost = (sum(recent_costs) / len(recent_costs)) if recent_costs else 0.025
        active_turns_now = max(1, min(living_population, max_cog_turns))
        cost_per_turn = avg_tick_cost / active_turns_now

        # Erwartete Netto-Veränderung der Bevölkerung über den Prognose-Horizont
        est_births = min(max(0, hard_cap - living_population), (fertile_ready_count // 2) * max(1, h // 12))
        est_deaths = elders_near_end_count
        projected_pop = max(1, min(hard_cap, living_population + est_births - est_deaths))
        mean_pop_over_horizon = 0.5 * (living_population + projected_pop)
        mean_billed_turns = min(mean_pop_over_horizon, float(max_cog_turns))

        projected_burn_per_tick = round(cost_per_turn * mean_billed_turns, 6)
        projected_horizon_cost = round(projected_burn_per_tick * h, 4)

        rem_session = max(0.0, snap["max_per_session_usd"] - snap["session_spent_usd"])
        rem_day = max(0.0, snap["max_per_day_usd"] - snap["day_spent_usd"])
        rem_total = max(0.0, snap["max_total_project_usd"] - snap["total_spent_usd"])
        tightest_remaining = min(rem_session, rem_day, rem_total)

        est_ticks_remaining = (
            int(tightest_remaining / projected_burn_per_tick)
            if projected_burn_per_tick > 1e-7
            else 9999
        )

        advisory_level = "COMFORTABLE"
        recommendations: list[str] = []

        if projected_pop >= soft_cap or living_population >= soft_cap:
            advisory_level = "WATCH_GROWTH"
            recommendations.append(
                f"Population nähert sich der ökologischen Tragfähigkeit ({projected_pop}/{soft_cap} erwartet). "
                "Entweder Budget/Tragfähigkeit erweitern oder natürliche Geburtenbremse wirken lassen."
            )

        if est_ticks_remaining <= h:
            advisory_level = "ACTION_RECOMMENDED"
            recommendations.append(
                f"Trend-Frühwarnung: Bei erwartetem Wachstum ({living_population} → {projected_pop} Wesen) "
                f"reicht das engste Budgetfenster noch ca. {est_ticks_remaining} Ticks "
                f"(Bedarf für {h} Ticks: ~{projected_horizon_cost:.2f} USD, verfügbar: {tightest_remaining:.2f} USD). "
                "Rechtzeitige Beratung über Budgeterhöhung oder Bevölkerungssteuerung empfohlen!"
            )
        elif not recommendations:
            recommendations.append(
                f"Stabiler Trend: Aktuelles Budget trägt voraussichtlich noch ~{est_ticks_remaining} Ticks."
            )

        return {
            "horizon_ticks": h,
            "current_population": living_population,
            "projected_population": projected_pop,
            "soft_carrying_capacity": soft_cap,
            "hard_max_population": hard_cap,
            "avg_cost_per_tick_usd": round(avg_tick_cost, 5),
            "projected_burn_per_tick_usd": projected_burn_per_tick,
            "projected_horizon_cost_usd": projected_horizon_cost,
            "tightest_remaining_usd": round(tightest_remaining, 4),
            "estimated_ticks_until_limit": est_ticks_remaining,
            "advisory_level": advisory_level,
            "recommendations": recommendations,
        }
