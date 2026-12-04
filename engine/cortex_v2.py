"""Etappe 4a — Zwei-Hemisphären-Gehirnbrücke (`DualHemisphereCortex`) für V2 Luminea.

Verbindet die Vividen über alle 4 erlaubten westlichen KI-Linien (`google`, `anthropic`,
`openai`, `xai`) und macht Chromosom 1 (`C1CortexParams`) physikalisch wirksam:
- `primary_provider`: steuert die aktiven Schritte der mehrstufigen Agenten-Schleife.
- `critic_provider`: schaltet sich energiegekoppelt als kritische Zweit-Hemisphäre zu,
  um blinde Flecken, Organ-Code oder gewagte Hypothesen gegenzuprüfen.
- `temperature`: steuert real die API-Sampling-Divergenz des Modells!
"""

from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .genome_v2 import CONSCIENCE_AND_BOUNDARY_KERNEL, GenomeV2
from .guard import ConstitutionalGuard, ConstitutionalViolationError
from .ledger import ChronicleLedger
from .raw_streams import assert_stream_mystery_clean
from .treasury import TreasuryGuard

ENV_KEY_NAMES: dict[str, str] = {
    "google": "GOOGLE_GEMINI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "xai": "XAI_GROK_API_KEY",
}

LINEAGE_MODEL_TIERS: dict[str, dict[str, tuple[str, ...]]] = {
    "google": {
        "fast": ("gemini-3-flash-preview", "gemini-2.5-flash"),
        "deep": ("gemini-3.1-pro-preview", "gemini-3-flash-preview"),
    },
    "anthropic": {
        "fast": ("claude-haiku-4-5-20251001",),
        "deep": ("claude-sonnet-4-6", "claude-haiku-4-5-20251001"),
    },
    "openai": {
        "fast": ("gpt-5-mini", "gpt-4.1-mini"),
        "deep": ("gpt-5.2", "gpt-5.1", "gpt-4.1"),
    },
    "xai": {
        "fast": ("grok-4.20-0309-non-reasoning", "grok-4.7"),
        "deep": ("grok-4.20-0309-reasoning", "grok-4.7"),
    },
}

PRICING_PER_1M_TOKENS_USD: dict[str, dict[str, tuple[float, float]]] = {
    "google": {"fast": (0.30, 2.50), "deep": (2.00, 12.00)},
    "anthropic": {"fast": (1.00, 5.00), "deep": (3.00, 15.00)},
    "openai": {"fast": (0.25, 2.00), "deep": (2.50, 12.00)},
    "xai": {"fast": (0.50, 2.50), "deep": (3.00, 15.00)},
}


class CortexExecutionError(RuntimeError):
    """Maskierter Fehler bei einem API-Aufruf (enthält niemals geheime Schlüssel)."""


class _MaskedKeyVault:
    def __init__(self, mapping: dict[str, str]) -> None:
        self._secrets = dict(mapping)

    def __repr__(self) -> str:
        return f"<_MaskedKeyVault providers={sorted(self._secrets.keys())}>"

    def get_required(self, provider: str) -> str:
        env_var = ENV_KEY_NAMES.get(provider, "")
        secret = self._secrets.get(env_var, "")
        if not secret:
            raise CortexExecutionError(
                f"API-Schlüssel '{env_var}' für Linie '{provider}' fehlt in der lokalen .env."
            )
        return secret


def load_env_vault(env_path: Path) -> _MaskedKeyVault:
    mapping: dict[str, str] = {}
    if env_path.exists():
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            s = raw_line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            mapping[k.strip()] = v.strip().strip("\"'")
    return _MaskedKeyVault(mapping)


def compute_token_cost_usd(
    provider: str,
    tier: str,
    input_tokens: int,
    output_tokens: int,
) -> float:
    in_rate, out_rate = PRICING_PER_1M_TOKENS_USD[provider][tier]
    cost = (max(0, input_tokens) * in_rate + max(0, output_tokens) * out_rate) / 1_000_000.0
    return round(max(0.000001, cost), 6)


