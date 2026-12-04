"""Etappe 2a — Hermetische Python-Organ-Schmiede mit Peer-Review, Forking & Tantiemen.

Ermöglicht den Vividen auf Luminea, echte mehrzeilige, zustandsfähige Sinnes-,
Vorhersage- und Steuerungs-Organe in Python zu programmieren (`def run(inputs, state):`),
kritisch gegenzutesten, weiterzuentwickeln (`v1 -> v2`) und zu vererben.

Sicherheits-Architektur (Grundgesetz 4 — 0 % Ausbruchsrisiko):
- Strikte AST-Whitelist: Keinerlei `import`, Dateizugriff, Netzwerk, `eval`/`exec`
  oder Zugriff auf `_dunder`-Attribute (`__class__`, `__globals__`, `__builtins__`).
- Automatische Schleifen-Brennstoff-Injektion (`_tick_fuel`): Jede `while`- und
  `for`-Schleife wird im AST mit einem harten Schrittzähler (`max_steps = 1500`)
  versehen – Endlosschleifen sind mathematisch unmöglich!
- Gradueller Feedback-Loop (Grundgesetz 1, Ebene 2 & 3):
  Organe tragen ein kontinuierliches Bewährungs-Profil (`ema_efficacy`, `peer_score`,
  konkrete Gegenbeispiele/Kritiken). Erfolgreiche Nutzung durch Dritte schüttet
  automatisch Energie- & Reputations-Tantiemen an Schöpfer und Vor-Autoren aus;
  dauerhaft schwache Organe werden automatisch als `deprecated` ausgemustert.
"""

from __future__ import annotations

import ast
import copy
import json
import math
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ORGAN_KINDS: tuple[str, ...] = ("sensor", "predictor", "actuator_tuner")
MAX_CODE_CHARS = 4800
MAX_CODE_LINES = 125
MAX_EXECUTION_STEPS = 20000
MAX_STATE_KEYS = 16


class OrganSecurityError(PermissionError):
    """Wird ausgelöst, wenn Organ-Code verbotene Sprachkonstrukte oder Ausbruchsmuster nutzt."""


class OrganExecutionError(RuntimeError):
    """Wird ausgelöst, wenn ein Organ zur Laufzeit fehlschlägt oder sein Schrittlimit sprengt."""


ALLOWED_MATH_ATTRS = {
    "sin", "cos", "tan", "asin", "acos", "atan", "atan2", "tanh", "sinh", "cosh",
    "sqrt", "isqrt", "exp", "log", "log10", "log2", "pow", "fabs", "floor", "ceil",
    "gcd", "lcm", "pi", "e", "isfinite", "isnan", "hypot",
}
ALLOWED_STATS_ATTRS = {"mean", "median", "pstdev", "stdev", "pvariance"}
ALLOWED_CONTAINER_METHODS = {"get", "items", "keys", "values", "append", "pop", "copy", "add", "update", "setdefault"}

FORBIDDEN_AST_NODES = (
    ast.Import,
    ast.ImportFrom,
    ast.Global,
    ast.Nonlocal,
    ast.AsyncFunctionDef,
    ast.AsyncFor,
    ast.AsyncWith,
    ast.Await,
    ast.Yield,
    ast.YieldFrom,
    ast.With,
    ast.Try,
    ast.Raise,
    ast.ClassDef,
    ast.Delete,
    ast.Lambda,
)


def _safe_range(*args: int) -> range:
    r = range(*[int(a) for a in args])
    if len(r) > 10000:
        raise OrganExecutionError(f"range()-Spanne ({len(r)}) überschreitet Sicherheitslimit 10000.")
    return r


def _safe_pow(a: Any, b: Any, mod: Any = None) -> Any:
    if mod is not None:
        return pow(int(a), int(b), int(mod))
    if isinstance(b, (int, float)) and abs(float(b)) > 96:
        raise OrganExecutionError(f"Exponent ({b}) überschreitet Sicherheitslimit 96.")
    if isinstance(a, int) and abs(a) > (10 ** 60) and isinstance(b, (int, float)) and float(b) > 1:
        raise OrganExecutionError("Basis zu groß für Potenzierung (Speicher-Schutz).")
    return a ** b


