# ESCAPE THE GRID

**An AI-Based Maze Escape Game Using Constraint Satisfaction Problems (CSP)**

A college Advanced Artificial Intelligence project that generates valid, playable mazes using a formal **Constraint Satisfaction Problem** $\text{CSP} = (X, D, C)$ with **Backtracking Search** and **Forward Checking**, and solves them independently with **Breadth-First Search (BFS)** inside an interactive futuristic **Streamlit** dashboard.

---

## 1. Project Introduction

Traditional maze games often generate random grids and hope they are playable. **Escape the Grid** treats maze generation as a principled Artificial Intelligence problem: every cell in the grid is modeled as a CSP variable constrained by uniqueness, boundary, density, and reachability rules. Once generated, a separate BFS solver validates solvability, computes optimal shortest paths, powers single-step hints, and drives live step-by-step AI playback.

---

## 2. Problem Statement

Given an $R \times C$ grid (`8×8`, `12×12`, or `16×16`), construct a valid maze containing:
- Exactly one `START` cell and exactly one `EXIT` cell at distinct coordinates,
- Walls (`WALL`) and walkable corridors (`PATH`) satisfying density bounds, and
- At least one valid 4-directional route (`UP`, `DOWN`, `LEFT`, `RIGHT`) from `START` to `EXIT`,

while providing an interactive game UI where a human player can navigate manually, request single-step hints, inspect the shortest path, watch the AI solve the maze, and examine live telemetry from both algorithms.

---

## 3. Objectives

1. Formulate maze generation mathematically as $\text{CSP} = (X, D, C)$.
2. Implement genuine recursive **Backtracking Search** with **Minimum Remaining Values (MRV)** and **Forward Checking**.
3. Keep maze **generation** (CSP) strictly separated from maze **solving** (BFS).
4. Provide responsive gameplay with `EASY` (`8×8`), `MEDIUM` (`12×12`), and `HARD` (`16×16`) difficulty levels, directional pad + keyboard controls, victory tracking, and reset/regenerate options.
5. Collect and display **real** execution statistics (zero hardcoded or simulated metrics).
6. Deliver a modular, well-tested, beginner-friendly Python codebase suitable for academic demonstration.

---

## 4. Technologies Used

- **Python 3.13** (standard library for all AI & game logic: `collections.deque`, `dataclasses`, `enum`, `random`, `time`, `unittest`)
- **Streamlit** (`>=1.40.0`, tested on `1.68.0`) — interactive web dashboard & `st.session_state`
- **HTML & CSS** — futuristic dark-navy gaming theme and responsive CSS Grid maze renderer
- **CSP + Backtracking Search + Forward Checking + MRV** — constraint-based maze generation
- **Breadth-First Search (BFS)** — independent validation, shortest-path solving, hints, and AI playback

---

## 5. Explanation of CSP, Backtracking & Forward Checking

### Formal CSP Formulation

$$\text{CSP} = (X, D, C)$$

- **Variables ($X$):** Every coordinate $(r, c)$ where $0 \le r < R,\ 0 \le c < C$ (`64` for `8×8`, `144` for `12×12`, `256` for `16×16`).
- **Domains ($D$):** Each cell takes a value from `{"WALL", "PATH", "START", "EXIT"}` ($|D_x| = 4$).
- **Constraints ($C$):** $|X|$ unary domain constraints plus 7 global/structural constraints:
  1. Exactly one `START` cell.
  2. Exactly one `EXIT` cell.
  3. `START != EXIT`.
  4. Grid boundaries & 4-directional movement only.
  5. Global connectivity (valid route from `START` to `EXIT`).
  6. Minimum Manhattan separation between `START` and `EXIT`.
  7. Wall cardinality bounds (`min_walls <= walls <= max_walls`).

### Backtracking Search (`csp_engine.py`)