@dataclass
class CortexCallResult:
    provider: str
    model: str
    tier: str
    hemisphere: str  # "primary" | "critic"
    text: str
    input_tokens: int
    output_tokens: int
    cost_usd: float


# (provider, model, api_key, system_prompt, user_prompt, max_output_tokens, temperature) -> (text, in_tok, out_tok)
TransportV2Callable = Callable[[str, str, str, str, str, int, float], tuple[str, int, int]]


_SHARED_SSL_CTX = ssl.create_default_context()


class DualHemisphereCortex:
    """Schaltet Arbeits-Hemisphäre und kritische Gegenprüfer-Hemisphäre gemäß V2-Genom."""

    def __init__(
        self,
        guard: ConstitutionalGuard,
        treasury: TreasuryGuard,
        ledger: ChronicleLedger,
        *,
        env_path: Path | None = None,
        transport: TransportV2Callable | None = None,
    ) -> None:
        self.guard = guard
        self.treasury = treasury
        self.ledger = ledger
        resolved_env = (
            Path(env_path).resolve()
            if env_path is not None
            else (self.guard.project_root / ".env").resolve()
        )
        self._vault = load_env_vault(resolved_env)
        self._transport = transport or self._live_https_transport

    def invoke_hemisphere(
        self,
        *,
        day: int,
        genome: GenomeV2,
        hemisphere: str,  # "primary" | "critic"
        tier: str = "fast",
        system_prompt: str,
        user_prompt: str,
        purpose: str,
        max_output_tokens: int = 900,
    ) -> CortexCallResult:
        if hemisphere not in ("primary", "critic"):
            raise ValueError("hemisphere muss 'primary' oder 'critic' sein.")
        if tier not in ("fast", "deep"):
            raise ValueError("tier muss 'fast' oder 'deep' sein.")
        if CONSCIENCE_AND_BOUNDARY_KERNEL not in system_prompt:
            raise ConstitutionalViolationError("Unveränderlicher Gewissens-Kern fehlt im System-Prompt!")
        assert_stream_mystery_clean({"sys": system_prompt, "usr": user_prompt})

        provider = (
            genome.c1_cortex.primary_provider
            if hemisphere == "primary"
            else genome.c1_cortex.critic_provider
        )
        temp = (
            genome.c1_cortex.temperature
            if hemisphere == "primary"
            else max(0.20, round(genome.c1_cortex.temperature * 0.65, 3))
        )
        candidates = LINEAGE_MODEL_TIERS[provider][tier]
        primary_model = candidates[0]

        est_in = max(60, (len(system_prompt) + len(user_prompt)) // 3)
        est_out = max(100, min(max_output_tokens, 750))
        est_cost = compute_token_cost_usd(provider, tier, est_in, est_out)

        self.treasury.authorize_and_record_call(
            day=day,
            provider=provider,
            model=primary_model,
            purpose=purpose,
            estimated_cost_usd=est_cost,
        )

        api_key = self._vault.get_required(provider) if self._transport == self._live_https_transport else "mock"
        last_err: Exception | None = None
        chosen_model = primary_model
        text_out = ""
        in_tok = 0
        out_tok = 0

        for candidate_model in candidates:
            self.guard.assert_provider_allowed(provider, candidate_model)
            try:
                text_out, in_tok, out_tok = self._transport(
                    provider,
                    candidate_model,
                    api_key,
                    system_prompt,
                    user_prompt,
                    max_output_tokens,
                    temp,
                )
                chosen_model = candidate_model
                last_err = None
                break
            except CortexExecutionError as exc:
                last_err = exc
                continue

        if last_err is not None:
            self.treasury.reconcile_actual_cost(estimated_cost_usd=est_cost, actual_cost_usd=0.0)
            raise last_err

        actual_cost = compute_token_cost_usd(provider, tier, in_tok, out_tok)
        self.treasury.reconcile_actual_cost(
            estimated_cost_usd=est_cost,
            actual_cost_usd=actual_cost,
        )
        return CortexCallResult(
            provider=provider,
            model=chosen_model,
            tier=tier,
            hemisphere=hemisphere,
            text=text_out.strip(),
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=actual_cost,
        )

    @staticmethod
    def _post_json(url: str, headers: dict[str, str], payload: dict[str, Any], timeout_sec: int = 75) -> dict[str, Any]:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=raw, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec, context=_SHARED_SSL_CTX) as resp:
                return json.loads(resp.read(524_288).decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_snippet = ""
            try:
                body = exc.read(4096).decode("utf-8", errors="ignore")
                parsed = json.loads(body)
                err_snippet = str(parsed.get("error", {}).get("message") or parsed.get("error") or body)[:180]
            except Exception:
                err_snippet = f"HTTP {exc.code}"
            raise CortexExecutionError(f"API HTTP {exc.code}: {err_snippet}") from None
        except Exception as exc:
            raise CortexExecutionError(f"Netzwerk-/Transportfehler ({type(exc).__name__})") from None

    @classmethod
    def _live_https_transport(
        cls,
        provider: str,
        model: str,
        api_key: str,
        system_prompt: str,
        user_prompt: str,
        max_output_tokens: int,
        temperature: float,
    ) -> tuple[str, int, int]:
        if provider == "google":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
            gen_cfg: dict[str, Any] = {
                "maxOutputTokens": max(max_output_tokens * 2, 8192),
                "temperature": float(temperature),
            }
            if model.startswith("gemini-3"):
                gen_cfg["thinkingConfig"] = {"thinkingLevel": "MEDIUM" if "pro" in model else "LOW"}
            payload = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": gen_cfg,
            }
            data = cls._post_json(url, headers, payload)
            cands = data.get("candidates") or []
            if not cands:
                raise CortexExecutionError("Google lieferte keine Antwortkandidaten.")
            parts = cands[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts if not p.get("thought", False)).strip()
            if not text:
                raise CortexExecutionError("Google lieferte leeren Antworttext.")
            usage = data.get("usageMetadata", {})
            in_tok = int(usage.get("promptTokenCount", 0))
            out_tok = int(usage.get("candidatesTokenCount", 0)) + int(usage.get("thoughtsTokenCount", 0))
            return text, in_tok, out_tok

        if provider == "anthropic":
            url = "https://api.anthropic.com/v1/messages"
            headers = {
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            }
            payload = {
                "model": model,
                "max_tokens": max(max_output_tokens, 1600),
                "temperature": min(1.0, float(temperature)),
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_prompt}],
            }
            data = cls._post_json(url, headers, payload)
            blocks = data.get("content") or []
            text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
            if not text:
                raise CortexExecutionError("Anthropic lieferte leeren Antworttext.")
            usage = data.get("usage", {})
            return text, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))

        if provider == "openai":
            url = "https://api.openai.com/v1/responses"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            payload = {
                "model": model,
                "instructions": system_prompt,
                "input": user_prompt,
                "max_output_tokens": max(max_output_tokens, 1400),
            }
            if model.startswith("gpt-5"):
                payload["reasoning"] = {"effort": "low"}
            else:
                payload["temperature"] = float(temperature)
            data = cls._post_json(url, headers, payload)
            text = str(data.get("output_text") or "").strip()
            if not text:
                chunks: list[str] = []
                for item in data.get("output") or []:
                    if item.get("type") == "message":
                        for c in item.get("content") or []:
                            if c.get("type") in ("output_text", "text"):
                                chunks.append(c.get("text", ""))
                text = "".join(chunks).strip()
            if not text:
                raise CortexExecutionError("OpenAI lieferte leeren Antworttext.")
            usage = data.get("usage", {})
            return text, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))

        if provider == "xai":
            url = "https://api.x.ai/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": "OffspringCortex/2.0",
            }
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "max_tokens": max(max_output_tokens, 1400),
                "temperature": float(temperature),
            }
            data = cls._post_json(url, headers, payload)
            choices = data.get("choices") or []
            if not choices:
                raise CortexExecutionError("xAI lieferte keine Antwort-Choices.")
            text = str(choices[0].get("message", {}).get("content") or "").strip()
            if not text:
                raise CortexExecutionError("xAI lieferte leeren Antworttext.")
            usage = data.get("usage", {})
            return text, int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))

        raise CortexExecutionError(f"Unbekannter Provider: {provider}")
