"""Generates two sober, metaphor-free, localized (EN / DE / ZH) vector SVG figures for the revised v2.0 study.

Figure 1: Compared Solver Pipelines (Group A, B, C) & Prüfstein 1,000-Point Extrapolation Cliff.
Figure 2: Pooled N = 52 Results by Law Class (I–IV) & Probe-Count Artifact Decomposition (Solved vs. Failed).
"""

from __future__ import annotations

import html
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = PROJECT_ROOT / "publication" / "figures"

FONT_STACK = 'Segoe UI, Helvetica, Arial, "PingFang SC", "Microsoft YaHei", sans-serif'


def _estimate_text_px(text: str, font_size: float, bold: bool = False) -> float:
    w = 0.0
    for ch in text:
        cp = ord(ch)
        if cp > 0x2E80:
            w += font_size * 1.04
        elif ch.isupper() or ch in ("M", "W", "@", "%", "Ø"):
            w += font_size * 0.68
        elif ch in ("i", "l", "I", "1", ".", ",", ":", ";", "·", " ", "!", "|", "(", ")", "[", "]"):
            w += font_size * 0.34
        else:
            w += font_size * 0.56
    if bold:
        w *= 1.07
    return w


def audit_svg_no_overlaps(svg_name: str, svg_xml: str) -> None:
    root = ET.fromstring(svg_xml)
    vb = [float(v) for v in root.attrib["viewBox"].split()]
    vb_w = vb[2]

    rects = []
    for el in root.iter():
        if el.tag.endswith("rect") and "x" in el.attrib and "width" in el.attrib:
            rx = float(el.attrib["x"])
            ry = float(el.attrib["y"])
            rw = float(el.attrib["width"])
            rh = float(el.attrib["height"])
            if rw < vb_w * 0.9:
                rects.append((rx, ry, rw, rh))

    row_spans: list[tuple[float, float, float, str]] = []
    for el in root.iter():
        if not el.tag.endswith("text"):
            continue
        txt = "".join(el.itertext()).strip()
        if not txt:
            continue
        x = float(el.attrib["x"])
        y = float(el.attrib["y"])
        fs = float(el.attrib.get("font-size", "12"))
        bold = el.attrib.get("font-weight", "") in ("600", "700", "bold")
        anchor = el.attrib.get("text-anchor", "start")
        est_w = _estimate_text_px(txt, fs, bold=bold)

        if anchor == "middle":
            x0, x1 = x - est_w / 2.0, x + est_w / 2.0
        elif anchor == "end":
            x0, x1 = x - est_w, x
        else:
            x0, x1 = x, x + est_w

        if x0 < 8 or x1 > vb_w - 8:
            raise AssertionError(f"[{svg_name}] Text '{txt}' ({x0:.1f}..{x1:.1f}) overflows viewBox {vb_w}")

        enclosing = [
            (rx, ry, rw, rh)
            for (rx, ry, rw, rh) in rects
            if rw >= 180 and rh >= 42 and (rx - 2 <= x <= rx + rw + 2) and (ry + 4 <= y <= ry + rh + 2)
        ]
        if enclosing:
            rx, ry, rw, rh = min(enclosing, key=lambda r: r[2] * r[3])
            if x0 < rx + 4 or x1 > rx + rw - 4:
                raise AssertionError(
                    f"[{svg_name}] Text '{txt}' ({x0:.1f}..{x1:.1f}) overflows card ({rx}..{rx+rw})"
                )

        for py, px0, px1, ptxt in row_spans:
            if abs(y - py) < fs * 0.75:
                if not (x1 + 8 <= px0 or px1 + 8 <= x0):
                    raise AssertionError(
                        f"[{svg_name}] Horizontal collision at y={y}: '{ptxt}' ({px0:.1f}..{px1:.1f}) vs '{txt}' ({x0:.1f}..{x1:.1f})"
                    )
        row_spans.append((y, x0, x1, txt))


