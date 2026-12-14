"""Build the report tables and figures from results/benchmark.csv.

Outputs (in results/):
  fig_nodes_per_level.png   nodes expanded per level, log scale, 3 algorithms
  fig_solved_vs_nodes.png   levels solved as a function of nodes expanded
  table_solved.tex               levels solved + node statistics per algorithm
  table_nodes.tex / table_nodes.md   per-level nodes expanded
  fig_dead_squares.png           dead squares drawn on two example levels
  table_levels.tex               level characteristics (boxes, floor, dead squares, solution size)
  table_budget.tex               levels solved under smaller node budgets (derived from the CSV)

Requires matplotlib (see requirements.txt).
Usage: python makeReportAssets.py [csv]
"""
import csv
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

CSV_PATH = sys.argv[1] if len(sys.argv) > 1 else "results/benchmark.csv"
OUT = "results/"
BUDGET = 1_000_000
ALGOS = ["bfs", "astar", "astar_dd"]
LABEL = {"bfs": "BFS", "astar": "A* (Manhattan)", "astar_dd": "A* + deadlock"}
SHORT = {"bfs": "BFS", "astar": "A*", "astar_dd": "A*+DD"}
COLOR = {"bfs": "#999999", "astar": "#0072B2", "astar_dd": "#E69F00"}  # colour-blind safe

