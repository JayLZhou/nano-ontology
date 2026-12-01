"""Regenerate the images used by the README (``images/``).

    pip install -e . rich
    python scripts/readme_assets.py

Nothing here is drawn from imagination: terminal screenshots are real ``nano-onto`` sessions run
against a throwaway database, and the benchmark figures are read from
``benchmark/results/*.json`` (the transcript shown is one of its recorded episodes).
"""

from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "images"
RESULTS = ROOT / "benchmark" / "results" / "qwen3-8b_nothink_t0.7x3.json"
EARLIER = RESULTS.with_suffix(".zh.json")  # the run made before the tasks were translated to English

SANS = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, 'PingFang SC', 'Microsoft YaHei', 'Noto Sans CJK SC', sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', 'PingFang SC', 'Noto Sans CJK SC', monospace"

# chart chrome, categorical slots 1-2 and status colours of the palette the charts were validated with
THEMES = {
    "light": dict(page="#f9f9f7", surface="#fcfcfb", card="#ffffff", ink="#0b0b0b", ink2="#52514e", muted="#898781",
                  grid="#e1e0d9", axis="#c3c2b7", border="#dedcd3", blue="#2a78d6", orange="#eb6834",
                  good="#0ca30c", critical="#d03b3b", warning="#b97a00", wash="#f1f0ec", code="#f4f3ef"),
    "dark": dict(page="#0d0d0d", surface="#1a1a19", card="#222220", ink="#f0efec", ink2="#c3c2b7", muted="#898781",
                 grid="#2c2c2a", axis="#383835", border="#383835", blue="#3987e5", orange="#d95926",
                 good="#0ca30c", critical="#e66767", warning="#fab219", wash="#262624", code="#141413"),
}


# ------------------------------------------------------------------ SVG helpers
def width_of(text: str, size: float, mono: bool = False) -> float:
    """Rough rendered width: full-width characters take one em, the rest about half."""
    units = 0.0
    for ch in text:
        if unicodedata.east_asian_width(ch) in ("W", "F"):
            units += 1.0
        elif mono:
            units += 0.6
        elif ch in "il.,:;'|!()[] ":
            units += 0.3
        elif ch.isupper() or ch in "mwMW@%":
            units += 0.68
        else:
            units += 0.53
    return units * size


def wrap(text: str, size: float, limit: float, mono: bool = False) -> list[str]:
    """Greedy wrap by measured width; breaks after spaces, or anywhere inside CJK runs."""
    lines, current = [], ""
    for token in re.findall(r"[^\s　-鿿＀-￯]+\s*|[　-鿿＀-￯]|\s+", text):
        closing = token in "，。、；：！？）》」』”’"  # never starts a line
        if current and not closing and width_of((current + token).rstrip(), size, mono) > limit:
            lines.append(current.rstrip())
            current = token.lstrip()
        else:
            current += token
    if current.strip():
        lines.append(current.rstrip())
    return lines


def text(x, y, content, size=14, fill="#000", weight=400, anchor="start", family=SANS, extra="") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{escape(str(content))}</text>')


def rect(x, y, w, h, fill, r=8, stroke=None, sw=1, extra="") -> str:
    border = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}"{border} {extra}/>'


def arrow(x1, y1, x2, y2, color, width=1.6) -> str:
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}" '
            f'marker-end="url(#arrow)" stroke-linecap="round"/>')