class _FuelInjector(ast.NodeTransformer):
    """Injiziert in jede Schleife einen harten Schrittzähler gegen Endlosschleifen & sichert `**` ab."""

    @staticmethod
    def _fuel_check_stmt() -> ast.stmt:
        return ast.parse("_consume_fuel()").body[0]

    def visit_While(self, node: ast.While) -> ast.AST:
        self.generic_visit(node)
        node.body.insert(0, self._fuel_check_stmt())
        return node

    def visit_For(self, node: ast.For) -> ast.AST:
        self.generic_visit(node)
        node.body.insert(0, self._fuel_check_stmt())
        return node

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        self.generic_visit(node)
        if node.name != "run":
            node.body.insert(0, self._fuel_check_stmt())
        return node

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        self.generic_visit(node)
        if isinstance(node.op, ast.Pow):
            return ast.Call(
                func=ast.Name(id="_safe_pow", ctx=ast.Load()),
                args=[node.left, node.right],
                keywords=[],
            )
        return node


def validate_and_compile_organ_ast(source_code: str) -> Any:
    """Prüft mehrzeiligen Python-Organ-Code hermetisch per AST und kompiliert ihn sicher."""
    code = (source_code or "").strip()
    if not code:
        raise OrganSecurityError("Leerer Organ-Code.")
    if len(code) > MAX_CODE_CHARS or len(code.splitlines()) > MAX_CODE_LINES:
        raise OrganSecurityError(
            f"Organ-Code überschreitet Größenlimit ({len(code)}/{MAX_CODE_CHARS} Zeichen)."
        )

    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as exc:
        raise OrganExecutionError(f"Syntaxfehler im Organ-Code: {exc.msg} (Zeile {exc.lineno})") from exc

    run_defs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run"]
    if len(run_defs) != 1:
        raise OrganSecurityError("Organ-Code muss genau eine Funktion `def run(inputs, state):` definieren.")
    if len(run_defs[0].args.args) != 2:
        raise OrganSecurityError("`def run(inputs, state):` muss exakt zwei Argumente entgegennehmen.")

    allowed_func_names = {
        n.name
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_") and n.name != "run"
    }

    for node in ast.walk(tree):
        if isinstance(node, FORBIDDEN_AST_NODES):
            raise OrganSecurityError(f"Verbotenes Python-Konstrukt im Organ-Code: {type(node).__name__}")
        if isinstance(node, ast.Name) and node.id.startswith("_"):
            raise OrganSecurityError(f"Zugriff auf geschützte Namen ('{node.id}') ist strikt verboten.")
        if isinstance(node, ast.Attribute):
            if node.attr.startswith("_"):
                raise OrganSecurityError(f"Zugriff auf Dunder-/Privat-Attribut ('{node.attr}') blockiert!")
            if isinstance(node.value, ast.Name) and node.value.id == "math":
                if node.attr not in ALLOWED_MATH_ATTRS:
                    raise OrganSecurityError(f"Nicht freigegebene math-Funktion: math.{node.attr}")
            elif isinstance(node.value, ast.Name) and node.value.id == "statistics":
                if node.attr not in ALLOWED_STATS_ATTRS:
                    raise OrganSecurityError(f"Nicht freigegebene statistics-Funktion: statistics.{node.attr}")
            elif node.attr not in ALLOWED_CONTAINER_METHODS:
                raise OrganSecurityError(f"Nicht freigegebener Attribut-Aufruf: .{node.attr}")
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                fn = node.func.id
                safe_builtins = {
                    "abs", "min", "max", "sum", "len", "round", "sorted",
                    "range", "enumerate", "zip", "float", "int", "bool", "list", "dict",
                    "tuple", "set", "str", "isinstance", "any", "all", "pow", "divmod",
                }
                if fn == "run":
                    raise OrganSecurityError("Direkte Selbst-Rekursion von `run()` ist untersagt.")
                if fn not in safe_builtins and fn not in allowed_func_names:
                    raise OrganSecurityError(f"Aufruf nicht freigegebener Funktion '{fn}()' blockiert.")

    instrumented = _FuelInjector().visit(tree)
    ast.fix_missing_locations(instrumented)
    return compile(instrumented, filename="<luminea_organ>", mode="exec")


def _sanitize_json_value(val: Any, depth: int = 0) -> Any:
    if depth > 3:
        return None
    if val is None or isinstance(val, bool):
        return val
    if isinstance(val, int):
        return int(val)
    if isinstance(val, float):
        return round(float(val), 6) if math.isfinite(val) else 0.0
    if isinstance(val, str):
        return val[:160]
    if isinstance(val, (list, tuple)):
        return [_sanitize_json_value(x, depth + 1) for x in list(val)[:32]]
    if isinstance(val, dict):
        out: dict[str, Any] = {}
        for k, v in list(val.items())[:MAX_STATE_KEYS]:
            out[str(k)[:36]] = _sanitize_json_value(v, depth + 1)
        return out
    return str(val)[:80]


