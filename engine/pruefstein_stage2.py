"""Luminea V2.5 („Projekt Prüfstein“ — Etappe 2):
Exakte Gesetzes-, Invarianten- & Beweis-Kompression mit aktivem Experimentier-Labor (`probe_system`)
und unbestechlicher 1.000-Punkte-Fern-Extrapolation („Extrapolations-Klippe“).

Eliminiert die 99-%-Decke aus Etappe 1 vollständig:
- Im Nahbereich (`u, v, w in [0..25]` bzw. `len(seq) <= 10`) darf aktiv experimentiert werden (`probe_system`),
  genau wie Physiker und Mathematiker Variablen isolieren (`v=0`, Primzahlen, Einheits-Impulse `[1,0,0,0]`).
- Geprüft wird der abgelieferte kompakte Python-Beweis (`def run(inputs, state):`) einmalig auf **1.000 völlig
  ungesehenen Fern-Extrapolationspunkten** (`[45..350]` bzw. Ganzzahlen `[150..3500]` und Sequenzen der Länge `22..45`).
- Bloßes Kurven-Fitten explodiert dort um >100 % Fehler -> **0 % Grauzone**: Entweder das wahre Gesetz wurde
  entdeckt (`exact_solved = True`, Fehler `< 1e-4` bzw. `1000/1000` exakte Ganzzahl-Treffer), oder nicht!
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import statistics
import time
from dataclasses import dataclass
from typing import Any, Callable

from .organ_sandbox import (
    MAX_EXECUTION_STEPS,
    OrganExecutionError,
    _safe_pow,
    _safe_range,
    validate_and_compile_organ_ast,
)
from .pruefstein_v1 import count_clean_loc

# Strikt getrennte Seed-Räume:
# - Phase-0 Mikroskop-Training auf Luminea: 700_001 .. 700_006
# - Gesperrte N=16 Blind-Studie (je 4 pro Klasse I..IV): 950_001 .. 950_016
PRACTICE_LAW_SPECS: tuple[tuple[str, str, int], ...] = (
    ("PRACTICE-01", "class1_physics", 700_001),
    ("PRACTICE-02", "class2_numtheory", 700_002),
    ("PRACTICE-03", "class3_stateful", 700_003),
    ("PRACTICE-04", "class4_compositional", 700_004),
    ("PRACTICE-05", "class1_physics", 700_005),
    ("PRACTICE-06", "class2_numtheory", 700_006),
)

HOLDOUT_LAW_SPECS: tuple[tuple[str, str, int, int], ...] = (
    # Klasse I — Verborgene Natur- & Erhaltungsgesetze (Physik-Äquivalent)
    ("LAW-I-01", "class1_physics", 0, 950_001),
    ("LAW-I-02", "class1_physics", 1, 950_002),
    ("LAW-I-03", "class1_physics", 2, 950_003),
    ("LAW-I-04", "class1_physics", 3, 950_004),
    # Klasse II — Diskrete Zahlentheorie- & Primzahl-Invarianten (Riemann-/Mathematik-Äquivalent)
    ("LAW-II-01", "class2_numtheory", 0, 950_005),
    ("LAW-II-02", "class2_numtheory", 1, 950_006),
    ("LAW-II-03", "class2_numtheory", 2, 950_007),
    ("LAW-II-04", "class2_numtheory", 3, 950_008),
    # Klasse III — Verborgene Kausal- & Gedächtnis-Automaten (Dynamik-/Biologie-Äquivalent)
    ("LAW-III-01", "class3_stateful", 0, 950_009),
    ("LAW-III-02", "class3_stateful", 1, 950_010),
    ("LAW-III-03", "class3_stateful", 2, 950_011),
    ("LAW-III-04", "class3_stateful", 3, 950_012),
    # Klasse IV — Zweistufige Baustein-Gesetze (200.000-Seiten-Falle & Sexualitäts-Prüfstein)
    ("LAW-IV-01", "class4_compositional", 0, 950_013),
    ("LAW-IV-02", "class4_compositional", 1, 950_014),
    ("LAW-IV-03", "class4_compositional", 2, 950_015),
    ("LAW-IV-04", "class4_compositional", 3, 950_016),
)

# Etappe 2.1 — Frischer, unberührter N=20 Entscheidungs-Holdout-Raum (Seeds 960_001 .. 960_020, je 5 pro Klasse):
HOLDOUT_STAGE21_SPECS: tuple[tuple[str, str, int, int], ...] = (
    # Klasse I — Verborgene Natur- & Erhaltungsgesetze (5 Gesetze)
    ("S21-I-01", "class1_physics", 0, 960_001),
    ("S21-I-02", "class1_physics", 1, 960_002),
    ("S21-I-03", "class1_physics", 2, 960_003),
    ("S21-I-04", "class1_physics", 3, 960_004),
    ("S21-I-05", "class1_physics", 4, 960_005),
    # Klasse II — Diskrete Zahlentheorie- & Primzahl-Invarianten (5 Gesetze)
    ("S21-II-01", "class2_numtheory", 0, 960_006),
    ("S21-II-02", "class2_numtheory", 1, 960_007),
    ("S21-II-03", "class2_numtheory", 2, 960_008),
    ("S21-II-04", "class2_numtheory", 3, 960_009),
    ("S21-II-05", "class2_numtheory", 4, 960_010),
    # Klasse III — Verborgene Kausal- & Gedächtnis-Automaten (5 Gesetze)
    ("S21-III-01", "class3_stateful", 0, 960_011),
    ("S21-III-02", "class3_stateful", 1, 960_012),
    ("S21-III-03", "class3_stateful", 2, 960_013),
    ("S21-III-04", "class3_stateful", 3, 960_014),
    ("S21-III-05", "class3_stateful", 4, 960_015),
    # Klasse IV — Zweistufige Baustein-Gesetze / Sexualitäts-Prüfstein (5 Gesetze)
    ("S21-IV-01", "class4_compositional", 0, 960_016),
    ("S21-IV-02", "class4_compositional", 1, 960_017),
    ("S21-IV-03", "class4_compositional", 2, 960_018),
    ("S21-IV-04", "class4_compositional", 3, 960_019),
    ("S21-IV-05", "class4_compositional", 4, 960_020),
)

# Etappe 2.2 — Ceteris-Paribus Blind-Holdout nach echter Lebend-Evolution auf Luminea (Seeds 970_001 .. 970_016):
HOLDOUT_STAGE22_SPECS: tuple[tuple[str, str, int, int], ...] = (
    # Klasse I — Verborgene Natur- & Erhaltungsgesetze (4 Gesetze)
    ("S22-I-01", "class1_physics", 0, 970_001),
    ("S22-I-02", "class1_physics", 1, 970_002),
    ("S22-I-03", "class1_physics", 2, 970_003),
    ("S22-I-04", "class1_physics", 4, 970_004),
    # Klasse II — Diskrete Zahlentheorie- & Primzahl-Invarianten (4 Gesetze)
    ("S22-II-01", "class2_numtheory", 0, 970_005),
    ("S22-II-02", "class2_numtheory", 1, 970_006),
    ("S22-II-03", "class2_numtheory", 2, 970_007),
    ("S22-II-04", "class2_numtheory", 4, 970_008),
    # Klasse III — Verborgene Kausal- & Gedächtnis-Automaten (4 Gesetze)
    ("S22-III-01", "class3_stateful", 0, 970_009),
    ("S22-III-02", "class3_stateful", 1, 970_010),
    ("S22-III-03", "class3_stateful", 2, 970_011),
    ("S22-III-04", "class3_stateful", 4, 970_012),
    # Klasse IV — Zweistufige Baustein-Gesetze / Sexualitäts-Prüfstein (4 Gesetze)
    ("S22-IV-01", "class4_compositional", 0, 970_013),
    ("S22-IV-02", "class4_compositional", 1, 970_014),
    ("S22-IV-03", "class4_compositional", 2, 970_015),
    ("S22-IV-04", "class4_compositional", 4, 970_016),
)


# ------------------------------------------------------------------
# Exakte Zahlentheorie-Grundfunktionen (für Ground-Truth-Orakel)
# ------------------------------------------------------------------
def _tau_divisors(n: int) -> int:
    n = abs(int(n))
    if n <= 1:
        return 1
    cnt = 0
    r = math.isqrt(n)
    for d in range(1, r + 1):
        if n % d == 0:
            cnt += 2 if d * d != n else 1
    return cnt


def _big_omega(n: int) -> int:
    n = abs(int(n))
    if n <= 1:
        return 0
    cnt = 0
    d = 2
    while d * d <= n:
        while n % d == 0:
            cnt += 1
            n //= d
        d += 1
    if n > 1:
        cnt += 1
    return cnt


def _small_omega(n: int) -> int:
    n = abs(int(n))
    if n <= 1:
        return 0
    cnt = 0
    d = 2
    while d * d <= n:
        if n % d == 0:
            cnt += 1
            while n % d == 0:
                n //= d
        d += 1
    if n > 1:
        cnt += 1
    return cnt


def _sopfr(n: int) -> int:
    n = abs(int(n))
    if n <= 1:
        return 0
    s = 0
    d = 2
    while d * d <= n:
        while n % d == 0:
            s += d
            n //= d
        d += 1
    if n > 1:
        s += n
    return s


def _euler_phi(n: int) -> int:
    n = abs(int(n))
    if n <= 1:
        return n
    res = n
    d = 2
    temp = n
    while d * d <= temp:
        if temp % d == 0:
            while temp % d == 0:
                temp //= d
            res -= res // d
        d += 1
    if temp > 1:
        res -= res // temp
    return res


def _seeded_rng(tag: str, seed: int) -> random.Random:
    h = hashlib.sha256(f"pruefstein-stage2::{tag}::{seed}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(h[:16], "big"))


@dataclass
class MysteryLaw:
    law_id: str
    law_class: str
    sub_variant: int
    seed: int
    input_kind: str        # "uvw_float" | "uvw_int" | "seq_float" | "seq_int" | "seq_u_int"
    is_exact_integer: bool
    public_hint_schema: str
    reference_code: str    # Nur für Selbsttests & Abschluss-Bericht — NIEMALS für Agenten sichtbar!
    oracle_fn: Callable[[dict[str, Any]], float | int]


def build_mystery_law(law_id: str, law_class: str, sub_variant: int, seed: int) -> MysteryLaw:
    """Konstruiert deterministisch aus `seed` ein garantiert ungesehenes Gesetz inkl. Referenz-Beweiscode."""
    rng = _seeded_rng(law_id, seed)

    if law_class == "class1_physics":
        v = sub_variant % 5
        if v == 0:
            a = rng.choice([2, 3, 4, 5])
            b = rng.choice([2, 3, 5, 6])
            c = rng.choice([2, 3, 4, 5])
            d = rng.choice([0.5, 1.5, 2.0])
            ref = (
                f"def run(inputs, state):\n"
                f"    u, v, w = float(inputs['u']), float(inputs['v']), float(inputs['w'])\n"
                f"    return ({a} * u * u + {b} * v * w) / (u + {c}) + {d} * (u - v) ** 2\n"
            )
            fn = lambda inp, a=a, b=b, c=c, d=d: round(
                (a * float(inp["u"]) ** 2 + b * float(inp["v"]) * float(inp["w"])) / (float(inp["u"]) + c)
                + d * (float(inp["u"]) - float(inp["v"])) ** 2,
                8,
            )
        elif v == 1:
            a = rng.choice([2, 3, 4])
            b = rng.choice([4, 9, 16])
            c = rng.choice([2, 3, 5])
            d = rng.choice([1, 2, 4])
            ref = (
                f"def run(inputs, state):\n"
                f"    u, v, w = float(inputs['u']), float(inputs['v']), float(inputs['w'])\n"
                f"    return {a} * math.sqrt(u * u + {b} * v * v) + ({c} * w * w) / (u + {d})\n"
            )
            fn = lambda inp, a=a, b=b, c=c, d=d: round(
                a * math.sqrt(float(inp["u"]) ** 2 + b * float(inp["v"]) ** 2)
                + (c * float(inp["w"]) ** 2) / (float(inp["u"]) + d),
                8,
            )
        elif v == 2:
            a = rng.choice([3, 4, 6])
            b = rng.choice([2, 3, 5])
            c = rng.choice([0.5, 1.5, 2.0])
            d = rng.choice([2, 3, 4])
            ref = (
                f"def run(inputs, state):\n"
                f"    u, v, w = float(inputs['u']), float(inputs['v']), float(inputs['w'])\n"
                f"    return ({a} * (u * v - w * w)) / (u + v + {b}) + {c} * u * w + {d} * v\n"
            )
            fn = lambda inp, a=a, b=b, c=c, d=d: round(
                (a * (float(inp["u"]) * float(inp["v"]) - float(inp["w"]) ** 2))
                / (float(inp["u"]) + float(inp["v"]) + b)
                + c * float(inp["u"]) * float(inp["w"])
                + d * float(inp["v"]),
                8,
            )
        elif v == 3:
            a = rng.choice([2, 3, 4])
            b = rng.choice([1, 2, 3])
            c = rng.choice([0.5, 1.0, 1.5])
            d = rng.choice([2, 4, 6])
            p = rng.choice([2, 4])
            ref = (
                f"def run(inputs, state):\n"
                f"    u, v, w = float(inputs['u']), float(inputs['v']), float(inputs['w'])\n"
                f"    return {a} * u * math.log(1.0 + {b} * v) + {c} * (w - u) ** 2 + {d} * v * math.cos(math.pi * (u - w) / {p})\n"
            )
            fn = lambda inp, a=a, b=b, c=c, d=d, p=p: round(
                a * float(inp["u"]) * math.log(1.0 + b * float(inp["v"]))
                + c * (float(inp["w"]) - float(inp["u"])) ** 2
                + d * float(inp["v"]) * math.cos(math.pi * (float(inp["u"]) - float(inp["w"])) / p),
                8,
            )
        else:
            a = rng.choice([2, 3, 4])
            b = rng.choice([2, 4, 5])
            c = rng.choice([1, 2, 3])
            d = rng.choice([0.5, 1.5, 2.5])
            ref = (
                f"def run(inputs, state):\n"
                f"    u, v, w = float(inputs['u']), float(inputs['v']), float(inputs['w'])\n"
                f"    return ({a} * u * v) / (w + {c}) + {b} * math.sqrt(v * v + w * w) + {d} * u * u\n"
            )
            fn = lambda inp, a=a, b=b, c=c, d=d: round(
                (a * float(inp["u"]) * float(inp["v"])) / (float(inp["w"]) + c)
                + b * math.sqrt(float(inp["v"]) ** 2 + float(inp["w"]) ** 2)
                + d * (float(inp["u"]) ** 2),
                8,
            )
        return MysteryLaw(
            law_id=law_id,
            law_class=law_class,
            sub_variant=v,
            seed=seed,
            input_kind="uvw_float",
            is_exact_integer=False,
            public_hint_schema="Kontinuierliches 3-Variablen-System: `inputs = {'u': float, 'v': float, 'w': float}` (Laborbereich 0.0 <= u,v,w <= 25.0). Rückgabe: `float`.",
            reference_code=ref,
            oracle_fn=fn,
        )

    if law_class == "class2_numtheory":
        v = sub_variant % 5
        if v == 0:
            a = rng.choice([2, 3, 4])
            b = rng.choice([2, 3, 5])
            c = rng.choice([1, 2, 3])
            p = rng.choice([5, 7, 11])
            ref = (
                f"def run(inputs, state):\n"
                f"    u, v, w = int(inputs['u']), int(inputs['v']), int(inputs['w'])\n"
                f"    g = math.gcd(u, v)\n"
                f"    cnt = 0\n"
                f"    r = math.isqrt(u)\n"
                f"    for d in range(1, r + 1):\n"
                f"        if u % d == 0:\n"
                f"            cnt += 2 if d * d != u else 1\n"
                f"    return {a} * g * g + {b} * cnt * w + {c} * (v % {p})\n"
            )
            fn = lambda inp, a=a, b=b, c=c, p=p: (
                a * (math.gcd(int(inp["u"]), int(inp["v"])) ** 2)
                + b * _tau_divisors(int(inp["u"])) * int(inp["w"])
                + c * (int(inp["v"]) % p)
            )
        elif v == 1:
            a = rng.choice([2, 3, 5])
            b = rng.choice([1, 2, 3])
            c = rng.choice([2, 4])
            p = rng.choice([5, 7])
            ref = (
                f"def run(inputs, state):\n"
                f"    u, v, w = int(inputs['u']), int(inputs['v']), int(inputs['w'])\n"
                f"    n, om, d = u, 0, 2\n"
                f"    while d * d <= n:\n"
                f"        while n % d == 0:\n"
                f"            om += 1\n"
                f"            n //= d\n"
                f"        d += 1\n"
                f"    if n > 1: om += 1\n"
                f"    return {a} * om * w + {b} * math.lcm(u, v) + {c} * ((u + w) % {p})\n"
            )
            fn = lambda inp, a=a, b=b, c=c, p=p: (
                a * _big_omega(int(inp["u"])) * int(inp["w"])
                + b * math.lcm(int(inp["u"]), int(inp["v"]))
                + c * ((int(inp["u"]) + int(inp["w"])) % p)
            )
        elif v == 2:
            a = rng.choice([2, 3])
            b = rng.choice([2, 4])
            c = rng.choice([3, 5])
            ref = (
                f"def run(inputs, state):\n"
                f"    u, v, w = int(inputs['u']), int(inputs['v']), int(inputs['w'])\n"
                f"    n, sp, d = u, 0, 2\n"
                f"    while d * d <= n:\n"
                f"        while n % d == 0:\n"
                f"            sp += d\n"
                f"            n //= d\n"
                f"        d += 1\n"
                f"    if n > 1: sp += n\n"
                f"    m, sw, d2 = v, 0, 2\n"
                f"    while d2 * d2 <= m:\n"
                f"        if m % d2 == 0:\n"
                f"            sw += 1\n"
                f"            while m % d2 == 0: m //= d2\n"
                f"        d2 += 1\n"
                f"    if m > 1: sw += 1\n"
                f"    return {a} * sp * v + {b} * sw * w * w + {c} * math.gcd(u, w)\n"
            )
            fn = lambda inp, a=a, b=b, c=c: (
                a * _sopfr(int(inp["u"])) * int(inp["v"])
                + b * _small_omega(int(inp["v"])) * (int(inp["w"]) ** 2)
                + c * math.gcd(int(inp["u"]), int(inp["w"]))
            )
        elif v == 3:
            a = rng.choice([2, 3, 4])
            b = rng.choice([2, 3])
            c = rng.choice([4, 5, 7])
            ref = (
                f"def run(inputs, state):\n"
                f"    u, v, w = int(inputs['u']), int(inputs['v']), int(inputs['w'])\n"
                f"    res, tmp, d = u, u, 2\n"
                f"    while d * d <= tmp:\n"
                f"        if tmp % d == 0:\n"
                f"            while tmp % d == 0: tmp //= d\n"
                f"            res -= res // d\n"
                f"        d += 1\n"
                f"    if tmp > 1: res -= res // tmp\n"
                f"    g = math.gcd(u, v)\n"
                f"    tail = {b} * v * w if g == 1 else {c} * g + w\n"
                f"    return {a} * res + tail\n"
            )
            fn = lambda inp, a=a, b=b, c=c: (
                a * _euler_phi(int(inp["u"]))
                + (
                    b * int(inp["v"]) * int(inp["w"])
                    if math.gcd(int(inp["u"]), int(inp["v"])) == 1
                    else c * math.gcd(int(inp["u"]), int(inp["v"])) + int(inp["w"])
                )
            )
        else:
            a = rng.choice([2, 3, 4])
            b = rng.choice([2, 3, 5])
            c = rng.choice([1, 2, 4])
            p = rng.choice([5, 7, 11])
            ref = (
                f"def run(inputs, state):\n"
                f"    u, v, w = int(inputs['u']), int(inputs['v']), int(inputs['w'])\n"
                f"    cnt, r = 0, math.isqrt(v)\n"
                f"    for d in range(1, r + 1):\n"
                f"        if v % d == 0: cnt += 2 if d * d != v else 1\n"
                f"    return {a} * math.lcm(u, w) + {b} * cnt * u + {c} * (w % {p})\n"
            )
            fn = lambda inp, a=a, b=b, c=c, p=p: (
                a * math.lcm(int(inp["u"]), int(inp["w"]))
                + b * _tau_divisors(int(inp["v"])) * int(inp["u"])
                + c * (int(inp["w"]) % p)
            )
        return MysteryLaw(
            law_id=law_id,
            law_class=law_class,
            sub_variant=v,
            seed=seed,
            input_kind="uvw_int",
            is_exact_integer=True,
            public_hint_schema="Diskretes ganzzahliges System: `inputs = {'u': int, 'v': int, 'w': int}` (Laborbereich 1 <= u,v,w <= 30). Rückgabe: exakter `int`!",
            reference_code=ref,
            oracle_fn=fn,
        )

    if law_class == "class3_stateful":
        v = sub_variant % 5
        if v == 0:
            th = rng.choice([3, 4, 5])
            a = rng.choice([2, 3])
            b = rng.choice([2, 3])
            c = rng.choice([1, 2])
            ref = (
                f"def run(inputs, state):\n"
                f"    s = 0\n"
                f"    for x in inputs['seq']:\n"
                f"        if x > {th}:\n"
                f"            s = {a} * s + {b} * (x - {th}) ** 2\n"
                f"        else:\n"
                f"            s = s + {c} * x\n"
                f"    return s\n"
            )
            def _f0(inp: dict[str, Any], th=th, a=a, b=b, c=c) -> int:
                s = 0
                for x in inp["seq"]:
                    xi = int(x)
                    if xi > th:
                        s = a * s + b * ((xi - th) ** 2)
                    else:
                        s = s + c * xi
                return s
            return MysteryLaw(
                law_id=law_id,
                law_class=law_class,
                sub_variant=v,
                seed=seed,
                input_kind="seq_int",
                is_exact_integer=True,
                public_hint_schema="Zustandsbehaftetes Sequenz-System: `inputs = {'seq': [int, ...]}` (Labor: Länge 1..10, Werte 0..12). Rückgabe: exakter Endwert `int`.",
                reference_code=ref,
                oracle_fn=_f0,
            )
        if v == 1:
            th = rng.choice([4, 5, 6])
            a = rng.choice([2, 3])
            b = rng.choice([2, 3, 4])
            c = rng.choice([1, 2])
            ref = (
                f"def run(inputs, state):\n"
                f"    s, pol = 0, 1\n"
                f"    for x in inputs['seq']:\n"
                f"        if x >= {th}: pol = -pol\n"
                f"        s = {a} * s + pol * {b} * x + {c}\n"
                f"    return s\n"
            )
            def _f1(inp: dict[str, Any], th=th, a=a, b=b, c=c) -> int:
                s, pol = 0, 1
                for x in inp["seq"]:
                    xi = int(x)
                    if xi >= th:
                        pol = -pol
                    s = a * s + pol * b * xi + c
                return s
            return MysteryLaw(
                law_id=law_id,
                law_class=law_class,
                sub_variant=v,
                seed=seed,
                input_kind="seq_int",
                is_exact_integer=True,
                public_hint_schema="Zustandsbehaftetes Sequenz-System: `inputs = {'seq': [int, ...]}` (Labor: Länge 1..10, Werte 0..12). Rückgabe: exakter Endwert `int`.",
                reference_code=ref,
                oracle_fn=_f1,
            )
        if v == 2:
            d = rng.choice([0.5, 0.75])
            a = rng.choice([2.0, 3.0])
            b = rng.choice([0.25, 0.5])
            ref = (
                f"def run(inputs, state):\n"
                f"    pos, vel = 0.0, 0.0\n"
                f"    for x in inputs['seq']:\n"
                f"        vel = {d} * vel + {a} * float(x) - {b} * pos\n"
                f"        pos = pos + vel\n"
                f"    return pos\n"
            )
            def _f2(inp: dict[str, Any], d=d, a=a, b=b) -> float:
                pos, vel = 0.0, 0.0
                for x in inp["seq"]:
                    vel = d * vel + a * float(x) - b * pos
                    pos = pos + vel
                return round(pos, 8)
            return MysteryLaw(
                law_id=law_id,
                law_class=law_class,
                sub_variant=v,
                seed=seed,
                input_kind="seq_float",
                is_exact_integer=False,
                public_hint_schema="Kontinuierliches Gedächtnis-System: `inputs = {'seq': [float, ...]}` (Labor: Länge 1..10, Werte 0..10). Rückgabe: Endzustand `float`.",
                reference_code=ref,
                oracle_fn=_f2,
            )
        if v == 3:
            c0 = rng.choice([1, 2])
            a = rng.choice([3, 4])
            b = rng.choice([2, 5])
            mod_m = rng.choice([11, 13, 17])
            d = rng.choice([2, 3])
            ref = (
                f"def run(inputs, state):\n"
                f"    s = {c0}\n"
                f"    for x in inputs['seq']:\n"
                f"        val = {a} * s + {b} * int(x)\n"
                f"        s = (val % {mod_m}) + {d} * (val // {mod_m})\n"
                f"    return s\n"
            )
            def _f3(inp: dict[str, Any], c0=c0, a=a, b=b, mod_m=mod_m, d=d) -> int:
                s = c0
                for x in inp["seq"]:
                    val = a * s + b * int(x)
                    s = (val % mod_m) + d * (val // mod_m)
                return s
            return MysteryLaw(
                law_id=law_id,
                law_class=law_class,
                sub_variant=v,
                seed=seed,
                input_kind="seq_int",
                is_exact_integer=True,
                public_hint_schema="Zustandsbehaftetes Sequenz-System: `inputs = {'seq': [int, ...]}` (Labor: Länge 1..10, Werte 0..12). Rückgabe: exakter Endwert `int`.",
                reference_code=ref,
                oracle_fn=_f3,
            )
        th = rng.choice([4, 5])
        a = rng.choice([0.5, 0.75])
        b = rng.choice([2.0, 3.0])
        c = rng.choice([1.5, 2.5])
        ref = (
            f"def run(inputs, state):\n"
            f"    s = 0.0\n"
            f"    for x in inputs['seq']:\n"
            f"        xf = float(x)\n"
            f"        if xf >= {th}:\n"
            f"            s = {a} * s + {b} * xf * xf\n"
            f"        else:\n"
            f"            s = {a} * s + {c} * xf\n"
            f"    return s\n"
        )
        def _f4(inp: dict[str, Any], th=th, a=a, b=b, c=c) -> float:
            s = 0.0
            for x in inp["seq"]:
                xf = float(x)
                s = (a * s + b * xf * xf) if xf >= th else (a * s + c * xf)
            return round(s, 8)
        return MysteryLaw(
            law_id=law_id,
            law_class=law_class,
            sub_variant=v,
            seed=seed,
            input_kind="seq_float",
            is_exact_integer=False,
            public_hint_schema="Kontinuierliches Gedächtnis-System: `inputs = {'seq': [float, ...]}` (Labor: Länge 1..10, Werte 0..10). Rückgabe: Endzustand `float`.",
            reference_code=ref,
            oracle_fn=_f4,
        )

    # Klasse IV — Zweistufige Baustein-Gesetze (Compositional Laws)
    v = sub_variant % 5
    if v == 0:
        a = rng.choice([2, 3, 4])
        b = rng.choice([3, 4, 6])
        c = rng.choice([2, 3])
        d = rng.choice([1.5, 2.0, 2.5])
        ref = (
            f"def run(inputs, state):\n"
            f"    u, v, w = float(inputs['u']), float(inputs['v']), float(inputs['w'])\n"
            f"    z = u * u + {a} * v * v\n"
            f"    q = v - {c} * w\n"
            f"    return ({b} * z) / (1.0 + q * q) + {d} * q\n"
        )
        fn = lambda inp, a=a, b=b, c=c, d=d: round(
            (b * (float(inp["u"]) ** 2 + a * float(inp["v"]) ** 2))
            / (1.0 + (float(inp["v"]) - c * float(inp["w"])) ** 2)
            + d * (float(inp["v"]) - c * float(inp["w"])),
            8,
        )
        return MysteryLaw(
            law_id=law_id,
            law_class=law_class,
            sub_variant=v,
            seed=seed,
            input_kind="uvw_float",
            is_exact_integer=False,
            public_hint_schema="Kontinuierliches 3-Variablen-System: `inputs = {'u': float, 'v': float, 'w': float}` (Laborbereich 0.0 <= u,v,w <= 25.0). Rückgabe: `float`.",
            reference_code=ref,
            oracle_fn=fn,
        )
    if v == 1:
        a = rng.choice([2, 3])
        b = rng.choice([2, 3, 4])
        p = rng.choice([5, 7])
        ref = (
            f"def run(inputs, state):\n"
            f"    u, v, w = int(inputs['u']), int(inputs['v']), int(inputs['w'])\n"
            f"    g = math.gcd(u, v)\n"
            f"    up, vp = u // g, v // g\n"
            f"    tw, r = 0, math.isqrt(w)\n"
            f"    for d in range(1, r + 1):\n"
            f"        if w % d == 0: tw += 2 if d * d != w else 1\n"
            f"    return {a} * g * g * tw + {b} * (up + vp) * (w % {p})\n"
        )
        fn = lambda inp, a=a, b=b, p=p: (
            a * (math.gcd(int(inp["u"]), int(inp["v"])) ** 2) * _tau_divisors(int(inp["w"]))
            + b
            * (int(inp["u"]) // math.gcd(int(inp["u"]), int(inp["v"])) + int(inp["v"]) // math.gcd(int(inp["u"]), int(inp["v"])))
            * (int(inp["w"]) % p)
        )
        return MysteryLaw(
            law_id=law_id,
            law_class=law_class,
            sub_variant=v,
            seed=seed,
            input_kind="uvw_int",
            is_exact_integer=True,
            public_hint_schema="Diskretes ganzzahliges System: `inputs = {'u': int, 'v': int, 'w': int}` (Laborbereich 1 <= u,v,w <= 30). Rückgabe: exakter `int`!",
            reference_code=ref,
            oracle_fn=fn,
        )
    if v == 2:
        a = rng.choice([2, 3])
        b = rng.choice([2, 3, 4])
        c = rng.choice([2, 5])
        d = rng.choice([0.5, 1.5])
        ref = (
            f"def run(inputs, state):\n"
            f"    u, v, w = float(inputs['u']), float(inputs['v']), float(inputs['w'])\n"
            f"    z = u * v - {a} * w * w\n"
            f"    if z >= 0:\n"
            f"        return {b} * z + {c} * (u + v)\n"
            f"    return -{d} * z * z + {c} * (u + v)\n"
        )
        def _fiv2(inp: dict[str, Any], a=a, b=b, c=c, d=d) -> float:
            u, v_, w = float(inp["u"]), float(inp["v"]), float(inp["w"])
            z = u * v_ - a * w * w
            if z >= 0:
                return round(b * z + c * (u + v_), 8)
            return round(-d * z * z + c * (u + v_), 8)
        return MysteryLaw(
            law_id=law_id,
            law_class=law_class,
            sub_variant=v,
            seed=seed,
            input_kind="uvw_float",
            is_exact_integer=False,
            public_hint_schema="Kontinuierliches 3-Variablen-System: `inputs = {'u': float, 'v': float, 'w': float}` (Laborbereich 0.0 <= u,v,w <= 25.0). Rückgabe: `float`.",
            reference_code=ref,
            oracle_fn=_fiv2,
        )
    if v == 3:
        a = rng.choice([2, 3])
        b = rng.choice([1, 2])
        c = rng.choice([3, 5])
        ref = (
            f"def run(inputs, state):\n"
            f"    u = int(inputs['u'])\n"
            f"    e = 0\n"
            f"    for x in inputs['seq']:\n"
            f"        xi = int(x)\n"
            f"        e += {a} * xi if xi % 2 == 0 else {b} * xi * xi\n"
            f"    tw, r = 0, math.isqrt(u)\n"
            f"    for d in range(1, r + 1):\n"
            f"        if u % d == 0: tw += 2 if d * d != u else 1\n"
            f"    return e * math.gcd(e, u) + {c} * tw\n"
        )
        def _fiv3(inp: dict[str, Any], a=a, b=b, c=c) -> int:
            u = int(inp["u"])
            e = sum((a * int(x)) if (int(x) % 2 == 0) else (b * int(x) * int(x)) for x in inp["seq"])
            return e * math.gcd(e, u) + c * _tau_divisors(u)
        return MysteryLaw(
            law_id=law_id,
            law_class=law_class,
            sub_variant=v,
            seed=seed,
            input_kind="seq_u_int",
            is_exact_integer=True,
            public_hint_schema="Gekoppeltes Sequenz- & Parameter-System: `inputs = {'seq': [int, ...], 'u': int}` (Labor: Länge 1..10, Werte 1..12, Parameter 1 <= u <= 30). Rückgabe: exakter `int`!",
            reference_code=ref,
            oracle_fn=_fiv3,
        )
    a = rng.choice([4, 9])
    b = rng.choice([2, 3])
    c = rng.choice([2, 4])
    d = rng.choice([1.5, 2.5])
    ref = (
        f"def run(inputs, state):\n"
        f"    u, v, w = float(inputs['u']), float(inputs['v']), float(inputs['w'])\n"
        f"    r = math.sqrt(u * u + {a} * v * v)\n"
        f"    q = (u + {b} * w) / (v + {c})\n"
        f"    return r * q + {d} * w\n"
    )
    fn_iv4 = lambda inp, a=a, b=b, c=c, d=d: round(
        math.sqrt(float(inp["u"]) ** 2 + a * (float(inp["v"]) ** 2))
        * ((float(inp["u"]) + b * float(inp["w"])) / (float(inp["v"]) + c))
        + d * float(inp["w"]),
        8,
    )
    return MysteryLaw(
        law_id=law_id,
        law_class=law_class,
        sub_variant=v,
        seed=seed,
        input_kind="uvw_float",
        is_exact_integer=False,
        public_hint_schema="Kontinuierliches 3-Variablen-System: `inputs = {'u': float, 'v': float, 'w': float}` (Laborbereich 0.0 <= u,v,w <= 25.0). Rückgabe: `float`.",
        reference_code=ref,
        oracle_fn=fn_iv4,
    )


def _compile_organ_callable(source_code: str) -> Callable[[dict[str, Any], dict[str, Any]], Any]:
    compiled = validate_and_compile_organ_ast(source_code)
    steps_left = [MAX_EXECUTION_STEPS]

    def _consume_fuel() -> None:
        steps_left[0] -= 1
        if steps_left[0] <= 0:
            raise OrganExecutionError(f"Schrittbudget ({MAX_EXECUTION_STEPS}) überschritten.")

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
    exec(compiled, sandbox_globals)  # noqa: S102
    run_fn = sandbox_globals["run"]

    def _call(inp: dict[str, Any], st: dict[str, Any]) -> Any:
        steps_left[0] = MAX_EXECUTION_STEPS
        try:
            out = run_fn(inp, st)
            if isinstance(out, dict):
                for k in ("y", "value", "pred", "result", "out"):
                    if k in out:
                        return out[k]
            return out
        except OrganExecutionError:
            raise
        except Exception as exc:
            raise OrganExecutionError(f"{type(exc).__name__}: {exc}") from exc

    return _call


class MysteryLabSession:
    """Aktives Experimentier-Labor (`probe_system`) mit strikter Nahbereichs-Schranke
    (verhindert jegliches Abfragen im Fern-Extrapolationsbereich!)."""

    def __init__(self, law: MysteryLaw) -> None:
        self.law = law
        self.probes_used: int = 0
        self.initial_samples: list[dict[str, Any]] = self._generate_points(tag="init", count=14, far=False)
        self.near_val_samples: list[dict[str, Any]] = self._generate_points(tag="near_val", count=40, far=False)

    def _sanitize_near_point(self, pt: dict[str, Any]) -> dict[str, Any]:
        kind = self.law.input_kind
        if kind == "uvw_float":
            return {
                "u": round(max(0.0, min(25.0, float(pt.get("u", 1.0)))), 4),
                "v": round(max(0.0, min(25.0, float(pt.get("v", 1.0)))), 4),
                "w": round(max(0.0, min(25.0, float(pt.get("w", 1.0)))), 4),
            }
        if kind == "uvw_int":
            return {
                "u": max(1, min(30, int(pt.get("u", 2)))),
                "v": max(1, min(30, int(pt.get("v", 2)))),
                "w": max(1, min(30, int(pt.get("w", 2)))),
            }
        if kind == "seq_float":
            raw_s = (list(pt["seq"]) if isinstance(pt.get("seq"), list) else [1.0])[:10]
            return {"seq": [round(max(-10.0, min(12.0, float(x))), 4) for x in raw_s]}
        if kind == "seq_int":
            raw_s = (list(pt["seq"]) if isinstance(pt.get("seq"), list) else [1])[:10]
            return {"seq": [max(0, min(12, int(x))) for x in raw_s]}
        # seq_u_int
        raw_s = (list(pt["seq"]) if isinstance(pt.get("seq"), list) else [1])[:10]
        return {
            "seq": [max(0, min(12, int(x))) for x in raw_s],
            "u": max(1, min(30, int(pt.get("u", 4)))),
        }

    def probe_system(self, points: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Führt bis zu 16 gezielte Nahbereichs-Messungen auf einmal durch (zählt `probes_used`)."""
        results: list[dict[str, Any]] = []
        for raw_pt in (points or [])[:16]:
            if not isinstance(raw_pt, dict):
                continue
            clean_pt = self._sanitize_near_point(raw_pt)
            y_val = self.law.oracle_fn(clean_pt)
            self.probes_used += 1
            results.append({"point": clean_pt, "y": y_val})
        return results

    def _generate_points(self, *, tag: str, count: int, far: bool) -> list[dict[str, Any]]:
        rng = _seeded_rng(f"{self.law.law_id}::{tag}::{far}", self.law.seed)
        kind = self.law.input_kind
        out: list[dict[str, Any]] = []

        for i in range(count):
            if not far:
                if kind == "uvw_float":
                    # Enthält bei `init` gezielt saubere Achsenpunkte plus Zufallspunkte im Nahfenster [0..14]
                    if tag == "init" and i < 4:
                        presets = [
                            {"u": 2.0, "v": 0.0, "w": 0.0},
                            {"u": 4.0, "v": 0.0, "w": 0.0},
                            {"u": 2.0, "v": 2.0, "w": 1.0},
                            {"u": 3.0, "v": 1.0, "w": 2.0},
                        ]
                        pt = presets[i]
                    else:
                        pt = {
                            "u": round(rng.uniform(0.5, 16.0), 2),
                            "v": round(rng.uniform(0.0, 16.0), 2),
                            "w": round(rng.uniform(0.0, 16.0), 2),
                        }
                elif kind == "uvw_int":
                    pt = {"u": rng.randint(1, 24), "v": rng.randint(1, 24), "w": rng.randint(1, 24)}
                elif kind == "seq_float":
                    if tag == "init" and i < 3:
                        presets_s = [{"seq": [1.0]}, {"seq": [1.0, 0.0, 0.0]}, {"seq": [2.0, 1.0]}]
                        pt = presets_s[i]
                    else:
                        ln = rng.randint(1, 8)
                        pt = {"seq": [round(rng.uniform(0.0, 8.0), 2) for _ in range(ln)]}
                elif kind == "seq_int":
                    if tag == "init" and i < 3:
                        presets_si = [{"seq": [1]}, {"seq": [2, 2]}, {"seq": [7, 1, 2]}]
                        pt = presets_si[i]
                    else:
                        ln = rng.randint(1, 8)
                        pt = {"seq": [rng.randint(0, 10) for _ in range(ln)]}
                else:
                    ln = rng.randint(1, 7)
                    pt = {"seq": [rng.randint(1, 10) for _ in range(ln)], "u": rng.randint(1, 24)}
            else:
                # 1.000 Punkte FERN-EXTRAPOLATION weit außerhalb des Nahfensters!
                if kind == "uvw_float":
                    pt = {
                        "u": round(rng.uniform(45.0, 320.0), 3),
                        "v": round(rng.uniform(35.0, 300.0), 3),
                        "w": round(rng.uniform(30.0, 280.0), 3),
                    }
                elif kind == "uvw_int":
                    pt = {
                        "u": rng.randint(150, 3200),
                        "v": rng.randint(150, 3200),
                        "w": rng.randint(150, 3200),
                    }
                elif kind == "seq_float":
                    ln = rng.randint(13, 20)
                    pt = {"seq": [round(rng.uniform(1.0, 20.0), 2) for _ in range(ln)]}
                elif kind == "seq_int":
                    ln = rng.randint(13, 20)
                    pt = {"seq": [rng.randint(0, 22) for _ in range(ln)]}
                else:
                    ln = rng.randint(13, 20)
                    pt = {"seq": [rng.randint(1, 22) for _ in range(ln)], "u": rng.randint(150, 2500)}

            out.append({"point": pt, "y": self.law.oracle_fn(pt)})
        return out

    def check_near_hypothesis(self, source_code: str) -> dict[str, Any]:
        """Prüft einen Gesetzes-Entwurf NUR im Nahbereich (`near_val_samples`, 40 Punkte) und liefert Gegenbeispiele."""
        fn = _compile_organ_callable(source_code)
        loc = count_clean_loc(source_code)
        exact_hits = 0
        rel_errors: list[float] = []
        counterexamples: list[dict[str, Any]] = []

        for s in self.near_val_samples:
            pred = fn(dict(s["point"]), {})
            if pred is None or isinstance(pred, bool) or not isinstance(pred, (int, float)) or not math.isfinite(float(pred)):
                raise OrganExecutionError(f"Ungültiger Rückgabewert: {pred!r}")
            y_true = s["y"]
            if self.law.is_exact_integer:
                if isinstance(pred, int):
                    diff = abs(pred - int(y_true))
                    is_ok = diff == 0
                else:
                    diff = abs(int(round(float(pred))) - int(y_true))
                    is_ok = (diff == 0) and (abs(float(pred) - round(float(pred))) < 1e-6)
                rel_err = float(diff) / max(1.0, abs(float(y_true)))
            else:
                diff = abs(float(pred) - float(y_true))
                rel_err = diff / max(1.0, abs(float(y_true)))
                is_ok = rel_err < 1e-6

            rel_errors.append(rel_err)
            if is_ok:
                exact_hits += 1
            elif len(counterexamples) < 4:
                counterexamples.append(
                    {
                        "point": s["point"],
                        "predicted": round(float(pred), 6) if not self.law.is_exact_integer else pred,
                        "true_y": y_true,
                        "rel_err": round(rel_err, 6),
                    }
                )

        max_rel = max(rel_errors) if rel_errors else 999.0
        mean_rel = sum(rel_errors) / max(1, len(rel_errors))
        return {
            "near_exact_matches": exact_hits,
            "near_total": len(self.near_val_samples),
            "near_perfect": exact_hits == len(self.near_val_samples),
            "near_max_rel_error": round(max_rel, 8),
            "near_mean_rel_error": round(mean_rel, 8),
            "loc": loc,
            "counterexamples": counterexamples,
        }

    def evaluate_on_observed(self, source_code: str, observed_samples: list[dict[str, Any]]) -> dict[str, Any]:
        """Berechnet auf den vom Forscher/Elternteil selbst gemessenen Laborpunkten (`observed_samples`)
        exakte Schnitt-Treffer sowie die Residuen-Tabelle `delta_y = true_y - predicted` für das Gegen-Elternteil."""
        fn = _compile_organ_callable(source_code)
        hits = 0
        residuals: list[dict[str, Any]] = []
        exact_pts: list[dict[str, Any]] = []
        for s in observed_samples:
            pred = fn(dict(s["point"]), {})
            if pred is None or isinstance(pred, bool) or not isinstance(pred, (int, float)) or not math.isfinite(float(pred)):
                continue
            y_true = s["y"]
            if self.law.is_exact_integer:
                p_int = pred if isinstance(pred, int) else int(round(float(pred)))
                delta = int(y_true) - p_int
                ok = (delta == 0) and (isinstance(pred, int) or abs(float(pred) - round(float(pred))) < 1e-6)
            else:
                delta_f = float(y_true) - float(pred)
                delta = round(delta_f, 6)
                ok = abs(delta_f) / max(1.0, abs(float(y_true))) < 1e-6
            if ok:
                hits += 1
                if len(exact_pts) < 4:
                    exact_pts.append(s["point"])
            elif len(residuals) < 8:
                residuals.append(
                    {
                        "point": s["point"],
                        "true_y": y_true,
                        "pred": pred if isinstance(pred, int) else round(float(pred), 6),
                        "delta_y": delta,
                    }
                )
        return {
            "obs_hits": hits,
            "obs_total": len(observed_samples),
            "exact_slice_examples": exact_pts,
            "residuals": residuals,
        }