def build_fig1(lang: str) -> str:
    t = {
        "en": {
            "title": "Figure 1 · Experimental Setup: Three Solver Pipelines & the Prüfstein Extrapolation Cliff",
            "sub": "Identical base LLM endpoints (Gemini, Claude, GPT, Grok) · Spend vs Group A: B = 0.60×, C = 0.97× direct (1.25× incl. tool setup)",
            "c1_h": "Baselines: Group A & Group B",
            "ga_h": "Group A · Multi-Restart Solo Pool",
            "ga_1": "• Independent 3-step sessions (2 fast probe",
            "ga_2": "  rounds + 1 deep hypothesis submission)",
            "ga_3": "• Rotates across all 4 LLM providers",
            "ga_4": "• No state carried across restarts",
            "gb_h": "Group B · Single-Parent Mutation",
            "gb_1": "• FunSearch-style single-lineage loop",
            "gb_2": "• Up to 18 steps (spends 0.60× of Group A)",
            "gb_3": "• Mutates best Python candidate using",
            "gb_4": "  40-point near-field score & counterexamples",
            "c2_h": "Group C · Multi-LLM Residual Pipeline",
            "m1_h": "Stage 1 · Slice Model (Provider A)",
            "m1_1": "Probes 1D axis / boundary / prime slices;",
            "m1_2": "fits initial Python candidate f₁(x)",
            "res": "Passes residual table δy = y − f₁(x)",
            "m2_h": "Stage 2 · Residual Model (Provider B ≠ A)",
            "m2_1": "Probes coupled terms on δy; fits",
            "m2_2": "complementary candidate f₂(x)",
            "m3_h": "Stage 3 · Critic + Synthesis + Tool Library",
            "m3_1": "• Pre-built Python diagnostic scripts (3–7)",
            "m3_2": "• Short critic prompt spots residual structure",
            "m3_3": "• Iterative synthesis (+ optional # WORKBENCH)",
            "m3_4": "• Confounded bundle (no isolated ablations)",
            "c3_h": "Prüfstein Evaluation Protocol",
            "nf_h": "1 · Active Near-Field Lab",
            "nf_1": "14 initial points + probe_system queries",
            "nf_2": "Floats [0..25] · Ints [1..30] · Seq len 1..10",
            "nf_3": "40-point near-field validation feedback",
            "ef_h": "2 · 1,000-Point Extrapolation Cliff",
            "ef_1": "Single blind evaluation far outside lab box:",
            "ef_2": "Floats [30..320] · Ints [150..3200] · Seq 13..20",
            "ef_3": "Pass: exact int or max rel err < 10⁻⁴",
            "ef_4": "Deg-3 polynomial OLS solves 0/21 (err > 20×)",
            "lim_h": "3 · Scope & Calibration Limits",
            "lim_1": "• N = 52 laws (k = 1; floor on Classes II & IV)",
            "lim_2": "• Disjoint RNG seeds (not cryptographic)",
            "lim_3": "• AST-restricted exec (not security-proof)",
        },
        "de": {
            "title": "Abbildung 1 · Versuchsaufbau: Drei Solver-Pipelines & die Prüfstein-Extrapolations-Klippe",
            "sub": "Identische Basis-LLMs (Gemini, Claude, GPT, Grok) · Aufwand ggü. A: B = 0,60×, C = 0,97× direkt (1,25× inkl. Werkzeug-Vorlauf)",
            "c1_h": "Vergleichsgruppen: Gruppe A & B",
            "ga_h": "Gruppe A · Multi-Restart Solo-Pool",
            "ga_1": "• Unabhängige 3-Schritt-Sitzungen (2 Fast-",
            "ga_2": "  Messrunden + 1 Deep-Formelabgabe)",
            "ga_3": "• Rotiert über alle 4 Modellanbieter",
            "ga_4": "• Kein Transfer zwischen Neustarts",
            "gb_h": "Gruppe B · Einlinige iterative Mutation",
            "gb_1": "• FunSearch-artige Einzellinien-Schleife",
            "gb_2": "• Max. 18 Schritte (nutzt 0,60× von Gruppe A)",
            "gb_3": "• Mutiert jeweils bestes Programm anhand von",
            "gb_4": "  40-Punkte-Nahbereichswert & Gegenbeispielen",
            "c2_h": "Gruppe C · Multi-LLM-Residuen-Pipeline",
            "m1_h": "Stufe 1 · Schnitt-Modell (Anbieter A)",
            "m1_1": "Misst 1D-Achsen-/Rand-/Primzahlschnitte;",
            "m1_2": "passt ersten Kandidaten f₁(x) an",
            "res": "Übergibt Residuen δy = y − f₁(x)",
            "m2_h": "Stufe 2 · Residuen-Modell (Anbieter B ≠ A)",
            "m2_1": "Misst Kopplungsterme auf δy; passt",
            "m2_2": "ergänzenden Kandidaten f₂(x) an",
            "m3_h": "Stufe 3 · Kritiker + Synthese + Werkzeuge",
            "m3_1": "• Vorab erzeugte Python-Diagnoseskripte (3–7)",
            "m3_2": "• Kurzer Kritiker-Aufruf prüft Restfehler",
            "m3_3": "• Iterative Synthese (+ opt. # WORKBENCH)",
            "m3_4": "• Gebündeltes Paket (ohne Einzel-Ablation)",
            "c3_h": "Prüfstein-Prüfprotokoll",
            "nf_h": "1 · Aktives Nahbereichs-Labor",
            "nf_1": "14 Startpunkte + probe_system-Abfragen",
            "nf_2": "Floats [0..25] · Ints [1..30] · Seq 1..10",
            "nf_3": "40-Punkte-Nahbereichs-Validierung",
            "ef_h": "2 · 1.000-Punkte-Extrapolations-Klippe",
            "ef_1": "Einmalige Blindprüfung weit außerhalb:",
            "ef_2": "Floats [30..320] · Ints [150..3200] · Seq 13..20",
            "ef_3": "Bestanden: exakter Int oder max rel < 10⁻⁴",
            "ef_4": "Polynom-OLS 3. Grades löst 0/21 (Fehler > 20×)",
            "lim_h": "3 · Methodische & Kalibrierungs-Grenzen",
            "lim_1": "• N = 52 (k = 1; Bodeneffekt in Klasse II & IV)",
            "lim_2": "• Disjunkte RNG-Seeds (nicht kryptographisch)",
            "lim_3": "• AST-gefiltertes exec (kein Sicherheitsbeweis)",
        },
        "zh": {
            "title": "图 1 · 实验设计：三种求解流水线与 Prüfstein 远场外推悬崖协议",
            "sub": "相同冻结基座模型 (Gemini, Claude, GPT, Grok) · 相对 A 组开销：B = 0.60×，C 直接 = 0.97× (含前置工具 = 1.25×)",
            "c1_h": "基线对照组：A 组与 B 组",
            "ga_h": "A 组 · 多重重启单模型池 (Solo Pool)",
            "ga_1": "• 独立三步会话 (2 轮快速采样 + 1 轮深度提交)",
            "ga_2": "• 在四大模型提供商之间均匀轮转",
            "ga_3": "• 重启之间不保留任何历史代码或状态",
            "ga_4": "• 无预置诊断脚本与残差分解",
            "gb_h": "B 组 · 单谱系迭代变异 (类 FunSearch)",
            "gb_1": "• 每题固定单一模型提供商 (四家族均衡分配)",
            "gb_2": "• 最多 18 步交替迭代 (实际花费为 A 组的 0.60×)",
            "gb_3": "• 基于 40 点近场验证得分与具体反例，",
            "gb_4": "  对当前最优 Python 候选函数进行迭代变异",
            "c2_h": "C 组 · 异构多模型残差分解流水线",
            "m1_h": "第一阶段 · 边界切片模型 (提供商 A)",
            "m1_1": "采样一维坐标轴/素数切片，拟合初步",
            "m1_2": "Python 候选函数 f₁(x)",
            "res": "传递精确残差表 δy = y − f₁(x)",
            "m2_h": "第二阶段 · 正交残差模型 (提供商 B ≠ A)",
            "m2_1": "针对残差 δy 采样耦合项，拟合互补",
            "m2_2": "候选函数 f₂(x) (本质属分阶段残差拟合)",
            "m3_h": "第三阶段 · 审校 + 合成 + 预置工具库",
            "m3_1": "• 调用预生成的 Python 诊断分析脚本 (3–7 个)",
            "m3_2": "• 简短审校提示识别残差代数结构",
            "m3_3": "• 多轮代码合成 (第 3 批含 # WORKBENCH)",
            "m3_4": "• 多组件打包测试 (缺乏单项消融对照)",
            "c3_h": "Prüfstein 零背诵评估协议",
            "nf_h": "1 · 近场主动实验区",
            "nf_1": "14 个初始样本 + probe_system 主动查询",
            "nf_2": "浮点 [0..25] · 整数 [1..30] · 序列长度 1..10",
            "nf_3": "40 点近场验证集用于迭代筛选候选程序",
            "ef_h": "2 · 1,000 点远场外推悬崖",
            "ef_1": "在远超采样区的大范围区间一次性盲测：",
            "ef_2": "浮点 [30..320] · 整数 [150..3200] · 序列 13..20",
            "ef_3": "通过标准：精确整数匹配或最大误差 < 10⁻⁴",
            "ef_4": "三次多项式最小二乘解出 0/21 (误差 > 20×)",
            "lim_h": "3 · 规模与难度校准局限",
            "lim_1": "• 共 N = 52 题 (k = 1；二、四类呈地板效应)",
            "lim_2": "• 不重叠伪随机数种子区间 (非密码学意义)",
            "lim_3": "• AST 限制执行 (仅防死循环，非安全隔离证明)",
        },
    }[lang]
    t = {k: html.escape(v, quote=False) for k, v in t.items()}

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1140 500" width="1140" height="500" font-family='{FONT_STACK}'>
  <rect width="1140" height="500" fill="#ffffff"/>
  <rect x="12" y="12" width="1116" height="476" rx="10" fill="#fafbfc" stroke="#d0d7de" stroke-width="1.5"/>
  <text x="570" y="40" text-anchor="middle" font-size="17" font-weight="700" fill="#0f172a">{t['title']}</text>
  <text x="570" y="61" text-anchor="middle" font-size="12" fill="#475569">{t['sub']}</text>

  <!-- Col 1 -->
  <rect x="32" y="80" width="336" height="390" rx="8" fill="#ffffff" stroke="#94a3b8" stroke-width="1.4"/>
  <rect x="32" y="80" width="336" height="34" rx="8" fill="#334155"/>
  <text x="200" y="102" text-anchor="middle" font-size="13" font-weight="700" fill="#ffffff">{t['c1_h']}</text>

  <rect x="48" y="128" width="304" height="156" rx="6" fill="#f8fafc" stroke="#94a3b8"/>
  <text x="62" y="150" font-size="12.5" font-weight="700" fill="#1e293b">{t['ga_h']}</text>
  <text x="62" y="173" font-size="11.5" fill="#334155">{t['ga_1']}</text>
  <text x="62" y="192" font-size="11.5" fill="#334155">{t['ga_2']}</text>
  <text x="62" y="214" font-size="11.5" fill="#334155">{t['ga_3']}</text>
  <text x="62" y="236" font-size="11.5" fill="#334155">{t['ga_4']}</text>

  <rect x="48" y="298" width="304" height="156" rx="6" fill="#fffbeb" stroke="#d97706"/>
  <text x="62" y="320" font-size="12.5" font-weight="700" fill="#b45309">{t['gb_h']}</text>
  <text x="62" y="343" font-size="11.5" fill="#334155">{t['gb_1']}</text>
  <text x="62" y="365" font-size="11.5" fill="#334155">{t['gb_2']}</text>
  <text x="62" y="387" font-size="11.5" fill="#334155">{t['gb_3']}</text>
  <text x="62" y="406" font-size="11.5" fill="#334155">{t['gb_4']}</text>

  <!-- Col 2 -->
  <rect x="402" y="80" width="336" height="390" rx="8" fill="#ffffff" stroke="#94a3b8" stroke-width="1.4"/>
  <rect x="402" y="80" width="336" height="34" rx="8" fill="#0f766e"/>
  <text x="570" y="102" text-anchor="middle" font-size="13" font-weight="700" fill="#ffffff">{t['c2_h']}</text>

  <rect x="418" y="128" width="304" height="72" rx="6" fill="#f0fdfa" stroke="#0d9488"/>
  <text x="432" y="149" font-size="12" font-weight="700" fill="#0f766e">{t['m1_h']}</text>
  <text x="432" y="169" font-size="11.5" fill="#334155">{t['m1_1']}</text>
  <text x="432" y="187" font-size="11.5" fill="#334155">{t['m1_2']}</text>

  <line x1="570" y1="200" x2="570" y2="240" stroke="#0f766e" stroke-width="1.8"/>
  <rect x="438" y="207" width="264" height="22" rx="11" fill="#ecfeff" stroke="#0891b2"/>
  <text x="570" y="222" text-anchor="middle" font-size="11" font-weight="600" fill="#0e7490">{t['res']}</text>
  <polygon points="570,244 565,236 575,236" fill="#0f766e"/>

  <rect x="418" y="246" width="304" height="72" rx="6" fill="#f0fdfa" stroke="#0d9488"/>
  <text x="432" y="267" font-size="12" font-weight="700" fill="#0f766e">{t['m2_h']}</text>
  <text x="432" y="287" font-size="11.5" fill="#334155">{t['m2_1']}</text>
  <text x="432" y="305" font-size="11.5" fill="#334155">{t['m2_2']}</text>

  <line x1="570" y1="318" x2="570" y2="338" stroke="#475569" stroke-width="1.8"/>
  <polygon points="570,342 565,334 575,334" fill="#475569"/>

  <rect x="418" y="344" width="304" height="110" rx="6" fill="#f8fafc" stroke="#475569"/>
  <text x="432" y="365" font-size="12" font-weight="700" fill="#1e293b">{t['m3_h']}</text>
  <text x="432" y="385" font-size="11" fill="#334155">{t['m3_1']}</text>
  <text x="432" y="403" font-size="11" fill="#334155">{t['m3_2']}</text>
  <text x="432" y="421" font-size="11" fill="#334155">{t['m3_3']}</text>
  <text x="432" y="439" font-size="11" font-weight="600" fill="#b91c1c">{t['m3_4']}</text>

  <!-- Col 3 -->
  <rect x="772" y="80" width="336" height="390" rx="8" fill="#ffffff" stroke="#94a3b8" stroke-width="1.4"/>
  <rect x="772" y="80" width="336" height="34" rx="8" fill="#7c2d12"/>
  <text x="940" y="102" text-anchor="middle" font-size="13" font-weight="700" fill="#ffffff">{t['c3_h']}</text>

  <rect x="788" y="128" width="304" height="88" rx="6" fill="#fff7ed" stroke="#ea580c"/>
  <text x="802" y="149" font-size="12" font-weight="700" fill="#c2410c">{t['nf_h']}</text>
  <text x="802" y="169" font-size="11" fill="#334155">{t['nf_1']}</text>
  <text x="802" y="187" font-size="11" fill="#334155">{t['nf_2']}</text>
  <text x="802" y="205" font-size="11" fill="#334155">{t['nf_3']}</text>

  <line x1="940" y1="216" x2="940" y2="236" stroke="#c2410c" stroke-width="1.8"/>
  <polygon points="940,240 935,232 945,232" fill="#c2410c"/>

  <rect x="788" y="242" width="304" height="106" rx="6" fill="#fef2f2" stroke="#dc2626" stroke-width="1.6"/>
  <text x="802" y="263" font-size="12" font-weight="700" fill="#b91c1c">{t['ef_h']}</text>
  <text x="802" y="283" font-size="11" fill="#334155">{t['ef_1']}</text>
  <text x="802" y="301" font-size="11" fill="#334155">{t['ef_2']}</text>
  <text x="802" y="319" font-size="11" font-weight="700" fill="#991b1b">{t['ef_3']}</text>
  <text x="802" y="337" font-size="11" fill="#475569">{t['ef_4']}</text>

  <rect x="788" y="362" width="304" height="92" rx="6" fill="#f8fafc" stroke="#64748b"/>
  <text x="802" y="382" font-size="12" font-weight="700" fill="#1e293b">{t['lim_h']}</text>
  <text x="802" y="402" font-size="11" fill="#334155">{t['lim_1']}</text>
  <text x="802" y="420" font-size="11" fill="#334155">{t['lim_2']}</text>
  <text x="802" y="438" font-size="11" fill="#334155">{t['lim_3']}</text>
