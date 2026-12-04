"""Compiles PAPER_EN.md, PAPER_DE.md, and PAPER_ZH.md into standalone, zero-CDN, print-to-PDF academic HTML files
and runs a strict post-conversion audit ensuring zero broken TeX/Markdown/list artifacts."""

from __future__ import annotations

import html
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PUB_DIR = PROJECT_ROOT / "publication"

CSS = """
  :root {
    --ink: #111827;
    --muted: #4b5563;
    --accent: #0f766e;
    --border: #d1d5db;
    --bg-code: #f8fafc;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    padding: 36px 24px 64px;
    background: #f3f4f6;
    color: var(--ink);
    font-family: Georgia, "Times New Roman", "PingFang SC", "Microsoft YaHei", "Noto Serif CJK SC", serif;
    line-height: 1.68;
    font-size: 16px;
  }
  .paper {
    max-width: 1020px;
    margin: 0 auto;
    background: #ffffff;
    padding: 52px 58px;
    border: 1px solid #e5e7eb;
    box-shadow: 0 8px 28px rgba(15, 23, 42, 0.06);
  }
  h1 {
    font-family: "Segoe UI", Helvetica, Arial, "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 26px;
    line-height: 1.3;
    margin: 0 0 14px;
    color: #0f172a;
  }
  h2 {
    font-family: "Segoe UI", Helvetica, Arial, "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 19px;
    margin: 34px 0 12px;
    padding-bottom: 5px;
    border-bottom: 1.5px solid #e2e8f0;
    color: #0f172a;
  }
  h3 {
    font-family: "Segoe UI", Helvetica, Arial, "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 16px;
    margin: 22px 0 8px;
    color: #1e293b;
  }
  p { margin: 10px 0; text-align: justify; }
  ul, ol { margin: 10px 0 14px 24px; padding: 0; }
  li { margin: 6px 0; }
  hr { border: none; border-top: 1px solid var(--border); margin: 26px 0; }
  code {
    font-family: Consolas, "Cascadia Mono", Menlo, monospace;
    font-size: 0.88em;
    background: #f1f5f9;
    padding: 1px 5px;
    border-radius: 4px;
  }
  pre {
    background: var(--bg-code);
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 14px 16px;
    overflow-x: auto;
    font-size: 13.5px;
    line-height: 1.5;
  }
  pre code { background: transparent; padding: 0; }
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 18px 0;
    font-family: "Segoe UI", Helvetica, Arial, "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 13px;
    line-height: 1.45;
  }
  th, td {
    border: 1px solid #cbd5e1;
    padding: 8px 10px;
    vertical-align: top;
  }
  th {
    background: #f1f5f9;
    font-weight: 700;
    color: #0f172a;
  }
  tr:nth-child(even) td { background: #fafafa; }
  .figure-box {
    margin: 22px 0;
    text-align: center;
    page-break-inside: avoid;
  }
  .figure-box svg {
    width: 100%;
    max-width: 100%;
    height: auto;
    display: block;
    border-radius: 8px;
  }
  .figure-caption {
    font-family: "Segoe UI", Helvetica, Arial, sans-serif;
    font-size: 12.5px;
    color: var(--muted);
    margin-top: 6px;
  }
  .print-banner {
    max-width: 920px;
    margin: 0 auto 14px;
    font-family: "Segoe UI", Helvetica, Arial, sans-serif;
    font-size: 12.5px;
    color: #475569;
    display: flex;
    justify-content: space-between;
  }
  @media print {
    body { background: #ffffff; padding: 0; font-size: 11pt; }
    .paper { box-shadow: none; border: none; padding: 0; max-width: 100%; }
    .print-banner { display: none; }
    h2, h3 { page-break-after: avoid; }
    table, pre, .figure-box { page-break-inside: avoid; }
  }
"""