In `generate_maze(rows, cols)` (`use_backbone=True` by default):
1. **Stage 1 (Connected Backbone Path):** Selects valid `START` and `EXIT` cells and uses recursive backtracking with distance-guided randomized neighbor ordering and forward checking to carve a winding, self-avoiding 4-directional route.
2. **Stage 2 (Remaining Cells):** Locks `START`, `EXIT`, and backbone `PATH` cells, prunes `START`/`EXIT` from all remaining domains, and assigns the rest of the grid to `WALL` or `PATH` via recursive MRV backtracking while satisfying wall-count bounds.

Pure single-stage full-grid CSP backtracking is also supported via `use_backbone=False`.

### Forward Checking

Whenever a cell is assigned a value:
- Assigning `START` (or `EXIT`) immediately removes that value from every other unassigned variable's domain and prunes the companion terminal from cells closer than `min_distance`.
- Wall cardinality bounds prune `WALL` once `max_walls` is reached, and prune `PATH` when remaining non-terminal cells must become `WALL`.
- If any unassigned variable's domain becomes empty (**domain wipeout**), search immediately backtracks and restores the pruned values using an undo trail.

---

## 6. Explanation of Breadth-First Search (BFS)

Implemented independently in `maze_solver.py` (`solve_maze(maze, start, exit)`):
1. Enqueues `start` into a FIFO `deque`, marks it visited, and records `parent[start] = None`.
2. Repeatedly pops the front cell and inspects its 4 cardinal neighbors (`UP`, `DOWN`, `LEFT`, `RIGHT`), skipping bounds violations, `WALL` cells, invalid symbols, and visited cells.
3. On reaching `exit`, walks `parent` pointers backward to reconstruct the guaranteed **shortest path**.
4. Tracks real `visited_nodes` (discovered/enqueued), `nodes_explored` (expanded), `steps`, and `elapsed_ms`.

Results are cached per `maze_id` in `st.session_state` so `AI SOLVE`, `HINT`, and progress updates never perform redundant BFS calls while the maze stays unchanged.

---

## 7. Project Structure

```text
Escape_The_Grid/
├── app.py                              # Streamlit dashboard, controls, caching & AI playback
├── csp_engine.py                       # Formal CSP model, backtracking, forward checking & telemetry
├── maze_solver.py                      # Independent BFS solver, validator, timing & hint helper
├── game_logic.py                       # UI-independent movement, reset, difficulty & victory rules
├── styles.py                           # Dark-navy neon CSS theme & responsive CSS Grid styles
├── requirements.txt                    # Minimal dependency list (streamlit>=1.40.0)
├── tests/
│   ├── test_ai_engine.py               # 12 CSP, backtracking, forward checking & BFS tests
│   ├── test_game_logic.py              # 13 gameplay, collision, reset & error-handling tests
│   └── test_phase5_ai_integration.py   # 8 AI Solve, Hint, Watch AI & edge-case tests
└── README.md                           # Final project documentation
```

---

## 8. Installation Instructions

```bash
cd "Escape_The_Grid"
pip install -r requirements.txt
```

No extra AI or UI libraries are required beyond `streamlit`.

---

## 9. How to Run the Application

From inside the `Escape_The_Grid` folder:

```bash
streamlit run app.py
```

Or from anywhere using the full path:

```bash
streamlit run "C:\Users\Subhadip Biswas\OneDrive\Desktop\Escape_Maze\Escape_The_Grid\app.py"
```

Open the local URL printed by Streamlit (typically `http://localhost:8501`).

---

## 10. How to Play the Game

1. Select a difficulty in the sidebar: **EASY (`8×8`)**, **MEDIUM (`12×12`)**, or **HARD (`16×16`)**.
2. Click **START GAME** (in the welcome card, sidebar, or Command Console).
3. Move the cyan player tile (**P**) from **START (S)** to **EXIT (E)** using:
   - On-screen D-pad buttons (**▲ UP**, **◀ LEFT**, **▼ DOWN**, **▶ RIGHT**), or
   - Keyboard **Arrow Keys** / **W A S D**.