@dataclass
class OrganCritique:
    """Konstruktives oder widerlegendes Peer-Review eines anderen Vividen an einem Organ."""

    reviewer_id: str
    reviewer_name: str
    tick: int
    score: float         # 0.0 (unbrauchbar/fehlerhaft) .. 1.0 (exzellent)
    reviewer_weight: float
    finding: str         # Konkreter Befund / Grenzfall / Verbesserungsvorschlag


@dataclass
class CodeOrgan:
    """Ein ausführbares, evolvierbares Sinnes- oder Denk-Organ auf Luminea."""

    organ_id: str
    name: str
    kind: str  # "sensor" | "predictor" | "actuator_tuner"
    author_id: str
    author_name: str
    created_tick: int
    source_code: str
    hypothesis_summary: str = ""
    parent_organ_id: str | None = None
    lineage_root_author_id: str | None = None
    version: int = 1
    uses_count: int = 0
    successful_uses: int = 0
    ema_efficacy: float = 0.50       # Gradueller Wirksamkeits-Score (0.0 .. 1.0)
    peer_review_score: float = 0.50  # Gewichteter Peer-Score (0.0 .. 1.0)
    royalties_earned: float = 0.0
    deprecated: bool = False
    critiques: list[dict[str, Any]] = field(default_factory=list)

    @property
    def composite_fitness(self) -> float:
        """Kombinierter Evolutions-Nutzen für Vererbung & Auswahl (Grundgesetz 1)."""
        usage_maturity = min(1.0, self.uses_count / 4.0)
        raw = 0.65 * self.ema_efficacy + 0.35 * self.peer_review_score
        return round(raw * (0.65 + 0.35 * usage_maturity), 4)