def _format_inline(txt: str) -> str:
    codes: list[str] = []

    def _save_code(m: re.Match) -> str:
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{len(codes) - 1}\x00"

    txt = re.sub(r"`([^`]+)`", _save_code, txt)
    txt = txt.replace(r"\$", "$")
    txt = txt.replace("<br>", "\x00BR\x00")
    txt = html.escape(txt)
    txt = txt.replace("\x00BR\x00", "<br>")

    def _fmt_math(m: re.Match) -> str:
        expr = m.group(1)
        expr = expr.replace(r"\_", "\x00USC\x00")
        expr = re.sub(r"\\hat\{y\}", "ŷ", expr)
        expr = re.sub(r"\\hat\{([^}]*)\}", r"\1&#770;", expr)
        expr = re.sub(r"\\frac\{([^}]*)\}\{([^}]*)\}", r"(\1)/(\2)", expr)
        expr = re.sub(r"\\sqrt\{([^}]*)\}", r"√(\1)", expr)
        expr = re.sub(r"\\operatorname\{([^}]*)\}", r"\1", expr)
        expr = re.sub(r"\\text\{([^}]*)\}", r"\1", expr)
        expr = (
            expr.replace(r"\times", "×")
            .replace(r"\propto", "∝")
            .replace(r"\approx", "≈")
            .replace(r"\le", "≤")
            .replace(r"\ge", "≥")
            .replace(r"\neq", "≠")
            .replace(r"\to", "→")
            .replace(r"\dots", "…")
            .replace(r"\cap", "∩")
            .replace(r"\sum", "∑")
            .replace(r"\max", "max")
            .replace(r"\ln", "ln")
            .replace(r"\cos", "cos")
            .replace(r"\lfloor", "⌊")
            .replace(r"\rfloor", "⌋")
            .replace(r"\mid", " | ")
            .replace(r"\Delta", "Δ")
            .replace(r"\pi", "π")
            .replace(r"\alpha", "α")
            .replace(r"\delta", "δ")
            .replace(r"\theta", "θ")
            .replace(r"\varphi", "φ")
            .replace(r"\phi", "φ")
            .replace(r"\Omega", "Ω")
            .replace(r"\tau", "τ")
            .replace(r"\omega", "ω")
            .replace(r"\gcd", "gcd")
            .replace(r"\bmod", " mod ")
            .replace(r"\in", "∈")
            .replace(r"\%", "%")
            .replace(r"\{", "{")
            .replace(r"\}", "}")
            .replace(r"\;", " ")
            .replace(r"\,", " ")
        )
        expr = re.sub(r"_\{([^}]*)\}", r"<sub>\1</sub>", expr)
        expr = re.sub(r"_([A-Za-z0-9])", r"<sub>\1</sub>", expr)
        expr = re.sub(r"\^\{([^}]*)\}", r"<sup>\1</sup>", expr)
        expr = re.sub(r"\^([0-9\-]+)", r"<sup>\1</sup>", expr)
        expr = expr.replace("\x00USC\x00", "_")
        return f"<i>{expr}</i>"

    txt = re.sub(r"\$([^$]+)\$", _fmt_math, txt)
    txt = re.sub(r"\*\*\*([^*]+)\*\*\*", r"<strong><em>\1</em></strong>", txt)
    txt = re.sub(r"\*\*([^*]+)\*([^*]+)\*\*\*", r"<strong>\1<em>\2</em></strong>", txt)
    txt = re.sub(r"\*\*\*([^*]+)\*([^*]+)\*\*", r"<strong><em>\1</em>\2</strong>", txt)
    txt = re.sub(r"\*\*((?:(?!\*\*).)+?)\*\*", r"<strong>\1</strong>", txt)
    txt = re.sub(r"(?<!\w)\*([^*\s][^*]*?)\*", r"<em>\1</em>", txt)

    for idx, c_html in enumerate(codes):
        txt = txt.replace(f"\x00CODE{idx}\x00", c_html)
    return txt


