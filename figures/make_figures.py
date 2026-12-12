#!/usr/bin/env python3
"""Draw the two README figures. Needs matplotlib and sympy: python3 make_figures.py"""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from sympy import prime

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


if __name__ == "__main__":
    triangle(); weakest()
