"""Schicht 2 der Luminea-Wirklichkeit — Interaktives 2D-Wellen-, Resonanz- & Struktur-Feld.

Kein Mittelaltermarkt, keine vorgefertigten „Gärten“ oder „Häuser“:
Luminea ist ein kontinuierlich schwingendes `W × H`-Gitterfeld unter vier universellen
mathematisch-physikalischen Mikro-Gesetzen:
1. Energie- & Wellen-Kopplung: Externe Rohströme (`ch_alpha..delta`) speisen Wanderwellen
   und freie Energiepotenziale in das 2D-Feld ein; gedämpfte 2D-Wellengleichung überträgt
   Impulse durch das Medium (`impedance`).
2. Resonanz-Gesetz (Erkenntnis schlägt blindes Pflücken): Jede Zelle besitzt eine aus ihren
   lokalen Feldgrößen + Außenströmen berechenbare Resonanzfrequenz `omega_star`. Blindes
   Zugreifen liefert im frischen Feld eine kleine Starthilfe („Freiheitsgrade statt Bremsen“),
   präzise abgestimmte Resonanz-Kopplung vervielfacht die Ausbeute jedoch um bis zu 3,5×!
   Übersteuertes Fehl-Koppeln an hochenergetischen Spitzen erzeugt spürbaren Rückstoß
   (`recoil_damage`) + ein konkretes Fehler-Delta für den Selbstkritik- & Pivot-Loop.
3. Erschöpfliche Komfortzonen (`novelty_exhaustion`, Grundgesetz 3): Wer am selben Fleck
   immer weiter aberntet, treibt die lokale Erschöpfung Richtung 1,0 (Ertrag sinkt gegen 0).
   Bewegung, Exploration und Methodenwechsel sind physikalische Überlebensbedingung.
4. Dauerhafte Formbarkeit (`FieldStructure`): Vividen können stabile physikalische Strukturen
   (`resonator`, `capacitor`, `lens`, `beacon`) in Zellen prägen, die Wellen fokussieren,
   Energie puffern oder Sinnesreichweite erhöhen – nutzbar auch für kommende Generationen!
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any

STRUCTURE_KINDS: tuple[str, ...] = ("resonator", "capacitor", "lens", "beacon")


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(val)))


@dataclass
class FieldStructure:
    """Eine von einem Vividen dauerhaft ins 2D-Gitter geprägte physikalische Feld-Struktur."""

    structure_id: str
    kind: str              # "resonator" | "capacitor" | "lens" | "beacon"
    x: int
    y: int
    creator_id: str
    creator_name: str
    created_tick: int
    tuning_param: float    # 0.0 .. 1.0 (z. B. Eigenfrequenz oder Fokus-Koeffizient)
    stored_energy: float = 0.0
    integrity: float = 1.0 # 1.0 -> 0.0 langsamer Verschleiß über Jahrzehnte ohne Wartung
    signal_tag: str = ""


@dataclass
class LumineaRegime:
    """Live justierbare Naturkonstanten (anpassbar ohne Reset / ohne Auslöschung der Evolution!)."""

    grid_width: int = 16
    grid_height: int = 16
    basal_energy_drain: float = 0.045
    step_action_cost: float = 0.012
    novelty_decay_per_harvest: float = 0.28
    novelty_recovery_per_tick: float = 0.025
    wave_damping: float = 0.86
    wave_coupling: float = 0.22
    external_drive_gain: float = 0.35
    turbulence_intensity: float = 0.08
    cataclysm_pulse: float = 0.0

    @classmethod
    def from_dict(cls, cfg: dict[str, Any]) -> LumineaRegime:
        valid = {k: cfg[k] for k in cls.__dataclass_fields__ if k in cfg}
        return cls(**valid)


class LumineaField:
    """Das interaktive 2D-Physik-Habitat von Luminea inklusive 5 Ur-Sinnen & 4 Feld-Aktuatoren."""

    def __init__(self, regime: LumineaRegime | None = None, *, seed: int = 42) -> None:
        self.regime = regime or LumineaRegime()
        self.width = int(self.regime.grid_width)
        self.height = int(self.regime.grid_height)
        self._rng = random.Random(seed)
        self.tick: int = 0
        self._struct_seq: int = 0

        # 2D-Gitterfelder [y][x]
        self.potential: list[list[float]] = []
        self.wave: list[list[float]] = []
        self.wave_vel: list[list[float]] = []
        self.impedance: list[list[float]] = []
        self.novelty_exhaustion: list[list[float]] = []
        self.structures: dict[tuple[int, int], FieldStructure] = {}
        self.prev_external_channels: dict[str, float] = {
            "ch_alpha": 0.5,
            "ch_beta": 0.3,
            "ch_gamma": 0.5,
            "ch_delta": 0.5,
        }
        self.last_external_channels: dict[str, float] = {
            "ch_alpha": 0.5,
            "ch_beta": 0.3,
            "ch_gamma": 0.5,
            "ch_delta": 0.5,
        }
        self._init_grid()

    def _init_grid(self) -> None:
        w, h = self.width, self.height
        self.potential = [[0.0 for _ in range(w)] for _ in range(h)]
        self.wave = [[0.0 for _ in range(w)] for _ in range(h)]
        self.wave_vel = [[0.0 for _ in range(w)] for _ in range(h)]
        self.impedance = [[1.0 for _ in range(w)] for _ in range(h)]
        self.novelty_exhaustion = [[0.0 for _ in range(w)] for _ in range(h)]

        for y in range(h):
            for x in range(w):
                # Sanfte topologische Struktur im Medium: leitende Adern, dichte Knoten & Becken
                nx, ny = x / w, y / h
                z = (
                    0.85
                    + 0.45 * math.sin(2.0 * math.pi * nx * 2.0 + 0.7 * math.cos(2.0 * math.pi * ny))
                    + 0.25 * math.cos(2.0 * math.pi * ny * 3.0)
                )
                self.impedance[y][x] = round(_clamp(z, 0.25, 1.85), 4)
                p0 = 0.55 + 0.30 * math.sin(math.pi * nx) * math.sin(math.pi * ny) + self._rng.uniform(-0.06, 0.06)
                self.potential[y][x] = round(_clamp(p0, 0.20, 1.40), 4)

    def update_regime_live(self, overrides: dict[str, Any]) -> LumineaRegime:
        """Passt Umwelt- & Selektionskonstanten sanft im laufenden Betrieb an (OHNE Welt-Reset!)."""
        merged = self.regime.__dict__.copy()
        for k, v in overrides.items():
            if k in merged and k not in ("grid_width", "grid_height"):
                merged[k] = float(v)
        self.regime = LumineaRegime.from_dict(merged)
        return self.regime

    def wrap(self, x: int, y: int) -> tuple[int, int]:
        """Toroidale Topologie ohne künstliche harte Kartenränder."""
        return (int(x) % self.width, int(y) % self.height)

    def true_resonant_frequency(self, x: int, y: int) -> float:
        """Das entdeckbare physikalische Kopplungs-Gesetz von Luminea an Koordinate (x, y).

        Hängt nichtlinear, aber deterministisch von lokaler Impedanz Z(x,y), lokaler Welle psi(x,y)
        und dem Kreuzprodukt der anonymen Außenströme ab – ein Vivide mit klugem Python-Sensor-Organ
        kann diese Funktion durch Messreihen entschlüsseln und seine Energieausbeute verdreifachen!
        """
        wx, wy = self.wrap(x, y)
        z = self.impedance[wy][wx]
        psi = self.wave[wy][wx]
        ca = self.last_external_channels.get("ch_alpha", 0.5)
        cd = self.last_external_channels.get("ch_delta", 0.5)
        cb_prev = self.prev_external_channels.get("ch_beta", ca)
        cg = self.last_external_channels.get("ch_gamma", cd)
        cross_lag = 0.045 * (cb_prev - cg)
        raw_omega = (0.38 * (1.0 / (0.4 + z)) + 0.34 * ca + 0.18 * cd + 0.10 * math.tanh(psi) + cross_lag + 0.10) % 1.0
        struct = self.structures.get((wx, wy))
        if struct and struct.kind == "resonator":
            # Ein gebauter Resonator zieht die lokale Eigenfrequenz stabil Richtung seines Tuning-Parameters!
            raw_omega = 0.55 * struct.tuning_param + 0.45 * raw_omega
        return round(_clamp(raw_omega, 0.02, 0.98), 4)

    def step_physics(self, *, tick: int, external_packet: dict[str, Any]) -> dict[str, Any]:
        """Schreibt die 2D-Feldphysik um einen Welt-Tick fort."""
        self.tick = tick
        self.prev_external_channels = dict(self.last_external_channels)
        ch_map = external_packet.get("channels", {})
        for cid in ("ch_alpha", "ch_beta", "ch_gamma", "ch_delta"):
            if cid in ch_map:
                self.last_external_channels[cid] = float(ch_map[cid]["current"])

        ca = self.last_external_channels["ch_alpha"]
        cb = self.last_external_channels["ch_beta"]
        cg = self.last_external_channels["ch_gamma"]
        cd = self.last_external_channels["ch_delta"]

        w, h = self.width, self.height
        reg = self.regime

        # 1. 2D-Wellengleichung mit 4er-Nachbarschafts-Laplace & Impedanz-Brechung
        next_vel = [[0.0 for _ in range(w)] for _ in range(h)]
        next_wave = [[0.0 for _ in range(w)] for _ in range(h)]

        # Wanderndes kosmisches Einspeise-Zentrum (verhindert ewiges Sitzenbleiben an einem Ort!)
        hotspot_x = (tick * 0.41 + 6.0 * cd) % w
        hotspot_y = (tick * 0.29 + 6.0 * ca) % h

        for y in range(h):
            for x in range(w):
                lap = (
                    self.wave[y][(x - 1) % w]
                    + self.wave[y][(x + 1) % w]
                    + self.wave[(y - 1) % h][x]
                    + self.wave[(y + 1) % h][x]
                    - 4.0 * self.wave[y][x]
                )
                inv_z = 1.0 / max(0.20, self.impedance[y][x])
                source_drive = 0.08 * (ca - 0.5) * math.sin(0.5 * tick + 0.4 * x) + 0.06 * (cb - 0.35) * math.cos(0.4 * y - 0.3 * tick)
                vel = reg.wave_damping * (self.wave_vel[y][x] + reg.wave_coupling * inv_z * lap + source_drive)
                if reg.turbulence_intensity > 0 and cb > 0.62:
                    vel += self._rng.uniform(-1.0, 1.0) * reg.turbulence_intensity * 0.15
                next_vel[y][x] = _clamp(vel, -0.95, 0.95)
                next_wave[y][x] = round(_clamp(self.wave[y][x] + next_vel[y][x], -1.0, 1.0), 5)

        self.wave_vel = next_vel
        self.wave = next_wave

        # 2. Potenzial-Nachspeisung & Erholung erschöpfter Zonen + Wirkung gebauter Feld-Strukturen
        for y in range(h):
            for x in range(w):
                # Toroidaler Abstand zum wandernden Einspeise-Strom
                dx = min(abs(x - hotspot_x), w - abs(x - hotspot_x))
                dy = min(abs(y - hotspot_y), h - abs(y - hotspot_y))
                dist_sq = dx * dx + dy * dy
                beam_inflow = reg.external_drive_gain * (0.35 + 0.65 * cg) * math.exp(-dist_sq / 14.0)
                wave_pump = 0.045 * abs(self.wave[y][x])

                # Erholung von Novelty-Exhaustion (langsam, sodass Weiterziehen klar im Vorteil ist)
                self.novelty_exhaustion[y][x] = round(
                    max(0.0, self.novelty_exhaustion[y][x] - reg.novelty_recovery_per_tick), 4
                )

                # Natürliche Dissipation + offene Wellen- & Struktur-Akkumulation (bis 8.0 statt künstlicher 2.0-Decke)
                new_p = self.potential[y][x] * (0.965 - 0.08 * reg.cataclysm_pulse) + beam_inflow * 0.24 + wave_pump
                self.potential[y][x] = round(_clamp(new_p, 0.05, 8.00), 4)

        # 3. Aktive Physik dauerhafter Feld-Strukturen
        expired_coords: list[tuple[int, int]] = []
        for (sx, sy), st in self.structures.items():
            st.integrity = round(max(0.0, st.integrity - 0.005), 4)
            if st.integrity <= 0.0:
                expired_coords.append((sx, sy))
                continue
            if st.kind == "resonator":
                self.potential[sy][sx] = round(_clamp(self.potential[sy][sx] + 0.065 * st.integrity, 0.05, 8.0), 4)
            elif st.kind == "capacitor":
                # Puffert Überschuss (> 1.0) bis 5.0 und gibt bei Bedarf (< 0.70) kräftige Reserve zurück!
                if self.potential[sy][sx] > 1.05 and st.stored_energy < 5.00:
                    take = min(0.18, self.potential[sy][sx] - 1.0, 5.00 - st.stored_energy)
                    self.potential[sy][sx] = round(self.potential[sy][sx] - take, 4)
                    st.stored_energy = round(st.stored_energy + take, 4)
                elif self.potential[sy][sx] < 0.70 and st.stored_energy > 0.02:
                    give = min(0.16, st.stored_energy)
                    self.potential[sy][sx] = round(self.potential[sy][sx] + give, 4)
                    st.stored_energy = round(st.stored_energy - give, 4)
            elif st.kind == "beacon":
                self.wave[sy][sx] = round(_clamp(self.wave[sy][sx] + 0.22 * math.sin(tick * st.tuning_param * 2.0 * math.pi), -1.0, 1.0), 5)

        for c in expired_coords:
            del self.structures[c]

        mean_pot = sum(sum(row) for row in self.potential) / (w * h)
        return {
            "tick": tick,
            "mean_potential": round(mean_pot, 4),
            "hotspot": [round(hotspot_x, 2), round(hotspot_y, 2)],
            "active_structures": len(self.structures),
        }

    # ------------------------------------------------------------------
    # DIE 5 ANGEBORENEN UR-SINNE (Sofort klar & handlungsfähig im Nahbereich!)
    # ------------------------------------------------------------------
    def sense_immediate(
        self,
        *,
        x: int,
        y: int,
        sensory_acuity: float = 0.75,
        own_energy: float = 0.8,
        pivot_potential: float = 0.0,
        cognitive_bandwidth: str = "standard",
        nearby_peers: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Liefert die 5 unmittelbaren Ur-Sinne rund um (x, y) — ohne menschliche Kulissen-Etiketten."""
        wx, wy = self.wrap(x, y)
        noise_scale = max(0.0, (1.0 - _clamp(sensory_acuity, 0.2, 1.0)) * 0.08)

        # Bonus durch eine gebaute `lens`-Struktur am Standort: weitet Sicht von r=1 (3x3) auf r=2 (5x5) & dämpft Rauschen!
        local_struct = self.structures.get((wx, wy))
        radius = 2 if (local_struct and local_struct.kind == "lens") else 1
        if local_struct and local_struct.kind == "lens":
            noise_scale *= 0.25

        def _noisy(v: float) -> float:
            if noise_scale <= 0.0001:
                return round(v, 4)
            return round(v + self._rng.uniform(-noise_scale, noise_scale), 4)

        # 1. Ur-Sinn 1: Feld-Leuchten (`luminance_patch` — wie Sehen im Nahbereich)
        patch: list[list[float]] = []
        visible_structures: list[dict[str, Any]] = []
        best_dx, best_dy, best_eff_p = 0, 0, -1.0

        for dy in range(-radius, radius + 1):
            row_vals: list[float] = []
            for dx in range(-radius, radius + 1):
                cx, cy = self.wrap(wx + dx, wy + dy)
                eff_p = self.potential[cy][cx] * (1.0 - 0.85 * self.novelty_exhaustion[cy][cx])
                row_vals.append(_noisy(self.potential[cy][cx]))
                if (dx != 0 or dy != 0) and eff_p > best_eff_p:
                    best_eff_p = eff_p
                    best_dx, best_dy = (1 if dx > 0 else (-1 if dx < 0 else 0)), (1 if dy > 0 else (-1 if dy < 0 else 0))
                st = self.structures.get((cx, cy))
                if st is not None:
                    visible_structures.append(
                        {
                            "rel": [dx, dy],
                            "kind": st.kind,
                            "tuning": st.tuning_param,
                            "integrity": round(st.integrity, 2),
                            "tag": st.signal_tag,
                        }
                    )
            patch.append(row_vals)

        # 2. Ur-Sinn 2: Schwingung (`vibration_sense` — lokales Wellenfeld + kurzer Rohpuls der Außenkanäle)
        vibration = {
            "local_wave": _noisy(self.wave[wy][wx]),
            "local_wave_velocity": _noisy(self.wave_vel[wy][wx]),
            "ambient_channels": {k: _noisy(v) for k, v in self.last_external_channels.items()},
        }

        # 3. Ur-Sinn 3: Kontakt & Widerstand (`tactile_sense` — Impedanz & lokale Abnutzung/Erschöpfung)
        tactile = {
            "medium_impedance": _noisy(self.impedance[wy][wx]),
            "local_depletion": round(self.novelty_exhaustion[wy][wx], 3),
            "standing_on_structure": local_struct.kind if local_struct else None,
        }

        # 4. Ur-Sinn 4: Gradienten-Spur (`gradient_sense` — unmittelbarer Richtungs-Kompass zu frischer Energie)
        here_eff = self.potential[wy][wx] * (1.0 - 0.85 * self.novelty_exhaustion[wy][wx])
        gradient = {
            "effective_here": round(here_eff, 4),
            "strongest_step": [best_dx, best_dy],
            "slope_delta": round(best_eff_p - here_eff, 4),
        }

        # 5. Ur-Sinn 5: Eigen-Drift & Körperladung (`proprioception`)
        proprioception = {
            "pos": [wx, wy],
            "energy": round(own_energy, 4),
            "pivot_charge": round(pivot_potential, 4),
            "bandwidth_mode": cognitive_bandwidth,
        }

        return {
            "luminance_patch": patch,
            "visible_structures": visible_structures,
            "nearby_vividen": nearby_peers or [],
            "vibration_sense": vibration,
            "tactile_sense": tactile,
            "gradient_sense": gradient,
            "proprioception": proprioception,
        }

    # ------------------------------------------------------------------
    # DIE 4 PHYSISCHEN FELD-AKTUATOREN
    # ------------------------------------------------------------------
    def actuate_move(self, x: int, y: int, dx: int, dy: int) -> tuple[int, int, float]:
        """Bewegt einen Vividen um maximal (-2..+2, -2..+2); Kosten skalieren leicht mit lokaler Impedanz."""
        step_x = int(_clamp(dx, -2, 2))
        step_y = int(_clamp(dy, -2, 2))
        nx, ny = self.wrap(x + step_x, y + step_y)
        dist = math.sqrt(step_x * step_x + step_y * step_y)
        cost = round(0.008 * dist * (0.7 + 0.3 * self.impedance[ny][nx]), 4)
        return nx, ny, cost

    def actuate_pulse(self, x: int, y: int, *, amplitude: float, frequency_hint: float) -> dict[str, Any]:
        """Sendet einen aktiven Prüf-Impuls ins Feld und misst das unmittelbare Resonanz-Echo!

        So funktioniert aktives Experimentieren ('Tasten & Anklopfen'): Der Rückstoß verrät,
        ob `frequency_hint` zu niedrig oder zu hoch gegenüber der wahren Eigenfrequenz lag!
        """
        wx, wy = self.wrap(x, y)
        amp = _clamp(amplitude, -0.6, 0.6)
        freq = _clamp(frequency_hint, 0.0, 1.0)
        self.wave_vel[wy][wx] = _clamp(self.wave_vel[wy][wx] + amp * 0.45, -0.95, 0.95)

        omega_true = self.true_resonant_frequency(wx, wy)
        signed_detune = round(freq - omega_true, 4)
        resonance_response = round(math.exp(-12.0 * (signed_detune ** 2)), 4)
        # Bloßes Anklopfen ohne Instrument liefert nur grobes biologisches Richtungsgefühl (±0.068);
        # erst eine selbstgebaute `lens`-Struktur am Ort schärft die Roh-Messung auf ±0.012!
        local_st = self.structures.get((wx, wy))
        probe_noise = 0.012 if (local_st and local_st.kind == "lens") else 0.068

        return {
            "echo_resonance": resonance_response,  # 1.00 = exakter Volltreffer auf Eigenfrequenz!
            "detune_direction": "too_high" if signed_detune > 0.035 else ("too_low" if signed_detune < -0.035 else "locked"),
            "signed_detune_estimate": round(signed_detune + self._rng.uniform(-probe_noise, probe_noise), 4),
            "energy_cost": 0.010,
        }

    def actuate_couple_energy(
        self,
        x: int,
        y: int,
        *,
        tuning_freq: float | None = None,
        overdrive: bool = False,
    ) -> dict[str, Any]:
        """Koppelt Energie aus dem lokalen Feldpunkt (Belohnt Erkenntnis, bestraft Bequemlichkeit!)."""
        wx, wy = self.wrap(x, y)
        avail = self.potential[wy][wx]
        exhaustion = self.novelty_exhaustion[wy][wx]
        freshness = max(0.04, 1.0 - 0.92 * exhaustion)

        omega_true = self.true_resonant_frequency(wx, wy)
        if tuning_freq is None:
            # Ungezielter Basis-Zugriff („Freiheitsgrade am Anfang“, aber ohne Erkenntnis-Multiplikator)
            tuning_mult = 0.42
            detune_err = 0.25
            high_q_cascade = 0.0
        else:
            detune_err = abs(_clamp(tuning_freq, 0.0, 1.0) - omega_true)
            # Zweistufige offene Resonanz-Physik ohne flachen 100%-Deckel:
            # 1) Breite Grundglocke fürs Überleben + 2) Scharfe High-Q-Laserspitze für präzise Python-Organe!
            base_bell = 0.38 + 1.35 * math.exp(-16.0 * (detune_err ** 2))
            high_q_cascade = 2.85 / (1.0 + ((detune_err / 0.014) ** 2))
            tuning_mult = base_bell + high_q_cascade

        # Konstruktive Infrastruktur-Verstärkung durch selbstgebaute Nachbar-Strukturen (r <= 2):
        # Kombiniert eine Gesellschaft Linsen, Resonatoren, Kondensatoren & Beacons, vervielfacht sich die Ausbeute offen!
        nearby_kinds: set[str] = set()
        nearby_count = 0
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                st_nb = self.structures.get(self.wrap(wx + dx, wy + dy))
                if st_nb is not None and st_nb.integrity > 0.1:
                    nearby_count += 1
                    nearby_kinds.add(st_nb.kind)
        structure_synergy = 1.0 + 0.28 * nearby_count + (0.35 * (len(nearby_kinds) - 1) if len(nearby_kinds) >= 2 else 0.0)

        recoil_damage = 0.0
        if overdrive:
            if detune_err <= 0.08:
                tuning_mult *= 1.55  # Kühnes Wagnis mit präziser Theorie -> starker Kaskaden-Durchbruch!
            else:
                # Mut zum Scheitern: Fehlkalkulierter Overdrive blitzt zurück, liefert aber exaktes Lernsignal!
                recoil_damage = round(0.07 + 0.12 * min(0.5, detune_err), 4)
                tuning_mult *= 0.25

        # Offene kohärente Wellen-Kopplung statt starrem 0.16-Deckel: hohe Resonanzgüte + Struktur-Netzwerk heben den Ertrag frei an!
        coherent_gain = 0.14 * tuning_mult * structure_synergy * (0.75 + 0.55 * min(4.0, avail))
        raw_extract = coherent_gain * freshness
        field_draw = min(avail * 0.45, raw_extract * 0.55)
        self.potential[wy][wx] = round(max(0.03, avail - field_draw), 4)
        self.novelty_exhaustion[wy][wx] = round(
            min(1.0, exhaustion + self.regime.novelty_decay_per_harvest), 4
        )

        net_energy = round(raw_extract - recoil_damage, 4)
        return {
            "gross_extracted": round(raw_extract, 4),
            "recoil_damage": recoil_damage,
            "net_energy_delta": net_energy,
            "resonance_match": round(max(0.0, 1.0 - detune_err * 2.5), 4),
            "amplification_factor": round(tuning_mult * structure_synergy, 3),
            "local_depletion_after": self.novelty_exhaustion[wy][wx],
            "diagnostic_hint": (
                "high_q_laser_lock" if detune_err <= 0.015
                else ("harmonic_lock" if detune_err <= 0.06 else ("overdrive_backfire" if recoil_damage > 0 else "suboptimal_tuning"))
            ),
        }

    def actuate_imprint_structure(
        self,
        *,
        tick: int,
        x: int,
        y: int,
        creator_id: str,
        creator_name: str,
        kind: str,
        tuning_param: float = 0.5,
        signal_tag: str = "",
    ) -> dict[str, Any]:
        """Prägt oder erneuert eine dauerhafte physikalische Feld-Struktur an Koordinate (x, y)."""
        norm_kind = kind.strip().lower()
        if norm_kind not in STRUCTURE_KINDS:
            raise ValueError(f"Unbekannte Feld-Struktur '{kind}'. Erlaubt: {STRUCTURE_KINDS}")
        wx, wy = self.wrap(x, y)
        t_param = round(_clamp(tuning_param, 0.0, 1.0), 4)

        self._struct_seq += 1
        st = FieldStructure(
            structure_id=f"struct-{self._struct_seq:04d}",
            kind=norm_kind,
            x=wx,
            y=wy,
            creator_id=creator_id,
            creator_name=creator_name,
            created_tick=tick,
            tuning_param=t_param,
            stored_energy=0.15 if norm_kind == "capacitor" else 0.0,
            integrity=1.0,
            signal_tag=signal_tag[:48],
        )
        self.structures[(wx, wy)] = st

        # Eine `lens`-Struktur glättet zusätzlich die lokale Impedanz für klaren Wellenempfang
        if norm_kind == "lens":
            self.impedance[wy][wx] = round(_clamp(self.impedance[wy][wx] * 0.78, 0.25, 1.85), 4)

        return {
            "structure_id": st.structure_id,
            "kind": st.kind,
            "pos": [wx, wy],
            "energy_cost": 0.085,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "tick": self.tick,
            "struct_seq": self._struct_seq,
            "regime": self.regime.__dict__,
            "potential": self.potential,
            "wave": self.wave,
            "wave_vel": self.wave_vel,
            "impedance": self.impedance,
            "novelty_exhaustion": self.novelty_exhaustion,
            "prev_external_channels": self.prev_external_channels,
            "last_external_channels": self.last_external_channels,
            "structures": [st.__dict__ for st in self.structures.values()],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any], *, seed: int = 42) -> LumineaField:
        reg = LumineaRegime.from_dict(data.get("regime", {}))
        fld = cls(regime=reg, seed=seed)
        fld.tick = int(data.get("tick", 0))
        fld._struct_seq = int(data.get("struct_seq", 0))
        fld.potential = data.get("potential", fld.potential)
        fld.wave = data.get("wave", fld.wave)
        fld.wave_vel = data.get("wave_vel", fld.wave_vel)
        fld.impedance = data.get("impedance", fld.impedance)
        fld.novelty_exhaustion = data.get("novelty_exhaustion", fld.novelty_exhaustion)
        fld.last_external_channels = dict(data.get("last_external_channels", fld.last_external_channels))
        fld.prev_external_channels = dict(data.get("prev_external_channels", fld.last_external_channels))
        fld.structures.clear()
        for sd in data.get("structures", []):
            st = FieldStructure(**sd)
            fld.structures[(st.x, st.y)] = st
        return fld