def convert_md_to_html(md_text: str, lang_code: str, title_hint: str) -> str:
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        ln = lines[i]
        stripped = ln.strip()

        if not stripped:
            i += 1
            continue

        if stripped == "---":
            out.append("<hr>")
            i += 1
            continue

        if stripped.startswith("```"):
            i += 1
            code_lines = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        m_img = re.match(r"^!\[(.*?)\]\((.*?)\)$", stripped)
        if m_img:
            alt, rel_path = m_img.group(1), m_img.group(2)
            svg_path = PUB_DIR / rel_path
            svg_raw = svg_path.read_text(encoding="utf-8") if svg_path.exists() else ""
            out.append(f'<div class="figure-box">{svg_raw}<div class="figure-caption">{html.escape(alt)}</div></div>')
            i += 1
            continue

        if stripped.startswith("### "):
            out.append(f"<h3>{_format_inline(stripped[4:])}</h3>")
            i += 1
            continue
        if stripped.startswith("## "):
            out.append(f"<h2>{_format_inline(stripped[3:])}</h2>")
            i += 1
            continue
        if stripped.startswith("# "):
            out.append(f"<h1>{_format_inline(stripped[2:])}</h1>")
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|\s*[:\-]", lines[i + 1].strip()):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            th_html = "".join(f"<th>{_format_inline(h)}</th>" for h in headers)
            tr_html = "".join(
                "<tr>" + "".join(f"<td>{_format_inline(c)}</td>" for c in r) + "</tr>" for r in rows
            )
            out.append(f"<table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table>")
            continue

        if stripped.startswith("- "):
            items = []
            while i < n and lines[i].strip().startswith("- "):
                item_parts = [lines[i].strip()[2:]]
                i += 1
                while i < n and lines[i].startswith("  ") and lines[i].strip() and not lines[i].strip().startswith("- "):
                    item_parts.append(lines[i].strip())
                    i += 1
                items.append("<li>" + "<br>".join(_format_inline(p) for p in item_parts) + "</li>")
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                first_part = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                item_parts = [first_part]
                i += 1
                while i < n and lines[i].startswith("   ") and lines[i].strip() and not re.match(r"^\d+\.\s+", lines[i].strip()):
                    item_parts.append(lines[i].strip())
                    i += 1
                items.append("<li>" + "<br>".join(_format_inline(p) for p in item_parts) + "</li>")
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt == "---"
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith("|")
                or nxt.startswith("- ")
                or nxt.startswith("![")
                or re.match(r"^\d+\.\s+", nxt)
            ):
                break
            para_lines.append(nxt)
            i += 1
        joined = "<br>".join(_format_inline(pl.rstrip()) for pl in para_lines)
        out.append(f"<p>{joined}</p>")

    body_html = "\n".join(out)
    return f"""<!DOCTYPE html>
<html lang="{lang_code}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title_hint)}</title>
  <style>{CSS}</style>
</head>
<body>
  <div class="print-banner">
    <span>Exploratory Preprint · Martin Schweizer (luminea-research.org)</span>
    <span>Tip: Browser Print (Ctrl+P) → Save as PDF (A4)</span>
  </div>
  <article class="paper">
{body_html}
  </article>
</body>
</html>
"""


def audit_rendered_html(name: str, html_text: str) -> None:
    stripped = re.sub(r"<style>.*?</style>", "", html_text, flags=re.S)
    stripped = re.sub(r"<svg\b.*?</svg>", "", stripped, flags=re.S)
    no_code = re.sub(r"<code>.*?</code>", "", stripped, flags=re.S)

    if "\\" in no_code:
        idx = no_code.index("\\")
        snippet = no_code[max(0, idx - 40) : idx + 60]
        raise AssertionError(f"[{name}] Leftover backslash in rendered HTML: {snippet!r}")
    if "`" in no_code:
        idx = no_code.index("`")
        snippet = no_code[max(0, idx - 40) : idx + 60]
        raise AssertionError(f"[{name}] Leftover backtick in rendered HTML: {snippet!r}")
    if "**" in no_code:
        raise AssertionError(f"[{name}] Unrendered ** in HTML")
    for ol_match in re.finditer(r"<ol>(.*?)</ol>", stripped, flags=re.S):
        li_count = ol_match.group(1).count("<li>")
        if li_count < 2:
            raise AssertionError(f"[{name}] Broken single-item <ol> list detected (li_count={li_count})")
    if re.search(r"(\$|\bUSD\b|\bEUR\b)", stripped):
        raise AssertionError(f"[{name}] Currency token found in rendered HTML")


def main() -> None:
    specs = [
        ("PAPER_EN.md", "PAPER_EN.html", "en", "Heterogeneous Multi-LLM Residual Decomposition — Martin Schweizer (2026)"),
        ("PAPER_DE.md", "PAPER_DE.html", "de", "Heterogene Multi-LLM-Residuenzerlegung — Martin Schweizer (2026)"),
        ("PAPER_ZH.md", "PAPER_ZH.html", "zh-CN", "异构多模型残差分解与可复用代码工具 — Martin Schweizer (2026)"),
    ]
    for md_name, html_name, lang, title in specs:
        md_txt = (PUB_DIR / md_name).read_text(encoding="utf-8")
        out_html = convert_md_to_html(md_txt, lang, title)
        audit_rendered_html(html_name, out_html)
        out_path = PUB_DIR / html_name
        out_path.write_text(out_html, encoding="utf-8")
        print(f"Verified & wrote {out_path} ({len(out_html)} bytes) — 0 markup/list/currency errors")


if __name__ == "__main__":
    main()
