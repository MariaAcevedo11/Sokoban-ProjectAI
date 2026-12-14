# Sokoban Solver with Deadlock Detection

COMP 3710 – Artificial Intelligence, Thompson Rivers University (2026)
Authors: David Ogundiran, Don Harrison, María Acevedo

A Sokoban solver that compares three search algorithms on published levels
(Microban, by David W. Skinner):

| Name in code | Algorithm |
|---|---|
| `bfs` | Breadth-first search (uninformed baseline) |
| `astar` | A\* with Manhattan distance (optimal box-to-goal assignment) |
| `astar_dd` | A\* with the same heuristic plus dead-square pruning (proposed method) |

All three share the same state representation (player position + set of box
positions), the same move rules and the same node budget, so the only
difference between `astar` and `astar_dd` is the pruning.

## Requirements

- **Python 3.14.8** (the version used for the reported results; the code was
  also tested on Python 3.12). No minimum version is claimed.
- **Git** to clone the repository (or download it as a ZIP, see step 1).
- The solver, the benchmark and the tests use only the Python standard
  library. `matplotlib` is needed **only** for `makeReportAssets.py`.

## Step-by-step setup (clean machine)

### 1. Get the code

```
git clone https://github.com/MariaAcevedo11/Sokoban-ProjectAI.git
cd Sokoban-ProjectAI
```

Without Git: open the repository page on GitHub, choose **Code → Download
ZIP**, extract it, and open a terminal in the extracted folder.

All commands below are run from this folder (the repository root).

### 2. Check Python

```
python --version
```

It should print `Python 3.14.8` (or another 3.x version). On Windows, if
`python` is not found, use `py` instead of `python` in every command below.

### 3. Create and activate a virtual environment (recommended)

```
python -m venv .venv
```

Activate it:

- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- Windows Git Bash: `source .venv/Scripts/activate`
- macOS / Linux: `source .venv/bin/activate`

### 4. Install the dependency

```
pip install -r requirements.txt
```

This installs `matplotlib`, which is only needed in step 8 (figures). Steps 5
to 7 work without it.

### 5. Quick check (under one second)

```
python -m src.solve levels/microban.xsb --index 1 --algo astar_dd
```

Expected output:

```
Level: microban_1  Algorithm: astar_dd
Result: solved  Nodes expanded: 176  Time: 0.00s
Solution (33 moves, 8 pushes): dlUrrrdLullddrUluRuulDrddrruLdlUU
Valid: True
```

Options: `--index N` (level number, the `; N` in the `.xsb` file),
`--algo bfs|astar|astar_dd`, `--limit` (node budget, default 1,000,000),
`--timeout` (seconds, optional).

Solution notation: lowercase `u d l r` = walk, uppercase `U D L R` = walk and
push a box.

### 6. Run the unit tests (about 20 to 40 seconds)

```
python -m unittest discover -s tests -t .
```

Expected: `Ran 36 tests ... OK`.

### 7. Reproduce the experiment

The benchmark takes about 3 to 5 minutes:

```
python benchmark.py
python revalidator.py
python checkLengths.py
```

| Command | What it does | Expected result |
|---|---|---|
| `python benchmark.py` | Runs the 3 algorithms on 30 levels (every 5th Microban level: 5, 10, …, 150) with a 1,000,000-node budget. Writes `results/benchmark.csv` and `results/summary.txt`. | `astar_dd` solves 27/30, `astar` 24/30, `bfs` 23/30; hypothesis `SUPPORTED` |
| `python revalidator.py` | Re-checks every stored solution with an independent validator (`src/xsbValidator.py`) that shares no code with the solver. Writes `results/revalidation.txt`. | `74/74 solutions valid` |
| `python checkLengths.py` | Checks that all algorithms that solved a level found solutions of the same length. | `levels with different solution lengths: none` |