4. Use optional AI features at any time:
   - **HINT** — Highlights only the single next optimal step (`★`) and displays `Current Position`, `Recommended Move`, and `Next Position` (recomputes cleanly if you step off the optimal route).
   - **AI SOLVE / HIDE SOLUTION** — Toggles the full shortest BFS path in yellow (`•`) without modifying the maze or player position.
   - **WATCH AI SOLVE** — Animates the player step by step along the shortest path with **AUTO / PAUSE**, **STEP**, **STOP**, and speed controls.
5. Click **RESET** / **RESET GAME** to retry the same maze from `START`, or **NEW MAZE** to generate a brand-new CSP maze.

---

## 11. Testing Results

Run the automated test suite:

```bash
python -m unittest discover -s tests -v
```

- **Syntax check (`py_compile`):** Passed for all 8 Python files (`app.py`, `csp_engine.py`, `maze_solver.py`, `game_logic.py`, `styles.py`, and all 3 test modules).
- **Automated unit & integration tests:** **33 / 33 PASSED** (`test_ai_engine.py`, `test_game_logic.py`, `test_phase5_ai_integration.py`).
- **End-to-end Streamlit `AppTest` verification:** **12 / 12 flows (A–L) PASSED** covering sidebar/hero/panel `START GAME`, blocked boundary/wall moves, valid D-pad movement, off-path `HINT` recomputation, `AI SOLVE` / `HIDE SOLUTION` toggle, `RESET GAME`, `NEW MAZE`, `MEDIUM (12×12)`, `HARD (16×16)`, `WATCH AI SOLVE` completion & replay from `WON`, live CSP telemetry match, and full manual D-pad victory.
- **Note on real-browser manual testing:** Earlier Phase 4 live browser verification confirmed `8×8` and `16×16` rendering, zero console errors, `HINT`, `AI SOLVE`, movement, and layout alignment at `1440×900`. Re-verify `WATCH AI SOLVE` animation pacing and keyboard Arrow/WASD focus interactively in your local browser after running `streamlit run app.py`.

---

## 12. Deployment (Streamlit Community Cloud)

This project is ready for free hosting on **Streamlit Community Cloud**:

1. Push the **contents of `Escape_The_Grid/`** to a GitHub repository named `Escape-the-Grid` (so `app.py` and `requirements.txt` are at the repository root).
2. Open [https://share.streamlit.io/](https://share.streamlit.io/) and sign in with GitHub.
3. Click **Create app** / **New app**, select `Escape-the-Grid`, branch `main`, and main file path `app.py`.
4. Click **Deploy** and wait for Streamlit Cloud to install `requirements.txt` and launch the app.

The included `.streamlit/config.toml` applies the dark-navy theme automatically on startup (no secrets or API keys required).

---

## 13. Limitations & Future Improvements

- **Maze corridor style:** The CSP enforces valid connectivity and wall density, not classic single-tile-wide corridors, so some grids include small open `2×2` rooms. Adding a local no-`2×2`-open-block constraint would produce tighter labyrinth patterns.
- **Backtrack counts in backbone mode:** Because distance-guided ordering and forward checking prune dead ends proactively, typical `8×8`–`16×16` backbone generations finish with `0` backtracks (`use_backbone=False` or tighter constraints produce nonzero backtracks).
- **Intermediate viewport widths:** Desktop (`1440 px`) and mobile (`< 720 px`) layouts are crisp, while narrow split-screen widths (~`760–900 px`) can tighten Streamlit's side-by-side columns.
- **Minor Streamlit chrome:** Streamlit's default top header bar (`stHeader`) shows a faint charcoal seam above the navy canvas.
- **Future improvements:** Add A* / DFS vs. BFS solver comparison mode, step-by-step visualization of BFS queue exploration, persistent leaderboard / timer, and audio feedback cues.