with open(CSV_PATH, newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
levels = sorted({r["level"] for r in rows}, key=lambda n: int(n.split("_")[1]))
num = lambda lv: int(lv.split("_")[1])
data = {(r["level"], r["algo"]): r for r in rows}
solved = lambda lv, a: data[(lv, a)]["solved"] == "True"
nodes = lambda lv, a: int(data[(lv, a)]["nodes_expanded"])

plt.rcParams.update({"font.size": 7, "font.family": "serif", "axes.linewidth": 0.6})

# ---------------------------------------------------------------- figure 1
fig, ax = plt.subplots(figsize=(7.16, 2.7))
w = 0.27
for k, a in enumerate(ALGOS):
    for i, lv in enumerate(levels):
        x = i + (k - 1) * w
        if solved(lv, a):
            ax.bar(x, nodes(lv, a), w, color=COLOR[a], edgecolor="black", linewidth=0.3)
        else:  # budget exhausted: dashed outline reaching the budget line
            ax.bar(x, BUDGET, w, facecolor="none", edgecolor=COLOR[a],
                   linestyle="--", linewidth=0.9)
ax.set_yscale("log")
ax.set_ylim(100, 2_000_000)
ax.axhline(BUDGET, color="black", linewidth=0.5, linestyle=":")
ax.set_xticks(range(len(levels)))
ax.set_xticklabels([num(lv) for lv in levels], fontsize=5.5)
ax.set_xlabel("Microban level")
ax.set_ylabel("Nodes expanded (log)")
handles = [Patch(facecolor=COLOR[a], edgecolor="black", linewidth=0.3, label=LABEL[a]) for a in ALGOS]
handles.append(Patch(facecolor="none", edgecolor="black", linestyle="--", label="Budget (1M) exhausted"))
ax.legend(handles=handles, ncol=4, loc="upper left", frameon=False, fontsize=6.5)
ax.set_ylim(100, 6_000_000)
fig.tight_layout()
fig.savefig(OUT + "fig_nodes_per_level.png", dpi=300)
plt.close(fig)

# ---------------------------------------------------------------- figure 2
fig, ax = plt.subplots(figsize=(3.4, 2.5))
for a in ALGOS:
    xs = sorted(nodes(lv, a) for lv in levels if solved(lv, a))
    ys = list(range(1, len(xs) + 1))
    ax.step(xs + [BUDGET], ys + [len(xs)], where="post", color=COLOR[a], linewidth=1.3, label=LABEL[a])
ax.set_xscale("log")
ax.set_xlim(100, BUDGET)
ax.set_xlabel("Nodes expanded (log)")
ax.set_ylabel("Levels solved")
ax.set_ylim(0, len(levels) + 1)
ax.grid(alpha=0.3, linewidth=0.4)
ax.legend(loc="upper left", frameon=False, fontsize=6.5)
fig.tight_layout()
fig.savefig(OUT + "fig_solved_vs_nodes.png", dpi=300)
plt.close(fig)

# ---------------------------------------------------------------- table: solved
common = [lv for lv in levels if all(solved(lv, a) for a in ALGOS)]
lines = [r"\begin{table}[t]", r"\centering", r"\caption{Levels solved within the 1M-node budget. "
         f"Node statistics use only the {len(common)} levels solved by all three algorithms.}}",
         r"\label{tab:solved}", r"\footnotesize", r"\begin{tabular}{lrrrr}", r"\toprule",
         r"Algorithm & Solved & Valid & Median nodes & Total nodes \\", r"\midrule"]
for a in ALGOS:
    ok = [lv for lv in levels if solved(lv, a)]
    valid = sum(1 for lv in ok if data[(lv, a)]["valid"] == "True")
    med = statistics.median(nodes(lv, a) for lv in common)
    tot = sum(nodes(lv, a) for lv in common)
    lines.append(f"{LABEL[a].replace('*', '*')} & {len(ok)}/{len(levels)} ({100 * len(ok) / len(levels):.0f}\\%) "
                 f"& {valid}/{len(ok)} & {med:,.0f} & {tot:,} \\\\".replace(",", "{,}"))
lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
open(OUT + "table_solved.tex", "w", encoding="utf-8").write("\n".join(lines) + "\n")

# ---------------------------------------------------------------- table: per level
def cell(lv, a):
    return f"{nodes(lv, a):,}" if solved(lv, a) else "$>$1M"

half = (len(levels) + 1) // 2
tex = [r"\begin{table*}[t]", r"\centering",
       r"\caption{Nodes expanded per level (``$>$1M'' = budget exhausted, level not solved).}",
       r"\label{tab:nodes}", r"\footnotesize", r"\begin{tabular}{rrrr@{\hspace{2em}}rrrr}", r"\toprule",
       r"Level & BFS & A* & A*+DD & Level & BFS & A* & A*+DD \\", r"\midrule"]
for i in range(half):
    left = levels[i]
    right = levels[i + half] if i + half < len(levels) else None
    l = f"{num(left)} & " + " & ".join(cell(left, a) for a in ALGOS)
    r_ = (f"{num(right)} & " + " & ".join(cell(right, a) for a in ALGOS)) if right else " & & & "
    tex.append((l + " & " + r_ + r" \\").replace(",", "{,}"))
tex += [r"\bottomrule", r"\end{tabular}", r"\end{table*}"]
open(OUT + "table_nodes.tex", "w", encoding="utf-8").write("\n".join(tex) + "\n")

md = ["| Level | BFS | A* | A*+DD |", "|---:|---:|---:|---:|"]
for lv in levels:
    md.append(f"| {num(lv)} | " + " | ".join(cell(lv, a).replace("$>$", ">") for a in ALGOS) + " |")
open(OUT + "table_nodes.md", "w", encoding="utf-8").write("\n".join(md) + "\n")


# ---------------------------------------------------------------- level info
from matplotlib.patches import Circle, Rectangle

from src.deadlock import compute_dead_squares
from src.moves import DIRS
from src.parser import load_file

level_objs = {lv_.name: lv_ for lv_ in load_file("levels/microban.xsb")}


def reachable_floor(L):
    """Floor cells the player could walk to, ignoring boxes."""
    seen, stack = {L.initial.player}, [L.initial.player]
    while stack:
        r, c = stack.pop()
        for dr, dc in DIRS.values():
            n = (r + dr, c + dc)
            if n not in seen and L.is_floor(n):
                seen.add(n)
                stack.append(n)
    return seen


info = {}
for lv in levels:
    L = level_objs[lv]
    reach = reachable_floor(L)
    info[lv] = (len(L.goals), len(reach), len(compute_dead_squares(L) & reach))

# ---------------------------------------------------------------- figure 3
def draw_level(ax, L, title):
    reach = reachable_floor(L)
    dead = compute_dead_squares(L) & reach
    for r in range(L.height):
        for c in range(L.width):
            pos = (r, c)
            if pos in L.walls:
                face = "#4d4d4d"
            elif pos in dead:
                face = "#f3b9a5"
            elif pos in reach:
                face = "#f2f2f2"
            else:
                continue
            ax.add_patch(Rectangle((c, r), 1, 1, facecolor=face, edgecolor="white", linewidth=0.8))
    for (r, c) in L.goals:
        ax.add_patch(Circle((c + 0.5, r + 0.5), 0.22, facecolor="none", edgecolor="#0072B2", linewidth=1.6))
    for (r, c) in L.initial.boxes:
        ax.add_patch(Rectangle((c + 0.14, r + 0.14), 0.72, 0.72, facecolor="#8b5a2b",
                               edgecolor="black", linewidth=0.6))
    pr, pc = L.initial.player
    ax.add_patch(Circle((pc + 0.5, pr + 0.5), 0.3, facecolor="black"))
    ax.text(pc + 0.5, pr + 0.52, "P", color="white", ha="center", va="center", fontsize=6, fontweight="bold")
    ax.set_xlim(0, L.width)
    ax.set_ylim(L.height, 0)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=7)