</svg>"""


def build_fig2(lang: str) -> str:
    t = {
        "en": {
            "title": "Figure 2 · Pooled Results (N = 52 Laws) by Class & Probe-Count Artifact Decomposition",
            "sub": "Left: Exact solves across all four law classes (n = 13 each) · Right: Why overall probe difference is a budget-cutoff artifact",
            "l_h": "A · Exact Laws Solved by Class (Pooled N = 52, n = 13 per Class)",
            "c1_a": "Class I", "c1_b": "(Continuum)",
            "c2_a": "Class II", "c2_b": "(Num. Theory)",
            "c3_a": "Class III", "c3_b": "(Automata)",
            "c4_a": "Class IV", "c4_b": "(2-Stage)",
            "tot": "Total: A = 13/52 (25.0%) · B = 13/52 (25.0%*) · C = 17/52 (32.7%) · McNemar p = 0.219 (n.s.)",
            "r_h": "B · Mean Probes per Law: Solved vs. Failed Laws",
            "g_all": "All Laws",
            "g_sol": "Solved Only",
            "g_fail": "Failed Only",
            "note1": "Apparent overall gap (109.4 vs 62.9) comes mainly from failed laws:",
            "note2": "Group C spends ~70% of cap on multi-stage calls, hitting cap earlier.",
            "leg_a": "Group A (Solo)",
            "leg_b": "Group B (Mutation)",
            "leg_c": "Group C (Pipeline)",
        },
        "de": {
            "title": "Abbildung 2 · Gepoolte Ergebnisse (N = 52) nach Klassen & Zerlegung des Sonden-Artefakts",
            "sub": "Links: Gelöste Gesetze über alle vier Klassen (je n = 13) · Rechts: Warum der Sonden-Unterschied ein Budget-Abbruchartefakt ist",
            "l_h": "A · Exakt gelöste Gesetze nach Klasse (Gepoolt N = 52, je n = 13)",
            "c1_a": "Klasse I", "c1_b": "(Kontinuum)",
            "c2_a": "Klasse II", "c2_b": "(Zahlenth.)",
            "c3_a": "Klasse III", "c3_b": "(Automaten)",
            "c4_a": "Klasse IV", "c4_b": "(2-stufig)",
            "tot": "Gesamt: A = 13/52 (25,0 %) · B = 13/52 (25,0 %*) · C = 17/52 (32,7 %) · McNemar p = 0,219 (n. s.)",
            "r_h": "B · Ø Sonden pro Gesetz: Gelöste vs. Ungelöste Gesetze",
            "g_all": "Alle (N=52)",
            "g_sol": "Nur Gelöste",
            "g_fail": "Nur Ungelöste",
            "note1": "Die Gesamtdifferenz (109,4 vs. 62,9) stammt primär aus Fehlversuchen:",
            "note2": "Gruppe C bindet ~70 % im Vorlauf und erreicht das Limit früher.",
            "leg_a": "Gruppe A (Solo)",
            "leg_b": "Gruppe B (Mutation)",
            "leg_c": "Gruppe C (Pipeline)",
        },
        "zh": {
            "title": "图 2 · 汇总结果（N = 52）的四类定律分布与探测次数预算截断伪影分解",
            "sub": "左：四类定律各自精确解出数量 (每类 n = 13) · 右：揭示总体探测差异源于失败题目的预算提前耗尽",
            "l_h": "A · 按定律类别划分的精确解出数 (汇总 N = 52，每类 n = 13)",
            "c1_a": "第一类", "c1_b": "(连续物理)",
            "c2_a": "第二类", "c2_b": "(离散数论)",
            "c3_a": "第三类", "c3_b": "(状态自动机)",
            "c4_a": "第四类", "c4_b": "(二阶段复合)",
            "tot": "总计：A = 13/52 (25.0%) · B = 13/52 (25.0%*) · C = 17/52 (32.7%) —— McNemar p = 0.219 (未达显著)",
            "r_h": "B · 平均探测次数分解：成功解出 vs. 未解出定律",
            "g_all": "全部定律",
            "g_sol": "仅已解出",
            "g_fail": "仅未解出",
            "note1": "总体探测差距 (109.4 对 62.9) 主要来自未解出题目：",
            "note2": "C 组约 70% 预算用于多模型调用，因此在失败题上更早触及上限。",
            "leg_a": "A 组 (Solo)",
            "leg_b": "B 组 (单亲变异)",
            "leg_c": "C 组 (多模型流水线)",
        },
    }[lang]
    t = {k: html.escape(v, quote=False) for k, v in t.items()}

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1140 440" width="1140" height="440" font-family='{FONT_STACK}'>
  <rect width="1140" height="440" fill="#ffffff"/>
  <rect x="12" y="12" width="1116" height="416" rx="10" fill="#fafbfc" stroke="#d0d7de" stroke-width="1.5"/>
  <text x="570" y="40" text-anchor="middle" font-size="17" font-weight="700" fill="#0f172a">{t['title']}</text>
  <text x="570" y="61" text-anchor="middle" font-size="12" fill="#475569">{t['sub']}</text>

  <!-- Left Panel: Class I..IV (x=32..572, w=540) -->
  <rect x="32" y="80" width="540" height="302" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="302" y="104" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">{t['l_h']}</text>

  <!-- Y axis 0..13: baseline y=308, 13 laws = 182px (14px per law) -->
  <line x1="76" y1="308" x2="548" y2="308" stroke="#334155" stroke-width="1.5"/>
  <line x1="76" y1="266" x2="548" y2="266" stroke="#e2e8f0" stroke-dasharray="3,3"/><text x="68" y="270" text-anchor="end" font-size="10.5" fill="#64748b">3</text>
  <line x1="76" y1="224" x2="548" y2="224" stroke="#e2e8f0" stroke-dasharray="3,3"/><text x="68" y="228" text-anchor="end" font-size="10.5" fill="#64748b">6</text>
  <line x1="76" y1="182" x2="548" y2="182" stroke="#e2e8f0" stroke-dasharray="3,3"/><text x="68" y="186" text-anchor="end" font-size="10.5" fill="#64748b">9</text>
  <line x1="76" y1="126" x2="548" y2="126" stroke="#e2e8f0" stroke-dasharray="3,3"/><text x="68" y="130" text-anchor="end" font-size="10.5" fill="#64748b">13</text>

  <!-- Class I: A=7 (98), B=6 (84), C=10 (140) -->
  <rect x="96" y="210" width="24" height="98" rx="3" fill="#94a3b8"/><text x="108" y="203" text-anchor="middle" font-size="10.5" font-weight="700" fill="#334155">7</text>
  <rect x="123" y="224" width="24" height="84" rx="3" fill="#f59e0b"/><text x="135" y="217" text-anchor="middle" font-size="10.5" font-weight="700" fill="#b45309">6</text>
  <rect x="150" y="168" width="24" height="140" rx="3" fill="#0d9488"/><text x="162" y="161" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0f766e">10</text>
  <text x="135" y="325" text-anchor="middle" font-size="10.5" font-weight="600" fill="#334155">{t['c1_a']}</text>
  <text x="135" y="340" text-anchor="middle" font-size="10" fill="#64748b">{t['c1_b']}</text>

  <!-- Class II: A=0, B=0 (1*), C=0 -->
  <rect x="212" y="305" width="24" height="3" rx="1" fill="#94a3b8"/><text x="224" y="298" text-anchor="middle" font-size="10.5" fill="#64748b">0</text>
  <rect x="239" y="305" width="24" height="3" rx="1" fill="#f59e0b"/><text x="251" y="298" text-anchor="middle" font-size="10.5" fill="#b45309">0*</text>
  <rect x="266" y="305" width="24" height="3" rx="1" fill="#0d9488"/><text x="278" y="298" text-anchor="middle" font-size="10.5" fill="#0f766e">0</text>
  <text x="251" y="325" text-anchor="middle" font-size="10.5" font-weight="600" fill="#334155">{t['c2_a']}</text>
  <text x="251" y="340" text-anchor="middle" font-size="10" fill="#64748b">{t['c2_b']}</text>

  <!-- Class III: A=6 (84), B=7 (98), C=6 (84) -->
  <rect x="328" y="224" width="24" height="84" rx="3" fill="#94a3b8"/><text x="340" y="217" text-anchor="middle" font-size="10.5" font-weight="700" fill="#334155">6</text>
  <rect x="355" y="210" width="24" height="98" rx="3" fill="#f59e0b"/><text x="367" y="203" text-anchor="middle" font-size="10.5" font-weight="700" fill="#b45309">7</text>
  <rect x="382" y="224" width="24" height="84" rx="3" fill="#0d9488"/><text x="394" y="217" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0f766e">6</text>
  <text x="367" y="325" text-anchor="middle" font-size="10.5" font-weight="600" fill="#334155">{t['c3_a']}</text>
  <text x="367" y="340" text-anchor="middle" font-size="10" fill="#64748b">{t['c3_b']}</text>

  <!-- Class IV: A=0, B=0, C=1 (14) -->
  <rect x="444" y="305" width="24" height="3" rx="1" fill="#94a3b8"/><text x="456" y="298" text-anchor="middle" font-size="10.5" fill="#64748b">0</text>
  <rect x="471" y="305" width="24" height="3" rx="1" fill="#f59e0b"/><text x="483" y="298" text-anchor="middle" font-size="10.5" fill="#64748b">0</text>
  <rect x="498" y="294" width="24" height="14" rx="2" fill="#0d9488"/><text x="510" y="287" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0f766e">1</text>
  <text x="483" y="325" text-anchor="middle" font-size="10.5" font-weight="600" fill="#334155">{t['c4_a']}</text>
  <text x="483" y="340" text-anchor="middle" font-size="10" fill="#64748b">{t['c4_b']}</text>

  <text x="302" y="368" text-anchor="middle" font-size="10" font-weight="600" fill="#475569">{t['tot']}</text>

  <!-- Right Panel: Probe Decomposition (x=592..1108, w=516) -->
  <rect x="592" y="80" width="516" height="302" rx="8" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="850" y="104" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">{t['r_h']}</text>

  <!-- Y axis 0..140 probes: baseline y=312, 140 probes = 182px (1.3px per probe) -->
  <line x1="638" y1="312" x2="1084" y2="312" stroke="#334155" stroke-width="1.5"/>
  <line x1="638" y1="260" x2="1084" y2="260" stroke="#e2e8f0" stroke-dasharray="3,3"/><text x="630" y="264" text-anchor="end" font-size="10.5" fill="#64748b">40</text>
  <line x1="638" y1="208" x2="1084" y2="208" stroke="#e2e8f0" stroke-dasharray="3,3"/><text x="630" y="212" text-anchor="end" font-size="10.5" fill="#64748b">80</text>
  <line x1="638" y1="156" x2="1084" y2="156" stroke="#e2e8f0" stroke-dasharray="3,3"/><text x="630" y="160" text-anchor="end" font-size="10.5" fill="#64748b">120</text>

  <!-- All Laws: A=109.4 (142.2), B=80.4 (104.5), C=62.9 (81.8) -->
  <rect x="664" y="169.8" width="28" height="142.2" rx="3" fill="#94a3b8"/><text x="678" y="162" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">109</text>
  <rect x="695" y="207.5" width="28" height="104.5" rx="3" fill="#f59e0b"/><text x="709" y="200" text-anchor="middle" font-size="10" font-weight="700" fill="#b45309">80</text>
  <rect x="726" y="230.2" width="28" height="81.8" rx="3" fill="#0d9488"/><text x="740" y="223" text-anchor="middle" font-size="10" font-weight="700" fill="#0f766e">63</text>
  <text x="709" y="332" text-anchor="middle" font-size="10.5" font-weight="600" fill="#334155">{t['g_all']}</text>

  <!-- Solved Only: A=53.1 (69.0), B=23.7 (30.8), C=43.6 (56.7) -->
  <rect x="810" y="243.0" width="28" height="69.0" rx="3" fill="#94a3b8"/><text x="824" y="236" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">53</text>
  <rect x="841" y="281.2" width="28" height="30.8" rx="3" fill="#f59e0b"/><text x="855" y="274" text-anchor="middle" font-size="10" font-weight="700" fill="#b45309">24</text>
  <rect x="872" y="255.3" width="28" height="56.7" rx="3" fill="#0d9488"/><text x="886" y="248" text-anchor="middle" font-size="10" font-weight="700" fill="#0f766e">44</text>
  <text x="855" y="332" text-anchor="middle" font-size="10.5" font-weight="600" fill="#334155">{t['g_sol']}</text>

  <!-- Failed Only: A=128.2 (166.7), B=99.3 (129.1), C=72.2 (93.9) -->
  <rect x="956" y="145.3" width="28" height="166.7" rx="3" fill="#94a3b8"/><text x="970" y="138" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">128</text>
  <rect x="987" y="182.9" width="28" height="129.1" rx="3" fill="#f59e0b"/><text x="1001" y="175" text-anchor="middle" font-size="10" font-weight="700" fill="#b45309">99</text>
  <rect x="1018" y="218.1" width="28" height="93.9" rx="3" fill="#0d9488"/><text x="1032" y="211" text-anchor="middle" font-size="10" font-weight="700" fill="#0f766e">72</text>
  <text x="1001" y="332" text-anchor="middle" font-size="10.5" font-weight="600" fill="#334155">{t['g_fail']}</text>

  <text x="850" y="355" text-anchor="middle" font-size="10.5" fill="#991b1b">{t['note1']}</text>
  <text x="850" y="371" text-anchor="middle" font-size="10.5" fill="#475569">{t['note2']}</text>

  <!-- Bottom Legend -->
  <rect x="290" y="394" width="560" height="24" rx="5" fill="#ffffff" stroke="#e2e8f0"/>
  <rect x="316" y="401" width="14" height="10" rx="2" fill="#94a3b8"/>
  <text x="336" y="410" font-size="11" font-weight="600" fill="#334155">{t['leg_a']}</text>
  <rect x="488" y="401" width="14" height="10" rx="2" fill="#f59e0b"/>
  <text x="508" y="410" font-size="11" font-weight="600" fill="#b45309">{t['leg_b']}</text>
  <rect x="676" y="401" width="14" height="10" rx="2" fill="#0d9488"/>
  <text x="696" y="410" font-size="11" font-weight="700" fill="#0f766e">{t['leg_c']}</text>
</svg>"""


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    # Remove old metaphor-heavy SVG files so publication/figures/ stays clean
    for old_svg in FIG_DIR.glob("*.svg"):
        old_svg.unlink()

    builders = [
        ("fig1_setup_and_cliff", build_fig1),
        ("fig2_results_and_artifact", build_fig2),
    ]
    for base, fn in builders:
        for lang in ("en", "de", "zh"):
            svg_xml = fn(lang).strip() + "\n"
            fname = f"{base}_{lang}.svg"
            audit_svg_no_overlaps(fname, svg_xml)
            (FIG_DIR / fname).write_text(svg_xml, encoding="utf-8")
            if lang == "en":
                (FIG_DIR / f"{base}.svg").write_text(svg_xml, encoding="utf-8")
            print(f"Verified & wrote {fname} ({len(svg_xml)} bytes) — 0 collisions")


if __name__ == "__main__":
    main()
