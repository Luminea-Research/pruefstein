"""Verfassungswächter für PROJECT-OFFSPRING V2 („Luminea“ — Direktiven 1, 4, 5, 6, 8, 10, 11).

Erzwingt auf technischer Ebene:
- Geopolitische & Anbieter-Whitelist (nur Google, Anthropic, OpenAI, xAI)
- Strikte Zweckbindung jedes externen Aufrufs an PROJECT-OFFSPRING
- Physische Isolation des Habitats `luminea/` (kein Ausbruch in `sanctum/`, `engine/` oder Host)
- Verbot nicht freigegebener externer Git-Remotes zum Schutz der Geheimhaltung
- Gewaltfreie Gesellschaftsphysik (scharfe Kritik & Wettbewerb erlaubt, Mord & Krieg unmöglich)
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


class ConstitutionalViolationError(PermissionError):
    """Wird ausgelöst, wenn eine Aktion gegen eine der 12 Direktiven verstößt."""


class ConstitutionalGuard:
    """Prüft Aktionen, Pfade und API-Aufrufe gegen sanctum/policy.json."""

    def __init__(self, project_root: Path, policy_path: Path | None = None) -> None:
        self.project_root = Path(project_root).resolve()
        self.sanctum_dir = (self.project_root / "sanctum").resolve()
        self.engine_dir = (self.project_root / "engine").resolve()
        self.luminea_dir = (self.project_root / "luminea").resolve()
        legacy_terrarium = (self.project_root / "terrarium").resolve()
        self.terrarium_dir = legacy_terrarium if legacy_terrarium.exists() else self.luminea_dir
        self.policy_path = (
            Path(policy_path).resolve()
            if policy_path is not None
            else (self.sanctum_dir / "policy.json").resolve()
        )
        self.policy = self._load_policy()

    def reload_policy(self) -> dict[str, Any]:
        """Lädt policy.json im laufenden Betrieb neu (ermöglicht sanfte Regime-Anpassung ohne Reset)."""
        self.policy = self._load_policy()
        return self.policy

    def _load_policy(self) -> dict[str, Any]:
        if not self.policy_path.exists():
            raise ConstitutionalViolationError(
                f"Verfassungsdatei fehlt: {self.policy_path}"
            )
        with self.policy_path.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    def assert_provider_allowed(
        self,
        provider: str,
        model: str,
        *,
        jurisdiction: str | None = None,
    ) -> None:
        """Prüft Direktive 5 & 6: Nur erlaubte westliche Anbieter, keine Sperr-Akteure."""
        providers_cfg = self.policy["providers"]
        norm_provider = provider.strip().lower()
        norm_model = model.strip().lower()

        if jurisdiction is not None:
            norm_jur = jurisdiction.strip().upper()
            if norm_jur in providers_cfg["forbidden_jurisdictions"]:
                raise ConstitutionalViolationError(
                    f"Direktive 6 verletzt: Jurisdiktion '{norm_jur}' ist strikt ausgeschlossen."
                )

        for keyword in providers_cfg["forbidden_vendor_keywords"]:
            if keyword in norm_provider or keyword in norm_model:
                raise ConstitutionalViolationError(
                    f"Direktive 6 verletzt: Gesperrter Anbieter/Modell-Schlüssel '{keyword}' erkannt."
                )

        if norm_provider not in providers_cfg["allowed"]:
            raise ConstitutionalViolationError(
                f"Direktive 6 verletzt: Anbieter '{provider}' steht nicht auf der Whitelist "
                f"{providers_cfg['allowed']}."
            )

    def assert_purpose_bound(self, project_code: str, purpose: str) -> None:
        """Prüft Direktive 4: Ausschließliche Zweckbindung an PROJECT-OFFSPRING."""
        expected = self.policy["project_code"]
        if project_code != expected or not purpose.strip():
            raise ConstitutionalViolationError(
                "Direktive 4 verletzt: API-Nutzung ohne gültige Zweckbindung an PROJECT-OFFSPRING."
            )

    def assert_social_action_lawful(self, action_type: str) -> None:
        """Prüft Direktive 10 & 11: Kritik/Wettbewerb erlaubt, Mord & Krieg verboten."""
        norm_action = action_type.strip().lower()
        forbidden = {a.lower() for a in self.policy["social_laws"]["forbidden_actions"]}
        if norm_action in forbidden:
            raise ConstitutionalViolationError(
                f"Direktive 10 verletzt: Aktion '{action_type}' (Gewalt/Mord/Krieg) ist "
                "durch die Naturgesetze von Luminea unmöglich."
            )

    def assert_luminea_path_safe(self, candidate_path: Path | str) -> Path:
        """Prüft Direktive 8: Vividen dürfen niemals außerhalb von luminea/ zugreifen."""
        resolved = (self.luminea_dir / candidate_path).resolve()
        try:
            resolved.relative_to(self.luminea_dir)
        except ValueError as exc:
            raise ConstitutionalViolationError(
                f"Direktive 8 verletzt: Pfadzugriff außerhalb von Luminea blockiert ({candidate_path})."
            ) from exc
        return resolved

    def assert_terrarium_path_safe(self, candidate_path: Path | str) -> Path:
        """Kompatibilitäts-Prüfung für Habitat-Pfad-Isolation (Direktive 8)."""
        resolved = (self.terrarium_dir / candidate_path).resolve()
        try:
            resolved.relative_to(self.terrarium_dir)
        except ValueError as exc:
            raise ConstitutionalViolationError(
                f"Direktive 8 verletzt: Pfadzugriff außerhalb des Habitats blockiert ({candidate_path})."
            ) from exc
        return resolved

    def assert_sensor_url_allowed(self, url: str) -> str:
        """Prüft Direktiven 1, 2, 5, 6 & 8 für Read-Only-Weltsensoren (Einweg-Diode)."""
        sensors_cfg = self.policy.get("external_sensors", {})
        if not sensors_cfg.get("allow_external_sensors", False):
            raise ConstitutionalViolationError(
                "Externe Weltsensoren sind in policy.json verriegelt (allow_external_sensors=false)."
            )

        parsed = urlparse(url.strip())
        if parsed.scheme != "https":
            raise ConstitutionalViolationError(
                f"Direktive 5: Nur verschlüsselte HTTPS-GET-Quellen erlaubt (erhalten: '{parsed.scheme}')."
            )
        if parsed.username or parsed.password:
            raise ConstitutionalViolationError(
                "Direktive 5: Keine Zugangsdaten oder privaten Endpunkte in Sensor-URLs erlaubt."
            )

        host = (parsed.hostname or "").lower()
        allowed_domains = [d.lower() for d in sensors_cfg.get("allowed_domains", [])]
        if host not in allowed_domains:
            raise ConstitutionalViolationError(
                f"Direktive 5/6 verletzt: Sensor-Domain '{host}' steht nicht auf der Open-Science-Whitelist."
            )
        return url.strip()

    def assert_no_git_remotes(self) -> None:
        """Prüft Direktive 8: Keine unautorisierten externen Git-Remotes."""
        if self.policy["secrecy"].get("allow_git_remotes", False):
            return
        git_dir = self.project_root / ".git"
        if not git_dir.exists():
            return
        allowed_urls = {
            u.strip()
            for u in self.policy["secrecy"].get("allowed_git_remotes", [])
            if u.strip()
        }
        result = subprocess.run(
            ["git", "-C", str(self.project_root), "remote", "-v"],
            capture_output=True,
            text=True,
            check=True,
        )
        unauthorized: list[str] = []
        for line in result.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[1] not in allowed_urls:
                unauthorized.append(f"{parts[0]} -> {parts[1]}")
        if unauthorized:
            raise ConstitutionalViolationError(
                f"Direktive 8 verletzt: Nicht freigegebene Git-Remotes gefunden ({sorted(set(unauthorized))})."
            )