If the benchmark is interrupted, continue it with `python benchmark.py --resume`.
Use `python benchmark.py --help` for other options (`--levels`, `--algos`,
`--limit`, `--timeout`, `--out`).

**Reproducibility:** nodes expanded, solved/unsolved status and solutions are
deterministic and identical across runs. The `seconds` column depends on the
machine and varies between runs, so nodes expanded is the main metric.

### 8. Build the figures and tables (needs matplotlib)

```
python makeReportAssets.py
```

It reads `results/benchmark.csv` and `levels/microban.xsb` and writes the
report's figures (nodes per level, levels solved vs nodes, dead squares) and
tables (levels solved, nodes per level, level characteristics, smaller
budgets) to `results/`. Expected last line: `Levels solved by all three: 23`.

## Build the report (optional)

The report is `report/main.pdf`, written in LaTeX with the `IEEEtran` class.
It is not needed to run the experiment. To rebuild it, run step 8 first, then
compile `report/main.tex` with a LaTeX distribution (`latexmk -pdf main.tex`
from inside `report/`), or upload `main.tex` and the `results/` folder to
Overleaf.

## Results summary

| Algorithm | Levels solved (of 30) | Valid solutions |
|---|---|---|
| BFS | 23 (76.7%) | 23/23 |
| A\* (Manhattan) | 24 (80.0%) | 24/24 |
| A\* + deadlock | 27 (90.0%) | 27/27 |

On the 24 levels solved by both A\* variants, dead-square pruning reduced the
total nodes expanded by 86.4% (6,466,767 to 880,620) and never expanded more
nodes on any level. Full tables and figures are in `results/`.

## Repository structure

```
benchmark.py            runs the experiment, writes results/benchmark.csv
revalidator.py          independent re-validation of all stored solutions
checkLengths.py         checks that solution lengths agree across algorithms
makeReportAssets.py     builds report figures and tables from the CSV
requirements.txt        matplotlib (only for makeReportAssets.py)
src/
  state.py              Level and State definitions
  parser.py             XSB parser (single files and collections)
  moves.py              game rules: successors, goal test
  bfs.py                breadth-first search
  heuristic.py          Manhattan distance with optimal assignment (Hungarian)
  deadlock.py           dead squares by reverse search from the goals
  astar.py              A* (with and without dead-square pruning)
  result.py             common result type
  validator.py          validator used by the solver and benchmark
  xsbValidator.py       independent validator (own rule implementation)
  solve.py              command-line solver
levels/                 microban.xsb (155 levels) and SOURCE.md
tests/                  unit tests
results/                benchmark.csv, summary, validation, tables, figures
report/                 IEEE report: main.tex and main.pdf
```

## Method notes

- **State:** (player position, set of box positions). Walls and goals are fixed.
- **Actions and cost:** `U D L R`, cost 1 each; a move into a box pushes it if
  the square behind it is free.
- **Heuristic:** minimum-cost assignment of boxes to goals using Manhattan
  distance. It is admissible and consistent.
- **Dead squares:** computed once per level by reverse search ("pulling" boxes
  from every goal). The method is conservative: it can miss deadlocks but never
  marks a solvable square as dead.
- **Node budget:** a state is counted as expanded when it is removed from the
  frontier; a level counts as solved only if a valid solution is found within
  1,000,000 expanded nodes. A time cap (`--timeout`, default 300 s in the
  benchmark) exists as a safety net and was never reached.

## Limitations

- Only simple (dead-square) deadlocks are detected; freeze and corral
  deadlocks are not.
- The Manhattan heuristic ignores walls and push mechanics, so it is weak.
- Results cover 30 of the 155 Microban levels, which are small puzzles; they do
  not generalize to all of Sokoban.
- Pure Python limits the search scale.
- Levels 105, 145 and 150 were not solved by any algorithm within the budget.

## Level source

The levels are the Microban collection by David W. Skinner; see
`levels/SOURCE.md` for attribution.