fig, axes = plt.subplots(1, 2, figsize=(7.16, 2.6))
for ax, n in zip(axes, (5, 115)):
    L = level_objs[f"microban_{n}"]
    g, f_, d_ = info[f"microban_{n}"]
    draw_level(ax, L, f"Microban level {n}: {g} boxes, {d_} of {f_} reachable cells dead")
handles = [Patch(facecolor="#4d4d4d", label="Wall"), Patch(facecolor="#f2f2f2", edgecolor="gray", label="Alive floor"),
           Patch(facecolor="#f3b9a5", label="Dead square"),
           Patch(facecolor="none", edgecolor="#0072B2", label="Goal"),
           Patch(facecolor="#8b5a2b", edgecolor="black", label="Box"),
           Patch(facecolor="black", label="Player")]
fig.legend(handles=handles, ncol=6, loc="lower center", frameon=False, fontsize=6.5)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(OUT + "fig_dead_squares.png", dpi=300)
plt.close(fig)

# ---------------------------------------------------------------- table: levels
def size_cells(lv):
    r = data[(lv, "astar_dd")]
    if r["solved"] == "True":
        return r["solution_moves"], r["solution_pushes"]
    return "--", "--"


tex = [r"\begin{table*}[t]", r"\centering",
       r"\caption{Level characteristics. Floor = cells the player can reach ignoring boxes; "
       r"Dead = dead squares among them; Moves/Pushes = optimal solution length "
       r"(``--'' = not solved by any algorithm).}",
       r"\label{tab:levels}", r"\footnotesize",
       r"\begin{tabular}{rrrrrr@{\hspace{2em}}rrrrrr}", r"\toprule",
       r"Level & Boxes & Floor & Dead & Moves & Pushes & Level & Boxes & Floor & Dead & Moves & Pushes \\", r"\midrule"]
for i in range(half):
    def cells(lv):
        g, f_, d_ = info[lv]
        m, p_ = size_cells(lv)
        return f"{num(lv)} & {g} & {f_} & {d_} & {m} & {p_}"
    left = levels[i]
    right = levels[i + half] if i + half < len(levels) else None
    tex.append(cells(left) + " & " + (cells(right) if right else " & & & & &") + r" \\")
tex += [r"\bottomrule", r"\end{tabular}", r"\end{table*}"]
open(OUT + "table_levels.tex", "w", encoding="utf-8").write("\n".join(tex) + "\n")


# ---------------------------------------------------------------- table: budget sensitivity
# Search is deterministic, so a run with a smaller budget M solves a level iff
# the full run solved it with at most M expanded nodes. No re-run is needed.
BUDGETS = [10_000, 100_000, 500_000, 1_000_000]
tex = [r"\begin{table}[t]", r"\centering",
       r"\caption{Levels solved (of " + str(len(levels)) + r") under smaller node budgets, "
       r"derived from the full runs.}",
       r"\label{tab:budget}", r"\footnotesize", r"\begin{tabular}{rrrr}", r"\toprule",
       r"Budget & BFS & A* & A*+DD \\", r"\midrule"]
for m in BUDGETS:
    counts = [sum(1 for lv in levels if solved(lv, a) and nodes(lv, a) <= m) for a in ALGOS]
    tex.append(f"{m:,} & " .replace(",", "{,}") + " & ".join(str(c) for c in counts) + r" \\")
tex += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
open(OUT + "table_budget.tex", "w", encoding="utf-8").write("\n".join(tex) + "\n")

print("Wrote figures and tables to", OUT)
print(f"Levels solved by all three: {len(common)}")