def evaluate_law_on_far_extrapolation(law: MysteryLaw, source_code: str, n_points: int = 1000) -> dict[str, Any]:
    """Der unbestechliche 1.000-Punkte-Fern-Extrapolations-Prüfer (Wahrheits-Orakel am Studien-Ende)."""
    t0 = time.perf_counter()
    lab = MysteryLabSession(law)
    far_samples = lab._generate_points(tag="holdout_far_1000", count=n_points, far=True)
    loc = count_clean_loc(source_code)

    try:
        fn = _compile_organ_callable(source_code)
    except Exception as exc:
        return {
            "exact_solved": False,
            "exact_matches": 0,
            "n_points": n_points,
            "exact_match_rate": 0.0,
            "max_rel_error": 999.0,
            "mean_rel_error": 999.0,
            "loc": loc,
            "eval_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "error": str(exc),
        }

    exact_hits = 0
    rel_errors: list[float] = []
    for s in far_samples:
        try:
            pred = fn(dict(s["point"]), {})
            if pred is None or isinstance(pred, bool) or not isinstance(pred, (int, float)) or not math.isfinite(float(pred)):
                rel_errors.append(999.0)
                continue
            y_true = s["y"]
            if law.is_exact_integer:
                if isinstance(pred, int):
                    diff = abs(pred - int(y_true))
                    ok = diff == 0
                else:
                    diff = abs(int(round(float(pred))) - int(y_true))
                    ok = (diff == 0) and (abs(float(pred) - round(float(pred))) < 1e-5)
                rel = float(diff) / max(1.0, abs(float(y_true)))
            else:
                diff = abs(float(pred) - float(y_true))
                rel = diff / max(1.0, abs(float(y_true)))
                ok = rel < 1e-4
            if ok:
                exact_hits += 1
            rel_errors.append(min(999.0, rel))
        except Exception:
            rel_errors.append(999.0)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    max_rel = max(rel_errors) if rel_errors else 999.0
    mean_rel = sum(rel_errors) / max(1, len(rel_errors))
    rate = exact_hits / max(1, n_points)

    if law.is_exact_integer:
        solved = exact_hits == n_points
    else:
        solved = (rate >= 0.999) and (max_rel < 1e-4)

    return {
        "exact_solved": solved,
        "exact_matches": exact_hits,
        "n_points": n_points,
        "exact_match_rate": round(rate, 4),
        "max_rel_error": round(max_rel, 8),
        "mean_rel_error": round(mean_rel, 8),
        "loc": loc,
        "eval_ms": elapsed_ms,
    }