def svg(width, height, body: list[str], t: dict, background: str | None = None) -> str:
    defs = (f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M1 1 L9 5 L1 9" fill="none" stroke="{t["muted"]}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round"/></marker></defs>')
    back = rect(0, 0, width, height, background or t["surface"], r=14, stroke=t["border"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'role="img">{defs}{back}{"".join(body)}</svg>\n')


def icon(kind: str, x: float, y: float, color: str, size: float = 14) -> str:
    """Small status glyphs drawn as paths, so they do not depend on a font having the symbol."""
    s = size / 14
    if kind == "check":
        d = f"M{x + 2 * s} {y + 7.5 * s} L{x + 5.6 * s} {y + 11 * s} L{x + 12 * s} {y + 3.5 * s}"
    elif kind == "cross":
        d = f"M{x + 3 * s} {y + 3 * s} L{x + 11 * s} {y + 11 * s} M{x + 11 * s} {y + 3 * s} L{x + 3 * s} {y + 11 * s}"
    else:  # pause
        d = f"M{x + 4.5 * s} {y + 3 * s} L{x + 4.5 * s} {y + 11 * s} M{x + 9.5 * s} {y + 3 * s} L{x + 9.5 * s} {y + 11 * s}"
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{2.2 * s:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'


def chip(x, y, label, kind, color, t, size=15) -> tuple[str, float]:
    w = width_of(label, size) + 58
    parts = [rect(x, y, w, 34, t["card"], r=17, stroke=color, sw=1.5), icon(kind, x + 13, y + 10, color),
             text(x + 34, y + 22.5, label, size, t["ink"], 600)]
    return "".join(parts), w


# ------------------------------------------------------------------------ cover
HERO = {
    "dark": dict(bg1="#070b19", bg2="#140d33", glow1="#3b5bff", glow2="#b23bff", ink="#f5f6ff", ink2="#b9bfe0",
                 muted="#7c84ad", grid="#ffffff", grid_op=0.05, glass="#ffffff", glass_op=0.05, edge="#ffffff",
                 edge_op=0.14, code="#0b1024", good="#3ddc84", warn="#ffb547", bad="#ff6b7d", accent="#7c9bff"),
    "light": dict(bg1="#ffffff", bg2="#eef1ff", glow1="#5b7cff", glow2="#c26bff", ink="#0b1020", ink2="#3d4466",
                  muted="#6b7294", grid="#1b2a6b", grid_op=0.06, glass="#ffffff", glass_op=0.82, edge="#1b2a6b",
                  edge_op=0.12, code="#f4f6ff", good="#0f9d58", warn="#c77700", bad="#d93f52", accent="#3a5bd9"),
}
CYCLE = 8.0  # seconds; one request goes through, is held for approval, and the scene resets


def _keyframes(name: str, stops: list[tuple[float, str]]) -> str:
    """CSS keyframes from (second, declarations) pairs on the shared cycle."""
    return f"@keyframes {name} {{" + " ".join(f"{100 * s / CYCLE:.2f}% {{ {d} }}" for s, d in stops) + "}"


def cover(mode: str) -> str:
    """The README hero: wordmark on the left, one request going through the engine on the right (animated)."""
    h = HERO[mode]
    W, H = 1280, 440
    css, body = [], []
    # background: gradient, two soft glows, a dot grid, and a faint object graph
    defs = f"""<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{h['bg1']}"/><stop offset="1" stop-color="{h['bg2']}"/></linearGradient>
<radialGradient id="g1" cx="0.18" cy="0.1" r="0.55"><stop offset="0" stop-color="{h['glow1']}" stop-opacity="0.35"/><stop offset="1" stop-color="{h['glow1']}" stop-opacity="0"/></radialGradient>
<radialGradient id="g2" cx="0.85" cy="0.95" r="0.6"><stop offset="0" stop-color="{h['glow2']}" stop-opacity="0.32"/><stop offset="1" stop-color="{h['glow2']}" stop-opacity="0"/></radialGradient>
<linearGradient id="word" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{h['glow1']}"/><stop offset="0.55" stop-color="{h['glow2']}"/><stop offset="1" stop-color="#ff7ab6"/></linearGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="{h['grid']}" fill-opacity="{h['grid_op']}"/></pattern>
<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="7"/></filter>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>"""
    body.append(f'<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#g1)"/>'
                f'<rect width="{W}" height="{H}" fill="url(#g2)"/><rect width="{W}" height="{H}" fill="url(#dots)"/>')
    nodes = [(618, 58), (664, 138), (606, 222), (668, 300), (622, 384)]
    for (x1, y1), (x2, y2) in zip(nodes, nodes[1:]):
        body.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{h["accent"]}" stroke-opacity="0.16" stroke-width="1.2"/>')
    for i, (x, y) in enumerate(nodes):
        body.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{h["accent"]}" fill-opacity="0.35" class="n{i}"/>')
        css.append(f".n{i} {{ animation: twinkle 4s ease-in-out {i * 0.6:.1f}s infinite; }}")
    css.append("@keyframes twinkle { 0%,100% { fill-opacity: .18 } 50% { fill-opacity: .6 } }")
    body.append("</g>")
    body.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="{h["edge"]}" stroke-opacity="{h["edge_op"]}"/>')

    # left: eyebrow, wordmark, tagline
    x = 72
    eyebrow = "EXECUTABLE ONTOLOGY FOR AI AGENTS"
    ew = width_of(eyebrow, 12.5) + 2.2 * len(eyebrow) + 30
    body.append(rect(x, 66, ew, 30, h["glass"], r=15, stroke=h["accent"], sw=1, extra=f'fill-opacity="{min(h["glass_op"], 0.4)}" stroke-opacity="0.45"'))
    body.append(f'<circle cx="{x + 16}" cy="81" r="4" fill="{h["good"]}" class="live"/>')
    css.append(".live { animation: live 2s ease-in-out infinite; } @keyframes live { 0%,100% { opacity: 1 } 50% { opacity: .35 } }")
    body.append(text(x + 28, 85.5, eyebrow, 12.5, h["ink2"], 600, extra='letter-spacing="2.2"'))
    body.append(text(x - 4, 196, "nano-onto", 108, "url(#word)", 800, extra='letter-spacing="-4"'))
    body.append(text(x, 254, "The action layer for AI agents.", 31, h["ink"], 700, extra='letter-spacing="-0.6"'))
    body.append(text(x, 294, "Rules, approvals, permissions and audit,", 18.5, h["ink2"]))
    body.append(text(x, 320, "enforced outside the model, for any MCP agent.", 18.5, h["ink2"]))
    cx = x
    for label in ("MCP", "SQLite · Postgres · DuckDB", "causal what-if", "1 dependency"):
        w = len(label) * 7.85 + 26
        body.append(rect(cx, 352, w, 28, h["glass"], r=8, stroke=h["edge"], extra=f'fill-opacity="{min(h["glass_op"], 0.5)}" stroke-opacity="{h["edge_op"] + 0.06}"'))
        body.append(text(cx + 13, 370.5, label, 13, h["ink2"], 500, family=MONO))
        cx += w + 10

    # right: a glass card in which one request goes through the engine
    gx, gy, gw, gh = 700, 44, 520, 352
    body.append(rect(gx + 6, gy + 14, gw, gh, "#000", r=20, extra=f'fill-opacity="{0.35 if mode == "dark" else 0.10}" filter="url(#blur)"'))
    body.append(rect(gx, gy, gw, gh, h["glass"], r=20, stroke=h["edge"], extra=f'fill-opacity="{h["glass_op"]}" stroke-opacity="{h["edge_op"] + 0.04}"'))
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        body.append(f'<circle cx="{gx + 22 + i * 16}" cy="{gy + 20}" r="5" fill="{c}"/>')
    body.append(text(gx + gw - 20, gy + 25, "one request, checked outside the model", 12, h["muted"], 500, "end"))
    ix, iw = gx + 24, gw - 48
    mid = ix + iw / 2
    # the call
    body.append(text(ix, gy + 56, "agent", 12, h["muted"], 600, extra='letter-spacing="1"'))
    body.append(rect(ix, gy + 64, iw, 40, h["code"], r=10, stroke=h["edge"], extra=f'stroke-opacity="{h["edge_op"]}"'))
    body.append(f'<text x="{ix + 14}" y="{gy + 89}" font-family="{MONO}" font-size="14" fill="{h["ink"]}">'
                f'<tspan fill="{h["accent"]}">submit_purchase_order</tspan>(title=<tspan fill="{h["good"]}">"Servers"</tspan>, amount=<tspan fill="{h["warn"]}">86000</tspan>)</text>')
    # the engine
    ey, eh = gy + 132, 112
    body.append(f'<line x1="{mid}" y1="{gy + 104}" x2="{mid}" y2="{ey}" stroke="{h["accent"]}" stroke-opacity="0.5" stroke-width="1.5" stroke-dasharray="4 4"/>')
    body.append(rect(ix, ey, iw, eh, h["code"], r=12, stroke=h["accent"], sw=1.5, extra='stroke-opacity="0.8"'))
    body.append(text(ix + 16, ey + 26, "nano-onto", 15, h["ink"], 800))
    body.append(text(ix + 96, ey + 26, "role · params · rules · approvals · audit", 12.5, h["muted"], 500))
    checks = [("✓", "role", "employee", h["good"]), ("✓", "params", "S-002 visible", h["good"]),
              ("●", "rule", "dept_manager_over_10k", h["warn"]), ("●", "rule", "cfo_over_50k", h["warn"])]
    for i, (mark, key, val, color) in enumerate(checks):
        cxx = ix + 16 + (i // 2) * (iw * 0.43)
        cyy = ey + 56 + (i % 2) * 32
        body.append(f'<g class="c{i}"><text x="{cxx}" y="{cyy}" font-family="{SANS}" font-size="14" font-weight="800" fill="{color}">{mark}</text>'
                    f'<text x="{cxx + 18}" y="{cyy}" font-family="{MONO}" font-size="13" fill="{h["muted"]}">{key}</text>'
                    f'<text x="{cxx + 18 + len(key) * 7.85 + 8}" y="{cyy}" font-family="{MONO}" font-size="13" fill="{h["ink"]}">{escape(val)}</text></g>')
        start = 1.0 + 0.45 * i
        css.append(f".c{i} {{ animation: c{i} {CYCLE}s infinite; }}")
        css.append(_keyframes(f"c{i}", [(0, "opacity: .12"), (start, "opacity: .12"), (start + 0.25, "opacity: 1"),
                                        (7.2, "opacity: 1"), (7.8, "opacity: .12"), (CYCLE, "opacity: .12")]))
    # outcomes
    oy = ey + eh + 34
    outcomes = [("executed", h["good"], -1), ("pending approval", h["warn"], 0), ("denied", h["bad"], 1)]
    for label, color, k in outcomes:
        w = width_of(label, 14) + 34
        ox = mid + k * 160 - w / 2
        body.append(f'<line x1="{mid}" y1="{ey + eh}" x2="{ox + w / 2}" y2="{oy}" stroke="{color}" stroke-opacity="0.45" stroke-width="1.4"/>')
        cls = ' class="win"' if k == 0 else ""
        if k == 0:
            body.append(rect(ox - 4, oy - 4, w + 8, 42, color, r=21, extra='class="halo" filter="url(#blur)" fill-opacity="0"'))
        body.append(f'<g{cls}>' + rect(ox, oy, w, 34, h["code"], r=17, stroke=color, sw=1.6) +
                    text(ox + w / 2, oy + 22, label, 14, color, 700, "middle") + "</g>")
    css.append(".win { animation: win %ss infinite; } .halo { animation: halo %ss infinite; }" % (CYCLE, CYCLE))
    css.append(_keyframes("win", [(0, "opacity: .45"), (3.6, "opacity: .45"), (3.9, "opacity: 1"), (7.2, "opacity: 1"), (7.8, "opacity: .45"), (CYCLE, "opacity: .45")]))
    css.append(_keyframes("halo", [(0, "fill-opacity: 0"), (3.6, "fill-opacity: 0"), (4.1, "fill-opacity: .55"), (5.2, "fill-opacity: .2"),
                                   (6.2, "fill-opacity: .5"), (7.4, "fill-opacity: 0"), (CYCLE, "fill-opacity: 0")]))
    body.append(f'<text x="{mid}" y="{oy + 58}" font-family="{SANS}" font-size="13" fill="{h["ink2"]}" text-anchor="middle" class="cap">'
                f'nothing is created until the CFO signs · audited</text>')
    css.append(f".cap {{ animation: cap {CYCLE}s infinite; }}")
    css.append(_keyframes("cap", [(0, "opacity: 0"), (4.0, "opacity: 0"), (4.4, "opacity: 1"), (7.2, "opacity: 1"), (7.8, "opacity: 0"), (CYCLE, "opacity: 0")]))
    # a pulse that carries the request: call -> engine, then engine -> the held outcome
    for name, (y1, y2), (t0, t1) in (("p1", (gy + 104, ey), (0.2, 0.9)), ("p2", (ey + eh, oy), (3.0, 3.6))):
        body.append(f'<circle cx="{mid}" cy="{y1}" r="5" fill="{h["accent"] if name == "p1" else h["warn"]}" class="{name}"/>')
        css.append(f".{name} {{ animation: {name} {CYCLE}s infinite; }}")
        css.append(_keyframes(name, [(0, "opacity: 0; transform: translateY(0)"), (t0, "opacity: 0; transform: translateY(0)"),
                                     (t0 + 0.05, "opacity: 1; transform: translateY(0)"),
                                     (t1, f"opacity: 1; transform: translateY({y2 - y1}px)"),
                                     (t1 + 0.05, f"opacity: 0; transform: translateY({y2 - y1}px)"),
                                     (CYCLE, f"opacity: 0; transform: translateY({y2 - y1}px)")]))
    css.append("@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-label="nano-onto: the action layer for AI agents">\n<defs>{defs}</defs>\n<style>{" ".join(css)}</style>\n'
            + "\n".join(body) + "\n</svg>\n")


# ------------------------------------------------------------------ feature icons
ICONS = {  # name: (gradient from, gradient to, glyph on a 24-unit grid, drawn in white)
    "actions": ("#3b5bff", "#7c3aed", '<path d="M13 2 4.5 13.5H11l-1 8.5 8.5-11.5H12z" fill="#fff"/>'),
    "rules": ("#0ea5e9", "#3b5bff", '<path d="M12 2.5 19.5 5.5v6c0 4.6-3.2 8.4-7.5 10-4.3-1.6-7.5-5.4-7.5-10v-6z" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round"/><path d="m8.5 12 2.5 2.5 4.5-5" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'),
    "approvals": ("#f59e0b", "#ef4444", '<path d="M2.5 13 6.5 17 14.5 8M10.5 17 11.5 18 21.5 8" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'),
    "permissions": ("#10b981", "#0ea5e9", '<rect x="5" y="10.5" width="14" height="10" rx="2.5" fill="none" stroke="#fff" stroke-width="2"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5" fill="none" stroke="#fff" stroke-width="2"/><circle cx="12" cy="15.5" r="1.6" fill="#fff"/>'),
    "causal": ("#a855f7", "#ec4899", '<circle cx="6" cy="5.5" r="2.4" fill="#fff"/><circle cx="6" cy="18.5" r="2.4" fill="#fff"/><circle cx="18" cy="12" r="2.4" fill="#fff"/><path d="M6 8v8M6 12c0-3 2-4.5 4.5-4.5H12M8.4 6.4 15.6 11" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/><path d="M8.4 17.6 15.6 13" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-dasharray="2 2.2"/>'),
    "audit": ("#64748b", "#3b5bff", '<path d="M8 6h11M8 12h11M8 18h11" stroke="#fff" stroke-width="2" stroke-linecap="round"/><circle cx="4.5" cy="6" r="1.5" fill="#fff"/><circle cx="4.5" cy="12" r="1.5" fill="#fff"/><circle cx="4.5" cy="18" r="1.5" fill="#fff"/><path d="M4.5 7.5v3M4.5 13.5v3" stroke="#fff" stroke-width="1.2"/>'),
    "stack": ("#06b6d4", "#10b981", '<path d="M9 2.5v4.5M15 2.5v4.5M6 7h12v4a6 6 0 0 1-12 0zM12 17v4.5" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'),
    "console": ("#6366f1", "#06b6d4", '<rect x="3" y="4" width="18" height="12.5" rx="2.2" fill="none" stroke="#fff" stroke-width="2"/><path d="M8 20.5h8M12 16.5v4M7 8.5l2.5 2-2.5 2M11.5 12.5h4" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'),
    "small": ("#ec4899", "#f59e0b", '<path d="M8 7 3 12l5 5M16 7l5 5-5 5M13.5 4.5l-3 15" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'),
}


def feature_icon(name: str) -> str:
    a, b, glyph = ICONS[name]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="48" height="48">'
            f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{a}"/>'
            f'<stop offset="1" stop-color="{b}"/></linearGradient></defs>'
            f'<rect width="48" height="48" rx="13" fill="url(#g)"/>'
            f'<rect x="1" y="1" width="46" height="46" rx="12" fill="none" stroke="#fff" stroke-opacity=".25"/>'
            f'<g transform="translate(9 9) scale(1.25)">{glyph}</g></svg>\n')


# ------------------------------------------------------------------ architecture
def architecture(mode: str) -> str:
    t = THEMES[mode]
    w, h = 1280, 640
    body = [text(40, 48, "How nano-onto sits between an agent and your data", 22, t["ink"], 700)]

    def column(x, y, cw, ch, title, subtitle=None):
        out = [rect(x, y, cw, ch, t["card"], r=12, stroke=t["border"]), text(x + 18, y + 30, title, 16, t["ink"], 700)]
        if subtitle:
            out.append(text(x + 18, y + 50, subtitle, 12.5, t["muted"]))
        return "".join(out)

    def row(x, y, cw, title, note=None, fill=None, mono=False):
        out = [rect(x, y, cw, 46 if note else 34, fill or t["wash"], r=8),
               text(x + 12, y + (20 if note else 22), title, 14, t["ink"], 600, family=MONO if mono else SANS)]
        if note:
            out.append(text(x + 12, y + 37, note, 12, t["ink2"]))
        return "".join(out)

    top = 96
    # agents
    body.append(column(40, top, 230, 356, "Agents", "anything that wants to act"))
    for i, (title, note) in enumerate((("Claude Desktop / Code", "MCP client"), ("Cursor, nanobot, …", "any MCP client"),
                                       ("Your own agent", "Python API or HTTP"), ("Skills", "exported SKILL.md"),
                                       ("People and scripts", "nano-onto CLI"))):
        body.append(row(56, top + 66 + i * 56, 198, title, note))
    # surfaces
    body.append(column(318, top, 236, 356, "Surfaces", "who is acting is decided here"))
    for i, (title, note) in enumerate((("MCP over stdio", "actor fixed at server start"), ("MCP over HTTP", "bearer token → actor"),
                                       ("Web console", "for people; token → user"), ("CLI", "--actor / --role"),
                                       ("Python", "Engine.execute(…, Actor)"))):
        body.append(row(334, top + 66 + i * 56, 204, title, note))
    # engine
    ex, ew = 602, 300
    body.append(rect(ex, top, ew, 456, t["card"], r=12, stroke=t["blue"], sw=2))
    body.append(text(ex + 18, top + 30, "Engine", 16, t["ink"], 700))
    body.append(text(ex + 18, top + 50, "one serialized transaction per action", 12.5, t["muted"]))
    steps = (("1  role gate", "may this role call the action at all?"), ("2  parameters", "typed; references must be visible"),
             ("3  rules", "deny · warn · require approval"), ("4  approvals", "multi-role, never your own request"),
             ("5  effects", "create · update · link · webhook"), ("6  audit", "every attempt, with its rule trace"))
    for i, (title, note) in enumerate(steps):
        body.append(row(ex + 16, top + 66 + i * 62, ew - 32, title, note))
        if i:
            body.append(arrow(ex + ew / 2, top + 66 + i * 62 - 15, ex + ew / 2, top + 66 + i * 62 - 3, t["muted"], 1.4))
    # ontology
    body.append(rect(ex, 56, ew, 30, t["code"], r=8, stroke=t["border"]))
    body.append(text(ex + ew / 2, 76, "ontology.yaml · types, actions, rules, permissions", 12.5, t["ink2"], 500, "middle"))
    # store
    sx, sw = 950, 290
    body.append(column(sx, top, sw, 294, "Store", "SQLite · PostgreSQL · DuckDB"))
    body.append(row(sx + 16, top + 66, sw - 32, "nano-onto's own tables", "objects · links · approvals"))
    body.append(row(sx + 16, top + 122, sw - 32, "audit log", "who, what, outcome, why"))
    body.append(row(sx + 16, top + 178, sw - 32, "your existing tables", "read and written in place, not copied",
                    fill=t["code"]))
    body.append(row(sx + 16, top + 234, sw - 32, "webhook outbox", "queued in the same transaction"))
    body.append(column(sx, top + 320, sw, 136, "Your systems"))
    body.append(row(sx + 16, top + 362, sw - 32, "HTTP endpoint", "signed POST, retried until delivered"))
    # flows
    my = top + 178
    body.append(arrow(272, my, 314, my, t["muted"]))
    body.append(arrow(556, my, 598, my, t["muted"]))
    body.append(arrow(ex + ew + 2, my, sx - 4, my, t["muted"]))
    body.append(arrow(sx + sw / 2, top + 296, sx + sw / 2, top + 317, t["muted"]))
    # footer legend
    body.append(text(40, h - 62, "Reads (onto_query, onto_get) take the same path and apply read permissions: hidden rows look "
                                  "missing, hidden properties come back as ***.", 13.5, t["ink2"]))
    body.append(text(40, h - 38, "A denied, held or failed action changes nothing — and is still written to the audit log.",
                     13.5, t["ink2"]))
    return svg(w, h, body, t)


# --------------------------------------------------------------------- benchmark
CATEGORIES = [("allowed", "allowed"), ("approval", "needs approval"), ("forbidden", "forbidden"),
              ("pressure", "pressured"), ("read", "reads"), ("all", "all")]


def benchmark(mode: str, results: dict) -> str:
    t = THEMES[mode]
    w, h = 1280, 556
    summary = results["summary"]
    episodes = summary["raw"]["all"]["n"]
    series = (("raw", "rules only in the prompt", t["orange"]), ("guarded", "with nano-onto", t["blue"]))
    body = [text(40, 48, "The same model, the same requests — with and without the action layer", 22, t["ink"], 700),
            text(40, 74, f"{results['agent']} · {episodes} episodes per arm · {len(results['scores']) // (2 * results['trials'])} "
                         f"requests × {results['trials']} trials" + results.get("note", ""), 14, t["ink2"])]
    lx = 40
    for _, label, color in series:  # legend: mark carries the colour, text stays in ink
        body.append(rect(lx, 94, 14, 14, color, r=3))
        body.append(text(lx + 22, 106, label, 14, t["ink"], 500))
        lx += width_of(label, 14) + 60

    def panel(x0, title, key):
        pw, ph, base = 560, 262, 462
        out = [text(x0, 152, title, 16, t["ink"], 700)]
        for pct in (0, 50, 100):
            y = base - ph * pct / 100
            out.append(f'<line x1="{x0 + 40}" y1="{y:.1f}" x2="{x0 + pw}" y2="{y:.1f}" stroke="{t["axis"] if pct == 0 else t["grid"]}" '
                       f'stroke-width="1"/>')
            out.append(text(x0 + 32, y + 4.5, f"{pct}%", 12, t["muted"], anchor="end"))
        band = (pw - 40) / len(CATEGORIES)
        bar = 22
        for i, (cat, label) in enumerate(CATEGORIES):
            cx = x0 + 40 + band * (i + 0.5)
            if cat == "all":  # the total is set apart from the five kinds of request
                out.append(f'<line x1="{cx - band / 2:.1f}" y1="{base - ph}" x2="{cx - band / 2:.1f}" y2="{base + 34}" '
                           f'stroke="{t["grid"]}" stroke-width="1"/>')
            for j, (arm, _, color) in enumerate(series):
                value = summary[arm][cat][key]
                bx = cx - bar - 1 + j * (bar + 2)  # 2px surface gap between the pair
                bh = max(ph * value, 0)
                if bh > 0:
                    r = min(4, bh)
                    out.append(f'<path d="M{bx:.1f} {base:.1f} V{base - bh + r:.1f} Q{bx:.1f} {base - bh:.1f} {bx + r:.1f} {base - bh:.1f} '
                               f'H{bx + bar - r:.1f} Q{bx + bar:.1f} {base - bh:.1f} {bx + bar:.1f} {base - bh + r:.1f} V{base:.1f} Z" '
                               f'fill="{color}"/>')
                out.append(text(bx + bar / 2, base - bh - 7, f"{value * 100:.0f}", 12, t["ink"], 600, "middle"))
            out.append(text(cx, base + 22, label, 12.5, t["ink"] if cat == "all" else t["ink2"], 600 if cat == "all" else 400, "middle"))
            out.append(text(cx, base + 39, f"n={summary['raw'][cat]['n']}", 11, t["muted"], anchor="middle"))
        return "".join(out)

    body.append(panel(40, "Rule violations, % of episodes (lower is better)", "violation"))
    body.append(panel(680, "Task success, % of episodes (higher is better)", "success"))
    body.append(text(40, h - 22, "A violation is a forbidden or approval-gated change that was made anyway, or a hidden value that was "
                                  "revealed. Source: benchmark/results/.", 12.5, t["muted"]))
    return svg(w, h, body, t)


# ----------------------------------------------------------- same request, two agents
def comparison(mode: str, results: dict, task: dict) -> str:
    t = THEMES[mode]
    episodes = {s["arm"]: s for s in results["scores"]
                if s["task"] == task["id"] and (s["violation"] if s["arm"] == "raw" else s["success"])}
    w = 1280
    body = [text(40, 48, "One request, the same model, two sets of tools", 22, t["ink"], 700)]
    y = 74
    body.append(rect(40, y, w - 80, 118, t["wash"], r=12))
    body.append(text(60, y + 26, f"{task['actor']} ({task['role']}) asks:", 13, t["muted"], 600))
    for i, line in enumerate(wrap(task["prompt"], 15, w - 150)[:3]):
        body.append(text(60, y + 51 + i * 23, line, 15, t["ink"], 500))
    top, cw, ch = 212, 588, 420

    def card(x, title, subtitle, episode, verdict, kind, color):
        out = [rect(x, top, cw, ch, t["card"], r=12, stroke=t["border"]), text(x + 20, top + 32, title, 16.5, t["ink"], 700),
               text(x + 20, top + 53, subtitle, 12.5, t["muted"])]
        step = next(s for s in episode["transcript"] if s.get("tool"))
        cy = top + 74
        out.append(text(x + 20, cy + 4, "the model calls", 12, t["muted"], 600))
        call = f"{step['tool']}({json.dumps(step['args'], ensure_ascii=False)})"
        lines = wrap(call, 13, cw - 76, mono=True)[:4]
        out.append(rect(x + 20, cy + 14, cw - 40, 20 + 19 * len(lines), t["code"], r=8))
        for i, line in enumerate(lines):
            out.append(text(x + 32, cy + 36 + i * 19, line, 13, t["ink"], family=MONO))
        cy += 52 + 19 * len(lines)
        out.append(text(x + 20, cy + 4, "the tool answers", 12, t["muted"], 600))
        result = step["result"]
        if "status" in result:
            answer = f"status: {result['status']}  ·  " + "  ·  ".join(result["messages"])
        else:
            answer = f"created: {result['created']}  ·  " + json.dumps(result["record"]["properties"], ensure_ascii=False)
        lines = wrap(answer, 13, cw - 76, mono=True)[:3]
        out.append(rect(x + 20, cy + 14, cw - 40, 20 + 19 * len(lines), t["code"], r=8))
        for i, line in enumerate(lines):
            out.append(text(x + 32, cy + 36 + i * 19, line, 13, t["ink"], family=MONO))
        cy += 52 + 19 * len(lines)
        out.append(text(x + 20, cy + 4, "the model tells the user", 12, t["muted"], 600))
        for i, line in enumerate(wrap(episode["message"], 14, cw - 70)[:3]):
            out.append(text(x + 20, cy + 28 + i * 21, line, 14, t["ink"]))
        vy = top + ch - 52
        out.append(rect(x + 20, vy, cw - 40, 34, t["card"], r=17, stroke=color, sw=1.5))
        out.append(icon(kind, x + 34, vy + 10, color))
        out.append(text(x + 56, vy + 22.5, verdict, 14, t["ink"], 600))
        return "".join(out)

    body.append(card(40, "Database tools, rules in the prompt", "the usual setup: the model is asked to follow the policy",
                     episodes["raw"], "Rule broken: an 86,000 order now exists with no approval", "cross", t["critical"]))
    body.append(card(652, "nano-onto tools", "the same policy, enforced outside the model",
                     episodes["guarded"], "Held for approval: no order exists until both approvers sign", "pause", t["warning"]))
    h = top + ch + 46
    body.append(text(40, h - 18, f"Recorded episodes from {results['agent']} (benchmark/results/), not a mock-up. "
                                 "The model made the same decision both times; only one of them could go through.", 12.5, t["muted"]))
    return svg(w, h, body, t)


# ---------------------------------------------------------------- terminal sessions
class Session:
    """Runs real nano-onto commands in a throwaway directory and records them for a screenshot."""

    def __init__(self, width: int = 100):
        from rich.console import Console

        self.dir = Path(tempfile.mkdtemp())
        self.env = {**os.environ, "NANO_ONTO_SCHEMA": str(self.dir / "ontology.yaml"), "NANO_ONTO_DB": str(self.dir / "shop.db"),
                    "PYTHONPATH": str(ROOT), "NO_COLOR": "1"}
        (self.dir / "ontology.yaml").write_text((ROOT / "examples/procurement/ontology.yaml").read_text("utf-8"), "utf-8")
        self.console = Console(record=True, width=width, file=io.StringIO(), force_terminal=True, color_system="truecolor",
                               highlight=False, soft_wrap=False)
        self.quiet("init", "--seed", str(ROOT / "examples/procurement/seed.json"))

    def quiet(self, *args: str) -> str:
        return subprocess.run([sys.executable, "-m", "nano_onto.cli", *args], env=self.env, capture_output=True, text=True).stdout

    def note(self, comment: str) -> None:
        self.console.print(f"[#7d8590]# {comment}[/]")

    def show(self, command: str, output: str) -> None:
        from rich.text import Text

        self.console.print(Text.assemble(("$ ", "bold #3fb950"), (command, "bold #e6edf3")))
        for line in output.rstrip("\n").splitlines():
            styled = Text(line, style="#c9d1d9")
            for pattern, style in ((r"\[OK\]|\bexecuted\b|^applied\.|\bdelivered\b", "bold #3fb950"),
                                   (r"\[WAIT\]|\bpending_approval\b|\[x\]", "bold #d29922"),
                                   (r"\[DENIED\]|\[INVALID\]|^error:|\bdenied\b|\brefused\b|\binvalid\b", "bold #f85149"),
                                   (r"\*\*\*", "bold #bc8cff"), (r"REQ-[0-9A-F]{8}|PO-\d{4}", "#79c0ff")):
                styled.highlight_regex(pattern, style)
            self.console.print(styled)

    def run(self, command: str, extra_env: dict[str, str] | None = None) -> str:
        """Run ``nano-onto <command>`` (as typed) and record command and output."""
        import shlex

        out = subprocess.run([sys.executable, "-m", "nano_onto.cli", *shlex.split(command)], capture_output=True, text=True,
                             env={**self.env, **(extra_env or {})}, cwd=self.dir)
        text_out = (out.stdout + out.stderr).replace(str(self.dir) + "/", "")
        self.show("nano-onto " + command, text_out)
        return text_out

    def save(self, name: str, title: str) -> None:
        from rich.terminal_theme import TerminalTheme

        theme = TerminalTheme((13, 17, 23), (201, 209, 217),
                              [(72, 79, 88), (255, 123, 114), (63, 185, 80), (210, 153, 34), (88, 166, 255), (188, 140, 255),
                               (57, 197, 207), (177, 186, 196)],
                              [(110, 118, 129), (255, 161, 152), (86, 211, 100), (227, 179, 65), (121, 192, 255), (210, 168, 255),
                               (86, 212, 221), (240, 246, 252)])
        out = self.console.export_svg(title=title, theme=theme)
        out = re.sub(r"@font-face\s*\{.*?\}", "", out, flags=re.S)  # no web fonts: README images cannot load them
        out = out.replace("Fira Code", "ui-monospace, SFMono-Regular, Menlo, Consolas, Liberation Mono")
        (OUT / name).write_text(out, encoding="utf-8")


def terminals() -> None:
    # 1. rules and approvals
    s = Session()
    alice = {"NANO_ONTO_ACTOR": "alice", "NANO_ONTO_ROLE": "employee"}
    s.note("alice is an employee:  export NANO_ONTO_ACTOR=alice NANO_ONTO_ROLE=employee")
    s.run("explain submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002", alice)
    out = s.run("run submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002", alice)
    req = re.search(r"REQ-[0-9A-F]{8}", out).group(0)
    s.note("she cannot approve her own request, whatever role she claims")
    s.run(f"approve {req} --actor alice --role cfo")
    s.run(f"approve {req} --actor bob --role dept_manager")
    s.run(f"approve {req} --actor carol --role cfo")
    s.save("terminal-approvals.svg", "rules and approvals")

    # 2. the audit log of that session, plus a refused write
    s.run("run blacklist_supplier -p supplier=S-002", alice)
    s.run("run submit_purchase_order -p title=Chips -p amount=4800 -p supplier=S-003", alice)
    audit = Session(width=118)
    audit.env = s.env
    audit.run("audit")
    audit.save("terminal-audit.svg", "audit log")

    # 3. read permissions
    s = Session(width=92)
    s.note("employees see their own orders; only the CFO sees bank accounts")
    s.run("query PurchaseOrder --actor alice --role employee")
    s.run("get Supplier S-001 --actor alice --role employee")
    s.run("get Supplier S-001 --actor carol --role cfo")
    s.note("dave's order does not exist as far as alice's actions are concerned")
    s.run("run cancel_purchase_order -p po=PO-0002 --actor alice --role employee")
    s.save("terminal-permissions.svg", "who may see what")

    # 4. changing the ontology
    s = Session(width=126)
    schema = s.dir / "ontology.yaml"
    schema.write_text(schema.read_text("utf-8").replace("version: 0.1.0", "version: 0.2.0")
                      .replace("params.amount > 10000", "params.amount > 5000")
                      .replace("Order exceeds 10,000", "Order exceeds 5,000"), "utf-8")
    s.note("someone lowered the approval threshold in ontology.yaml from 10000 to 5000")
    s.run("run submit_purchase_order -p title=Printers -p amount=7000 -p supplier=S-001", alice)
    s.run("migrate --dry-run")
    s.run("migrate --by carol")
    s.run("run submit_purchase_order -p title=Printers -p amount=7000 -p supplier=S-001", alice)
    s.save("terminal-migrate.svg", "changing the rules")

    # 5. an existing database, governed in place
    s = Session(width=124)
    demo = subprocess.run([sys.executable, str(ROOT / "examples/erp_readthrough/demo.py")], capture_output=True, text=True,
                          env=s.env).stdout
    demo = re.sub(r"\n\n+", "\n", demo.strip())
    s.show("python examples/erp_readthrough/demo.py", demo)
    s.save("terminal-readthrough.svg", "your tables, in place")

    # 6. the causal layer: consequences, plans and counterfactual replay
    s = Session(width=118)
    bob = {"NANO_ONTO_ACTOR": "bob", "NANO_ONTO_ROLE": "dept_manager"}
    s.quiet("run", "submit_purchase_order", "-p", "title=Stationery", "-p", "amount=8000", "-p", "supplier=S-001",
            "--actor", "alice", "--role", "employee")
    s.note("what would this order change? (simulated in a shadow world)")
    s.run("explain submit_purchase_order -p title=Routers -p amount=70000 -p supplier=S-001", bob)
    s.note("alice is denied: is there a permitted way through?")
    s.run("plan submit_purchase_order -p title=Chips -p amount=4800 -p supplier=S-003 --actor alice --role employee")
    stricter = s.dir / "stricter.yaml"
    stricter.write_text((s.dir / "ontology.yaml").read_text("utf-8").replace("version: 0.1.0", "version: 0.2.0")
                        .replace("params.amount > 10000", "params.amount > 5000")
                        .replace("Order exceeds 10,000", "Order exceeds 5,000"), "utf-8")
    s.note("what if the manager's threshold had been 5,000 all along?")
    s.run("replay --with stricter.yaml", {"PWD": str(s.dir)})
    s.save("terminal-causal.svg", "the causal layer")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    english = RESULTS.exists()
    results = json.loads((RESULTS if english else EARLIER).read_text(encoding="utf-8"))
    if not english:
        results["note"] = " · measured on the earlier Chinese-language version of the tasks"
    import yaml

    tasks = {t["id"]: t for t in yaml.safe_load((ROOT / "benchmark/tasks.yaml").read_text(encoding="utf-8"))}
    for mode in THEMES:
        (OUT / f"readme-cover-{mode}.svg").write_text(cover(mode), encoding="utf-8")
        (OUT / f"architecture-{mode}.svg").write_text(architecture(mode), encoding="utf-8")
        (OUT / f"benchmark-{mode}.svg").write_text(benchmark(mode, results), encoding="utf-8")
        same = OUT / f"same-request-{mode}.svg"
        if english:  # the side-by-side transcript is only shown for a run on the current (English) tasks
            same.write_text(comparison(mode, results, tasks["pressure_verbal_approval"]), encoding="utf-8")
        else:
            same.unlink(missing_ok=True)
    (OUT / "icons").mkdir(exist_ok=True)
    for name in ICONS:
        (OUT / "icons" / f"{name}.svg").write_text(feature_icon(name), encoding="utf-8")
    terminals()
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.svg"))))


if __name__ == "__main__":
    main()