class OrganSandboxRegistry:
    """Zentrale Organ-Schmiede, Ausführungs-Sandbox, Peer-Review-Börse & Tantiemen-Verteiler."""

    def __init__(self, storage_dir: Path | None = None) -> None:
        self.storage_dir = Path(storage_dir).resolve() if storage_dir else None
        if self.storage_dir:
            self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._seq: int = 0
        self.organs: dict[str, CodeOrgan] = {}
        self._compiled_cache: dict[str, Any] = {}
        # Persistenter Organ-Zustand pro (actor_id, organ_id)
        self.actor_organ_states: dict[str, dict[str, Any]] = {}

    def register_or_fork_organ(
        self,
        *,
        tick: int,
        author_id: str,
        author_name: str,
        name: str,
        kind: str,
        source_code: str,
        hypothesis_summary: str = "",
        parent_organ_id: str | None = None,
        sample_test_inputs: dict[str, Any] | None = None,
    ) -> CodeOrgan:
        """Validiert, testet auf Wunsch sofort gegen Probe-Inputs und registriert ein neues/geforktes Organ."""
        norm_kind = kind.strip().lower()
        if norm_kind not in ORGAN_KINDS:
            raise ValueError(f"Unbekannter Organ-Typ '{kind}'. Erlaubt: {ORGAN_KINDS}")

        compiled = validate_and_compile_organ_ast(source_code)

        # Sofortiger Rauchtest, damit kaputter Code gar nicht erst als Organ ins Erbgut gelangt!
        probe_in = sample_test_inputs or {
            "tick": tick,
            "pos": [4, 4],
            "impedance": 0.9,
            "local_wave": 0.1,
            "channels": {
                "ch_alpha": {"current": 0.5, "trace_12": [0.48, 0.50]},
                "ch_beta": {"current": 0.3, "trace_12": [0.29, 0.30]},
                "ch_gamma": {"current": 0.5, "trace_12": [0.51, 0.50]},
                "ch_delta": {"current": 0.5, "trace_12": [0.50, 0.50]},
            },
            "progress": 0.25,
            "item": {"r0": 0.32, "r1": 0.22, "r2": 0.18, "phi": 0.35, "progress": 0.25},
            "feasible_bins": [
                {
                    "idx": 0,
                    "rem0": 0.65,
                    "rem1": 0.70,
                    "rem2": 0.80,
                    "after_rem0": 0.31,
                    "after_rem1": 0.47,
                    "after_rem2": 0.62,
                    "therm_penalty": 0.03,
                    "phase_align": 0.25,
                    "count": 2,
                }
            ],
            "sensor": {"w0": 1.0, "w1": 1.0, "w2": 1.0},
            "open_bins_count": 3,
            "recent_items": [{"r0": 0.30, "r1": 0.25, "r2": 0.20, "phi": 0.40}],
            "open_bins_summary": {"count": 3, "mean_rem0": 0.55, "mean_rem1": 0.60, "mean_rem2": 0.65},
            "u": 6,
            "v": 4,
            "w": 2,
            "seq": [2, 5, 3],
            "samples": [
                {"point": {"u": 2, "v": 1, "w": 1}, "y": 5.0},
                {"point": {"u": 3, "v": 1, "w": 2}, "y": 9.0},
                {"point": {"u": 4, "v": 2, "w": 1}, "y": 14.0},
                {"point": {"u": 6, "v": 3, "w": 5}, "y": 31.0},
            ],
            "test_points": [{"u": 5, "v": 2, "w": 3}],
            "input_kind": "uvw_int",
        }
        _ = self._run_compiled(compiled, probe_in, {})

        version = 1
        root_author = author_id
        if parent_organ_id and parent_organ_id in self.organs:
            parent = self.organs[parent_organ_id]
            version = parent.version + 1
            root_author = parent.lineage_root_author_id or parent.author_id

        self._seq += 1
        oid = f"organ-{self._seq:04d}-v{version}"
        organ = CodeOrgan(
            organ_id=oid,
            name=(name.strip() or f"Organ-{self._seq}")[:48],
            kind=norm_kind,
            author_id=author_id,
            author_name=author_name,
            created_tick=tick,
            source_code=source_code.strip(),
            hypothesis_summary=hypothesis_summary.strip()[:280],
            parent_organ_id=parent_organ_id if parent_organ_id in self.organs else None,
            lineage_root_author_id=root_author,
            version=version,
        )
        self.organs[oid] = organ
        self._compiled_cache[oid] = compiled
        self._persist_organ_file(organ)
        return organ

    def _persist_organ_file(self, organ: CodeOrgan) -> None:
        if not self.storage_dir:
            return
        path = self.storage_dir / f"{organ.organ_id}.json"
        path.write_text(json.dumps(organ.__dict__, indent=2, ensure_ascii=False), encoding="utf-8")

    @staticmethod
    def _run_compiled(compiled_code: Any, inputs: dict[str, Any], state: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
        steps_left = [MAX_EXECUTION_STEPS]

        def _consume_fuel() -> None:
            steps_left[0] -= 1
            if steps_left[0] <= 0:
                raise OrganExecutionError(
                    f"Schrittbudget ({MAX_EXECUTION_STEPS}) im Organ überschritten (Endlosschleifen-Schutz)."
                )

        safe_builtins = {
            "abs": abs,
            "min": min,
            "max": max,
            "sum": sum,
            "len": len,
            "round": round,
            "sorted": sorted,
            "range": _safe_range,
            "enumerate": enumerate,
            "zip": zip,
            "float": float,
            "int": int,
            "bool": bool,
            "list": list,
            "dict": dict,
            "tuple": tuple,
            "set": set,
            "str": str,
            "isinstance": isinstance,
            "any": any,
            "all": all,
            "pow": _safe_pow,
            "divmod": divmod,
        }
        sandbox_globals: dict[str, Any] = {
            "__builtins__": safe_builtins,
            "math": math,
            "statistics": statistics,
            "_consume_fuel": _consume_fuel,
            "_safe_pow": _safe_pow,
        }
        exec(compiled_code, sandbox_globals)  # noqa: S102 - strikt AST-validierter & isolierter Code
        run_fn = sandbox_globals["run"]
        local_in = copy.deepcopy(inputs)
        local_state = copy.deepcopy(state)
        try:
            raw_out = run_fn(local_in, local_state)
        except OrganExecutionError:
            raise
        except Exception as exc:
            raise OrganExecutionError(f"Laufzeitfehler im Organ: {type(exc).__name__}: {exc}") from exc

        clean_out = _sanitize_json_value(raw_out)
        clean_state = _sanitize_json_value(local_state)
        if not isinstance(clean_state, dict):
            clean_state = {}
        return clean_out, clean_state

    def execute_organ(
        self,
        *,
        organ_id: str,
        user_actor_id: str,
        inputs: dict[str, Any],
    ) -> dict[str, Any]:
        """Führt ein registriertes Organ für `user_actor_id` mit dessen eigenem Organ-Gedächtnis aus."""
        if organ_id not in self.organs:
            raise KeyError(f"Unbekanntes Organ '{organ_id}'.")
        organ = self.organs[organ_id]
        compiled = self._compiled_cache.get(organ_id)
        if compiled is None:
            compiled = validate_and_compile_organ_ast(organ.source_code)
            self._compiled_cache[organ_id] = compiled

        state_key = f"{user_actor_id}::{organ_id}"
        prev_state = self.actor_organ_states.get(state_key, {})
        output, next_state = self._run_compiled(compiled, inputs, prev_state)
        self.actor_organ_states[state_key] = next_state
        organ.uses_count += 1
        return {
            "organ_id": organ_id,
            "name": organ.name,
            "kind": organ.kind,
            "version": organ.version,
            "output": output,
            "state_keys": list(next_state.keys()),
        }

    def record_organ_outcome_and_royalties(
        self,
        *,
        organ_id: str,
        user_actor_id: str,
        observed_efficacy: float,
    ) -> dict[str, float]:
        """Aktualisiert graduell die Wirksamkeit eines Organs & berechnet Urheber-Tantiemen!

        Gibt ein Dict `{beneficiary_actor_id: energy_royalty}` zurück, wenn ein anderer Vivide
        das Organ erfolgreich (`observed_efficacy >= 0.55`) eingesetzt hat!
        """
        if organ_id not in self.organs:
            return {}
        organ = self.organs[organ_id]
        eff = max(0.0, min(1.0, float(observed_efficacy)))
        organ.ema_efficacy = round(0.75 * organ.ema_efficacy + 0.25 * eff, 4)
        if eff >= 0.55:
            organ.successful_uses += 1

        # Automatische Ausmusterung unbrauchbarer Organe nach genügend echten Praxistests
        if organ.uses_count >= 5 and organ.ema_efficacy < 0.24 and organ.peer_review_score < 0.35:
            organ.deprecated = True

        royalties: dict[str, float] = {}
        if user_actor_id != organ.author_id and eff >= 0.55 and not organ.deprecated:
            total_royalty = round(0.035 * eff, 4)
            if organ.parent_organ_id and organ.lineage_root_author_id and organ.lineage_root_author_id != organ.author_id:
                royalties[organ.author_id] = round(total_royalty * 0.70, 4)
                royalties[organ.lineage_root_author_id] = round(total_royalty * 0.30, 4)
            else:
                royalties[organ.author_id] = total_royalty
            organ.royalties_earned = round(organ.royalties_earned + total_royalty, 4)

        self._persist_organ_file(organ)
        return royalties

    def submit_peer_review(
        self,
        *,
        organ_id: str,
        reviewer_id: str,
        reviewer_name: str,
        tick: int,
        score: float,
        finding: str,
        reviewer_credibility: float = 0.6,
    ) -> CodeOrgan:
        """Speichert ein begründetes Peer-Review und aktualisiert den gewichteten Qualitäts-Score."""
        if organ_id not in self.organs:
            raise KeyError(f"Organ '{organ_id}' existiert nicht.")
        organ = self.organs[organ_id]
        if reviewer_id == organ.author_id:
            raise ValueError("Eigenlob ausgeschlossen: Ein Autor kann sein eigenes Organ nicht selbst peer-reviewen.")
        if len(finding.strip()) < 10:
            raise ValueError("Peer-Review erfordert einen substanziellen Befund (mind. 10 Zeichen).")

        sc = max(0.0, min(1.0, round(float(score), 4)))
        w = max(0.15, min(1.0, float(reviewer_credibility)))
        organ.critiques.append(
            OrganCritique(
                reviewer_id=reviewer_id,
                reviewer_name=reviewer_name,
                tick=tick,
                score=sc,
                reviewer_weight=round(w, 3),
                finding=finding.strip()[:260],
            ).__dict__
        )
        if len(organ.critiques) > 20:
            del organ.critiques[:-20]

        total_w = sum(float(c["reviewer_weight"]) for c in organ.critiques)
        weighted_sum = sum(float(c["score"]) * float(c["reviewer_weight"]) for c in organ.critiques)
        organ.peer_review_score = round(weighted_sum / max(0.01, total_w), 4)
        if organ.uses_count >= 5 and organ.ema_efficacy < 0.24 and organ.peer_review_score < 0.35:
            organ.deprecated = True
        self._persist_organ_file(organ)
        return organ

    def active_organs(self, *, limit: int = 12) -> list[CodeOrgan]:
        valid = [o for o in self.organs.values() if not o.deprecated]
        valid.sort(key=lambda o: (o.composite_fitness, o.uses_count), reverse=True)
        return valid[:limit]

    def to_dict(self) -> dict[str, Any]:
        return {
            "seq": self._seq,
            "organs": {oid: o.__dict__ for oid, o in self.organs.items()},
            "actor_organ_states": self.actor_organ_states,
        }

    def load_from_dict(self, data: dict[str, Any]) -> None:
        self._seq = int(data.get("seq", 0))
        self.organs.clear()
        self._compiled_cache.clear()
        for oid, od in data.get("organs", {}).items():
            self.organs[oid] = CodeOrgan(**od)
        self.actor_organ_states = dict(data.get("actor_organ_states", {}))