def run_microscope_sensors(
    microscope_codes: list[tuple[str, str]],
    samples: list[dict[str, Any]],
    input_kind: str,
) -> dict[str, Any]:
    """Führt vererbte/evolvierte Mathematische Mikroskop- & Solver-Organe auf gesammelten Labor-Messungen aus."""
    insights: dict[str, Any] = {}
    t_pts = [dict(s["point"]) for s in samples[:4] if isinstance(s.get("point"), dict)]
    for name, code in microscope_codes[:8]:
        try:
            fn = _compile_organ_callable(code)
            raw = fn({"samples": samples[:120], "test_points": t_pts, "input_kind": input_kind}, {})
            if isinstance(raw, dict) and raw:
                dumped = json.dumps(raw, ensure_ascii=False)
                insights[name] = raw if len(dumped) <= 420 else {"compact_signal": dumped[:400]}
            elif raw is not None and raw != {}:
                dumped = json.dumps(raw, ensure_ascii=False)
                insights[name] = {"signal": raw if len(dumped) <= 420 else dumped[:400]}
        except Exception:
            continue
    return insights


def evaluate_habitat_law_organ(source_code: str, base_seed: int) -> dict[str, Any]:
    """Prüft im lebenden Habitat Luminea (`Tick 99+`, strikt isolierter Seed-Raum `300_000..499_999`),
    wie wirksam ein von Vividen geschmiedetes Analyse-/Gleichungslöser-Organ unbekannte Systeme durchdringt."""
    fn = _compile_organ_callable(source_code)
    loc = count_clean_loc(source_code)
    classes = ("class1_physics", "class2_numtheory", "class3_stateful", "class4_compositional")
    diag_domains = 0
    total_test_hits = 0
    total_test_pts = 0
    best_domain_hits = 0

    for c_idx, cls_name in enumerate(classes):
        sd = 300_000 + ((abs(int(base_seed)) + c_idx * 97) % 190_000)
        hlaw = build_mystery_law(f"HAB-{sd}", cls_name, (sd + c_idx) % 5, sd)
        hlab = MysteryLabSession(hlaw)
        # Strukturierte + zufällige Messpunkte analog echter Laborarbeit
        extra: list[dict[str, Any]] = []
        if hlaw.input_kind == "uvw_int":
            extra = hlab.probe_system(
                [
                    {"u": 2, "v": 1, "w": 1}, {"u": 3, "v": 1, "w": 1}, {"u": 4, "v": 2, "w": 3},
                    {"u": 6, "v": 3, "w": 5}, {"u": 12, "v": 8, "w": 7}, {"u": 5, "v": 5, "w": 2},
                ]
            )
        elif hlaw.input_kind == "uvw_float":
            extra = hlab.probe_system(
                [
                    {"u": 1.0, "v": 0.0, "w": 0.0}, {"u": 3.0, "v": 0.0, "w": 0.0},
                    {"u": 0.0, "v": 2.0, "w": 0.0}, {"u": 2.0, "v": 4.0, "w": 2.0},
                ]
            )
        samples = (hlab.initial_samples + extra)[:28]
        val_slice = hlab.near_val_samples[:8]
        test_pts = [dict(x["point"]) for x in val_slice]
        try:
            out = fn({"samples": samples, "test_points": test_pts, "input_kind": hlaw.input_kind}, {})
        except Exception:
            continue
        if isinstance(out, dict) and len(out) > 0:
            diag_domains += 1
            preds = out.get("predicted_test_y")
            if isinstance(preds, list) and len(preds) == len(val_slice):
                dom_hits = 0
                for pr, vs in zip(preds, val_slice):
                    if pr is None or isinstance(pr, bool) or not isinstance(pr, (int, float)) or not math.isfinite(float(pr)):
                        continue
                    yt = vs["y"]
                    if hlaw.is_exact_integer:
                        p_i = pr if isinstance(pr, int) else int(round(float(pr)))
                        ok = (p_i == int(yt)) and (isinstance(pr, int) or abs(float(pr) - round(float(pr))) < 1e-5)
                    else:
                        ok = abs(float(pr) - float(yt)) / max(1.0, abs(float(yt))) < 1e-4
                    if ok:
                        dom_hits += 1
                total_test_hits += dom_hits
                total_test_pts += len(val_slice)
                best_domain_hits = max(best_domain_hits, dom_hits)
            else:
                total_test_pts += len(val_slice)
        else:
            total_test_pts += len(val_slice)

    diag_ratio = diag_domains / 4.0
    solve_ratio = best_domain_hits / 8.0
    overall_solve = total_test_hits / max(1, total_test_pts)
    efficacy = round(min(0.99, 0.22 + 0.23 * diag_ratio + 0.35 * solve_ratio + 0.20 * overall_solve), 4)
    hint = (
        "Exzellenter aktiver Gleichungslöser (`predicted_test_y` trifft ungesehene Punkte exakt)!"
        if best_domain_hits >= 6
        else (
            "Guter Diagnose-Sensor — baue als Nächstes eine echte Gauß-/Basis-Elimination ein, die `predicted_test_y` für `inputs['test_points']` exakt berechnet!"
            if diag_domains >= 1
            else "Organ lieferte noch kein valides Diagnose-Dict auf `inputs['samples']`."
        )
    )
    return {
        "diag_domains": diag_domains,
        "best_domain_hits": best_domain_hits,
        "total_test_hits": total_test_hits,
        "total_test_pts": max(1, total_test_pts),
        "efficacy": efficacy,
        "loc": loc,
        "hint": hint,
    }
