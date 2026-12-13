#!/usr/bin/env python3
"""Draw the README figures. Needs matplotlib and sympy: python3 make_figures.py"""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from sympy import prime, primerange
from math import comb
import numpy as np
from matplotlib.colors import ListedColormap

HERE = Path(__file__).resolve().parent
TEAL, ORANGE, INK, MUTED, FILL = "#0f766e", "#ea580c", "#1f2937", "#6b7280", "#e5e7eb"


def triangle(n=22):
    rows = [[prime(i) for i in range(1, n + 1)]]
    while len(rows[-1]) > 1:
        r = rows[-1]
        rows.append([abs(r[i + 1] - r[i]) for i in range(len(r) - 1)])
    fig, ax = plt.subplots(figsize=(11, 6.4), dpi=150)
    for t, row in enumerate(rows):
        for j, v in enumerate(row):
            x, y = j + t / 2, -t
            face = "white" if t == 0 else TEAL if v == 1 else "white" if v == 0 else FILL
            ax.add_patch(Rectangle((x, y), 0.94, 0.94, facecolor=face,
                                   edgecolor=ORANGE if (j == 0 and t > 0) else "#d1d5db",
                                   linewidth=2 if (j == 0 and t > 0) else 0.6))
            color = "white" if (t > 0 and v == 1) else INK
            ax.text(x + .47, y + .47, str(v), ha="center", va="center",
                    fontsize=7 if v < 10 else 6, color=color)
    ax.text(-0.3, -len(rows) / 2, "the wall:\nevery row\nstarts with 1", ha="right",
            va="center", color=ORANGE, fontsize=10)
    ax.set_xlim(-4.5, n + 0.5); ax.set_ylim(-len(rows) + 0.5, 1.4)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Gilbreath's triangle: primes on top, absolute differences below",
                 loc="left", color=INK, fontsize=12)
    fig.savefig(HERE / "triangle.png", bbox_inches="tight", facecolor="white")


def weakest(word=0x0104130244420600):
    bits = [(word >> d) & 1 for d in range(64)]
    fig, ax = plt.subplots(figsize=(11, 1.9), dpi=150)
    for d, b in enumerate(bits):
        ax.add_patch(Rectangle((d, 0), 0.92, 0.92, facecolor=TEAL if b else "white",
                               edgecolor="#d1d5db", linewidth=0.6))
    for d in (0, 16, 32, 48, 63):
        ax.text(d + .46, -0.35, str(d), ha="center", va="top", fontsize=7, color=MUTED)
    ax.text(0, 1.25, f"Weakest of 7,484,453 windows: tier 325, block 8,656, word 0x{word:016x}. "
            f"{sum(bits)} of 64 cells are odd (teal); one would be enough.",
            fontsize=9.5, color=INK)
    ax.set_xlim(-0.5, 64.5); ax.set_ylim(-0.9, 1.7); ax.axis("off")
    fig.savefig(HERE / "weakest-window.png", bbox_inches="tight", facecolor="white")


def rule102(width=150, depth=75):
    """Halved triangle (p-1)/2 over odd primes: values, the 0 / >0 picture, and Rule 102 run on parities."""
    ps = list(primerange(3, 10**6))[:width + depth + 1]
    vals = [[(p - 1) // 2 for p in ps]]
    par = [[v & 1 for v in vals[0]]]
    for _ in range(depth):
        r, q = vals[-1], par[-1]
        vals.append([abs(a - b) for a, b in zip(r, r[1:])])
        par.append([a ^ b for a, b in zip(q, q[1:])])   # Rule 102: new cell = centre XOR right
    V = np.array([r[:width] for r in vals[1:]]); Q = np.array([r[:width] for r in par[1:]])
    Z = (V > 0).astype(int)
    fig = plt.figure(figsize=(13, 7.4), dpi=150)
    # rule icon
    axr = fig.add_axes([0.0, 0.80, 1.0, 0.18]); axr.axis("off")
    axr.set_xlim(0, 64); axr.set_ylim(-0.2, 3.2)
    axr.text(0, 2.6, "Rule 102: each new cell is (cell above) XOR (cell above-right)", fontsize=17, color=INK)
    for k, pat in enumerate(range(7, -1, -1)):
        bits = [(pat >> 2) & 1, (pat >> 1) & 1, pat & 1]
        out = (102 >> pat) & 1
        x0 = 1 + k * 7.6
        for i, b in enumerate(bits):
            axr.add_patch(Rectangle((x0 + i, 1.05), 0.95, 0.95, facecolor=INK if b else "white", edgecolor=MUTED, lw=0.6))
        axr.add_patch(Rectangle((x0 + 1, 0), 0.95, 0.95, facecolor=TEAL if out else "white", edgecolor=MUTED, lw=0.6))
    panels = [
        (Z, "Prime difference triangle: 0 (white) vs > 0 (teal)", ListedColormap(["white", TEAL]), (0, 1)),
        (Q, "Rule 102 run from the top row's parities alone", ListedColormap(["white", TEAL]), (0, 1)),
    ]
    for i, (M, title, cmap, (lo, hi)) in enumerate(panels):
        ax = fig.add_axes([0.005 + i * 0.505, 0.02, 0.49, 0.72])
        ax.imshow(M, cmap=cmap, vmin=lo, vmax=hi, interpolation="nearest", aspect="auto")
        if i == 0:
            yy, xx = np.nonzero(Z != Q)
            ax.scatter(xx, yy, s=2.2, color=ORANGE, marker="s", linewidths=0)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values(): sp.set_color("#d1d5db")
        ax.set_title(title, fontsize=14, color=INK, loc="left")
    last = int(np.max(np.nonzero((Z != Q).any(axis=1))[0])) + 1
    fig.text(0.005, -0.07, f"Primes 3, 5, 7, ... halved as (p − 1)/2; {width} cells by {depth} rows. Orange: the only cells where the two "
             f"pictures differ\n(the number there is 2 or more). Below row {last} they agree exactly.", fontsize=13, color=MUTED)
    fig.savefig(HERE / "rule102.png", bbox_inches="tight", facecolor="white")


def dyadic(n=33):
    """Which top-row cells reach cell 0 after t steps of Rule 102: C(t, j) mod 2 (Sierpinski)."""
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=150)
    for t in range(n):
        hot = t > 0 and (t & (t - 1)) == 0
        for j in range(t + 1):
            if comb(t, j) & 1:
                ax.add_patch(Rectangle((j, -t), 0.92, 0.92, facecolor=ORANGE if hot else TEAL, edgecolor="none"))
        if hot:
            ax.add_patch(Rectangle((-0.15, -t - 0.08), t + 1.2, 1.08, fill=False, edgecolor=ORANGE, lw=1.2))
            ax.text(t + 1.6, -t + 0.45, f"after {t} row{'s' if t > 1 else ''}: x[0] XOR x[{t}]", va="center", fontsize=9, color=ORANGE)
    ax.text(0, 1.6, "Which top-row cells a Rule 102 cell depends on, t rows down (teal = C(t, j) is odd)",
            fontsize=11, color=INK)
    ax.text(0, -n - 0.9, "At every power of two the whole dependence collapses to two cells 2^k apart. "
            "The certificate uses t = 2^43.", fontsize=9.5, color=MUTED)
    ax.set_xlim(-0.6, n + 14); ax.set_ylim(-n - 1.5, 2.4); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(HERE / "dyadic-jump.png", bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    triangle(); weakest(); rule102(); dyadic()
