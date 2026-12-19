"""
app.py
======
Phase 5 Interactive AI Maze Escape Application for "ESCAPE THE GRID".

Integrates every project layer cleanly without duplicating algorithms:
  - csp_engine.py  : Formal CSP maze generation & live search telemetry
  - maze_solver.py : Cached BFS shortest-path solver, timing & smart hint system
  - game_logic.py  : UI-independent 4-directional movement, reset & victory rules
  - styles.py      : Futuristic dark-navy gaming theme & responsive CSS Grid

Phase 5 AI Features:
  - AI SOLVE       : Solves the actual current maze via BFS and caches result
  - HINT           : Recommends ONLY the next optimal move (handles off-path)
  - WATCH AI SOLVE : Safe, non-blocking Streamlit step-by-step / auto playback
  - LIVE STATS     : Real CSP generation metrics + real BFS solver metrics
  - EXPLAINERS     : 8-step "HOW THE AI SOLVES THE MAZE" + Algorithm Comparison
"""

from __future__ import annotations

import time
from typing import Optional, Set

import streamlit as st

from csp_engine import CellType, get_ai_statistics
from game_logic import (
    DIFFICULTY_SIZES,
    Direction,
    GameState,
    GameStatus,
    check_victory,
    get_game_statistics,
    initialize_game,
    move_player,
    reset_game,
)
from maze_solver import (
    BFSResult,
    Coord,
    HintResult,
    get_bfs_statistics,
    get_next_hint,
    solve_maze,
    validate_maze,
)
from styles import STATUS_COLORS, get_base_css

DIFFICULTY_OPTIONS = list(DIFFICULTY_SIZES.keys())  # ["EASY", "MEDIUM", "HARD"]
WATCH_SPEED_DELAYS = {
    "Slow (0.6s)": 0.6,
    "Normal (0.3s)": 0.3,
    "Fast (0.12s)": 0.12,
}


# ----------------------------------------------------------------------
# BFS Caching & AI Overlay Helpers
# ----------------------------------------------------------------------


def _get_cached_bfs_solution(state: GameState) -> tuple[BFSResult, bool]:
    """
    Return the shortest BFS path from ``START`` to ``EXIT`` for the current
    maze, computing it once and caching it while ``maze_id`` stays unchanged.

    Returns ``(bfs_result, served_from_cache)``.
    """
    maze_id = st.session_state.get("maze_id", 0)
    cached_id = st.session_state.get("cached_bfs_maze_id")
    cached_res: Optional[BFSResult] = st.session_state.get("cached_bfs_result")

    if cached_res is not None and cached_id == maze_id:
        return cached_res, True

    bfs = solve_maze(state.grid, start=state.start_pos, exit=state.exit_pos)
    st.session_state["cached_bfs_result"] = bfs
    st.session_state["cached_bfs_maze_id"] = maze_id
    return bfs, False


def _stop_watch_ai() -> None:
    """Stop any active WATCH AI SOLVE playback cleanly."""
    st.session_state["ai_watch_active"] = False
    st.session_state["ai_watch_auto"] = False
    st.session_state["ai_watch_path"] = ()
    st.session_state["ai_watch_index"] = 0


def _clear_ai_overlays(invalidate_cache: bool = False) -> None:
    """Clear solution/hint overlays and playback; optionally invalidate BFS cache."""
    st.session_state["show_solution"] = False
    st.session_state["solution_result"] = None
    st.session_state["bfs_from_cache"] = False
    st.session_state["hint_result"] = None
    st.session_state["hint_bfs_result"] = None
    st.session_state["hint_coord"] = None
    st.session_state["hint_message"] = None
    st.session_state["remaining_cache"] = {}
    _stop_watch_ai()

    if invalidate_cache:
        st.session_state["cached_bfs_result"] = None
        st.session_state["cached_bfs_maze_id"] = None


# ----------------------------------------------------------------------
# Session-State Synchronization & Action Callbacks
# ----------------------------------------------------------------------


def _sync_session_state(state: GameState) -> None:
    """Mirror ``GameState`` fields into top-level ``st.session_state`` keys."""
    st.session_state["game_state"] = state
    st.session_state["maze"] = state.grid
    st.session_state["player_pos"] = state.player_pos
    st.session_state["start_pos"] = state.start_pos
    st.session_state["exit_pos"] = state.exit_pos
    st.session_state["moves"] = state.moves
    st.session_state["visited_cells"] = set(state.visited_cells)
    st.session_state["difficulty"] = state.difficulty
    st.session_state["game_status"] = state.status.value
    st.session_state["csp_result"] = state.csp_result
    st.session_state["feedback"] = state.last_message


def _start_new_game(difficulty: str, avoid_previous: bool = False) -> None:
    """Generate a fresh CSP maze, invalidate BFS cache, and enter PLAYING."""
    previous_maze = st.session_state.get("maze") if avoid_previous else None
    try:
        state = initialize_game(difficulty=difficulty, avoid_grid=previous_maze)
    except (ValueError, RuntimeError) as exc:
        st.session_state["error_message"] = str(exc)
        return

    st.session_state["maze_id"] = st.session_state.get("maze_id", 0) + 1
    st.session_state["error_message"] = None
    st.session_state["celebrated"] = False
    _clear_ai_overlays(invalidate_cache=True)
    _sync_session_state(state)


def _handle_start_game() -> None:
    """Callback for START GAME button."""
    _start_new_game(
        st.session_state.get("difficulty_selector", "EASY"),
        avoid_previous=False,
    )


def _handle_new_maze() -> None:
    """Callback for NEW MAZE button."""
    _start_new_game(
        st.session_state.get("difficulty_selector", "EASY"),
        avoid_previous=True,
    )


def _handle_difficulty_change() -> None:
    """Callback when switching EASY / MEDIUM / HARD."""
    selected = st.session_state.get("difficulty_selector", "EASY")
    st.session_state["difficulty"] = selected
    if st.session_state.get("game_state") is not None:
        _start_new_game(selected, avoid_previous=False)


def _handle_reset() -> None:
    """Reset the player back to START and clear solution/hint overlays."""
    state: Optional[GameState] = st.session_state.get("game_state")
    if state is not None and not isinstance(state, GameState):
        # Recover gracefully from any stale hot-reloaded session object
        state = None
        st.session_state["game_state"] = None
        _clear_ai_overlays(invalidate_cache=True)
    if state is None or not state.grid:
        st.session_state["error_message"] = "No active maze to reset. Click START GAME."
        return

    if reset_game(state):
        st.session_state["error_message"] = None
        st.session_state["celebrated"] = False
        # Keep the maze's cached BFS path valid (same maze!), only clear overlays
        _clear_ai_overlays(invalidate_cache=False)
        _sync_session_state(state)
    else:
        st.session_state["error_message"] = state.last_message


def _handle_move(direction: Direction) -> None:
    """Execute one validated 4-directional player move and refresh hints cleanly."""
    state: Optional[GameState] = st.session_state.get("game_state")
    if state is not None and not isinstance(state, GameState):
        # Recover gracefully from any stale hot-reloaded session object
        state = None
        st.session_state["game_state"] = None
        _clear_ai_overlays(invalidate_cache=True)
    if state is None or not state.grid:
        st.session_state["error_message"] = "No active maze found. Click START GAME."
        return

    _stop_watch_ai()
    st.session_state["error_message"] = None
    moved = move_player(state, direction)

    if moved:
        # Clear previous hint so a fresh hint always reflects the new position
        st.session_state["hint_result"] = None
        st.session_state["hint_coord"] = None
        st.session_state["hint_message"] = None

    _sync_session_state(state)
    if moved and check_victory(state):
        st.session_state["game_status"] = GameStatus.WON.value


def _handle_ai_solve() -> None:
    """
    Solve the actual current maze using BFS (cached per maze) and toggle the
    yellow shortest-path overlay without altering the original maze or player.
    """
    state: Optional[GameState] = st.session_state.get("game_state")
    if state is not None and not isinstance(state, GameState):
        # Recover gracefully from any stale hot-reloaded session object
        state = None
        st.session_state["game_state"] = None
        _clear_ai_overlays(invalidate_cache=True)
    if state is None or not state.grid:
        st.session_state["error_message"] = "Start a game first to run AI SOLVE."
        return

    if st.session_state.get("show_solution"):
        st.session_state["show_solution"] = False
        state.last_message = "AI solution overlay hidden."
        _sync_session_state(state)
        return

    bfs, from_cache = _get_cached_bfs_solution(state)
    st.session_state["solution_result"] = bfs
    st.session_state["bfs_from_cache"] = from_cache
    st.session_state["show_solution"] = bfs.found

    if bfs.found:
        cache_note = " (cached)" if from_cache else ""
        state.last_message = (
            f"BFS optimal route: {bfs.steps} steps | "
            f"{bfs.nodes_explored} explored, {bfs.visited_nodes or bfs.nodes_explored} visited"
            f"{cache_note}."
        )
    else:
        st.session_state["error_message"] = bfs.message
    _sync_session_state(state)


def _handle_hint() -> None:
    """
    Show ONLY the single next recommended move from the player's current
    position using ``maze_solver.get_next_hint()``.
    """
    state: Optional[GameState] = st.session_state.get("game_state")
    if state is not None and not isinstance(state, GameState):
        # Recover gracefully from any stale hot-reloaded session object
        state = None
        st.session_state["game_state"] = None
        _clear_ai_overlays(invalidate_cache=True)
    if state is None or not state.grid:
        st.session_state["error_message"] = "Start a game first to get a HINT."
        return

    if check_victory(state):
        state.last_message = "You already reached the EXIT!"
        _sync_session_state(state)
        return

    cached_bfs: Optional[BFSResult] = st.session_state.get("cached_bfs_result")
    cached_id = st.session_state.get("cached_bfs_maze_id")
    if cached_bfs is None or cached_id != st.session_state.get("maze_id"):
        cached_bfs, from_cache = _get_cached_bfs_solution(state)
        st.session_state["bfs_from_cache"] = from_cache

    cached_path = cached_bfs.path if (cached_bfs and cached_bfs.found) else None
    hint: HintResult = get_next_hint(
        state.grid,
        state.player_pos,
        state.exit_pos,
        cached_path=cached_path,
    )

    if not hint.found or hint.next_pos is None:
        st.session_state["error_message"] = hint.message
        return

    st.session_state["error_message"] = None
    st.session_state["hint_result"] = hint
    st.session_state["hint_coord"] = hint.next_pos
    st.session_state["hint_message"] = hint.message
    state.last_message = hint.message

    # Keep active AI SOLVE overlay unchanged; store recomputed hint BFS stats separately
    if hint.bfs_result is not None:
        st.session_state["hint_bfs_result"] = hint.bfs_result
        if not st.session_state.get("show_solution"):
            st.session_state["bfs_from_cache"] = False

    _sync_session_state(state)


def _advance_watch_step(state: GameState) -> bool:
    """Move the player exactly one step along ``ai_watch_path``."""
    path: tuple[Coord, ...] = st.session_state.get("ai_watch_path", ())
    idx: int = st.session_state.get("ai_watch_index", 0)

    if not path or idx + 1 >= len(path):
        _stop_watch_ai()
        return False

    next_pos = path[idx + 1]
    delta = (next_pos[0] - state.player_pos[0], next_pos[1] - state.player_pos[1])
    direction = next((d for d in Direction if d.value == delta), None)
    if direction is None or not move_player(state, direction):
        _stop_watch_ai()
        st.session_state["error_message"] = "WATCH AI SOLVE stopped: unexpected invalid step."
        return False

    st.session_state["ai_watch_index"] = idx + 1
    st.session_state["hint_result"] = None
    st.session_state["hint_bfs_result"] = None
    st.session_state["hint_coord"] = None
    st.session_state["hint_message"] = None

    total_steps = len(path) - 1
    if check_victory(state):
        state.last_message = (
            f"AI completed the maze in {idx + 1}/{total_steps} steps!"
        )
        _stop_watch_ai()
    else:
        state.last_message = (
            f"WATCH AI SOLVE: Step {idx + 1}/{total_steps} — "
            f"Moved {direction.name} to {next_pos}."
        )

    _sync_session_state(state)
    return True


def _handle_watch_ai_solve() -> None:
    """
    Start safe step-by-step AI playback using BFS on the current maze.
    If the game is already WON, resets to START on the same maze first so
    the user can watch the complete AI run.
    """
    state: Optional[GameState] = st.session_state.get("game_state")
    if state is not None and not isinstance(state, GameState):
        # Recover gracefully from any stale hot-reloaded session object
        state = None
        st.session_state["game_state"] = None
        _clear_ai_overlays(invalidate_cache=True)
    if state is None or not state.grid:
        st.session_state["error_message"] = "Start a game first to watch AI solve."
        return

    if check_victory(state):
        reset_game(state)
        st.session_state["celebrated"] = False

    # Use cached START->EXIT route if starting from START; else compute from current pos
    if state.player_pos == state.start_pos:
        bfs, from_cache = _get_cached_bfs_solution(state)
    else:
        bfs = solve_maze(state.grid, start=state.player_pos, exit=state.exit_pos)
        from_cache = False

    if not bfs.found or len(bfs.path) < 2:
        st.session_state["error_message"] = bfs.message or "No valid route for AI playback."
        return

    st.session_state["error_message"] = None
    st.session_state["solution_result"] = bfs
    st.session_state["bfs_from_cache"] = from_cache
    st.session_state["show_solution"] = True
    st.session_state["hint_result"] = None
    st.session_state["hint_bfs_result"] = None
    st.session_state["hint_coord"] = None
    st.session_state["hint_message"] = None
    st.session_state["ai_watch_path"] = bfs.path
    st.session_state["ai_watch_index"] = 0
    st.session_state["ai_watch_active"] = True
    st.session_state["ai_watch_auto"] = True
    state.last_message = (
        f"WATCH AI SOLVE started ({bfs.steps} steps to EXIT)."
    )
    _sync_session_state(state)


def _handle_watch_next_step() -> None:
    """Manual step-through button handler for WATCH AI SOLVE."""
    state: Optional[GameState] = st.session_state.get("game_state")
    if state is not None and not isinstance(state, GameState):
        # Recover gracefully from any stale hot-reloaded session object
        state = None
        st.session_state["game_state"] = None
        _clear_ai_overlays(invalidate_cache=True)
    if state is None or not state.grid:
        return
    st.session_state["ai_watch_auto"] = False
    _advance_watch_step(state)


def _handle_watch_toggle_auto() -> None:
    """Pause or resume automatic step-by-step AI playback."""
    st.session_state["ai_watch_auto"] = not st.session_state.get("ai_watch_auto", False)


def _handle_watch_stop() -> None:
    """Cancel playback while preserving the current maze and player position."""
    _stop_watch_ai()
    state: Optional[GameState] = st.session_state.get("game_state")
    if state is not None and not isinstance(state, GameState):
        # Recover gracefully from any stale hot-reloaded session object
        state = None
        st.session_state["game_state"] = None
        _clear_ai_overlays(invalidate_cache=True)
    if state is not None:
        state.last_message = "AI playback stopped."
        _sync_session_state(state)


def _ensure_session_initialized() -> None:
    """Initialize required session_state keys once, starting in IDLE."""
    defaults = {
        "difficulty": "EASY",
        "difficulty_selector": "EASY",
        "game_state": None,
        "maze": None,
        "maze_id": 0,
        "player_pos": None,
        "start_pos": None,
        "exit_pos": None,
        "moves": 0,
        "visited_cells": set(),
        "game_status": "IDLE",
        "csp_result": None,
        "feedback": "Select a difficulty and press START GAME to begin.",
        "error_message": None,
        "celebrated": False,
        "show_solution": False,
        "solution_result": None,
        "cached_bfs_result": None,
        "cached_bfs_maze_id": None,
        "bfs_from_cache": False,
        "hint_result": None,
        "hint_coord": None,
        "hint_message": None,
        "remaining_cache": {},
        "ai_watch_active": False,
        "ai_watch_auto": False,
        "ai_watch_path": (),
        "ai_watch_index": 0,
        "ai_watch_speed": "Normal (0.3s)",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# ----------------------------------------------------------------------
# HTML/CSS Component Renderers
# ----------------------------------------------------------------------


def _render_header_html(status: str) -> str:
    """Render the top futuristic header bar."""
    fg, bg = STATUS_COLORS.get(status, STATUS_COLORS["IDLE"])
    return f"""
    <div class="etg-header">
        <div class="etg-header-left">
            <div class="etg-badge-row">
                <span class="etg-ai-badge">◈ AI POWERED</span>
                <span class="etg-tech-pill">CSP + BACKTRACKING + BFS</span>
            </div>
            <h1 class="etg-title">ESCAPE THE GRID</h1>
            <p class="etg-subtitle">AN INTELLIGENT MAZE ESCAPE EXPERIENCE</p>
        </div>
        <div class="etg-status-pill" style="color:{fg};background:{bg};">
            <span class="etg-status-dot"></span>
            <span>STATUS: {status}</span>
        </div>
    </div>
    """


def _render_stat_cards_html(
    moves: int,
    difficulty: str,
    visited_count: int,
    solution_len: Optional[int],
    status: str,
) -> str:
    """Render the 5 dynamic game statistic cards."""
    sol_text = f"{solution_len}" if solution_len is not None else "—"
    status_cls = (
        "etg-stat-accent-green"
        if status == "WON"
        else ("etg-stat-accent-cyan" if status == "PLAYING" else "")
    )
    return f"""
    <div class="etg-stats-row">
        <div class="etg-stat-card">
            <div class="etg-stat-label">Total Moves</div>
            <div class="etg-stat-value etg-stat-accent-cyan">{moves}</div>
        </div>
        <div class="etg-stat-card">
            <div class="etg-stat-label">Difficulty</div>
            <div class="etg-stat-value">{difficulty}</div>
        </div>
        <div class="etg-stat-card">
            <div class="etg-stat-label">Visited Cells</div>
            <div class="etg-stat-value">{visited_count}</div>
        </div>
        <div class="etg-stat-card">
            <div class="etg-stat-label">Solution Length</div>
            <div class="etg-stat-value etg-stat-accent-yellow">{sol_text}</div>
        </div>
        <div class="etg-stat-card">
            <div class="etg-stat-label">Game Status</div>
            <div class="etg-stat-value {status_cls}">{status}</div>
        </div>
    </div>
    """


def _render_maze_html(
    state: GameState,
    solution_cells: Set[Coord],
    hint_coord: Optional[Coord],
) -> str:
    """Render the real CSP maze as a pixel-aligned responsive CSS Grid."""
    if state.cols <= 8:
        max_width, font_size = "440px", "14px"
    elif state.cols <= 12:
        max_width, font_size = "480px", "11px"
    else:
        max_width, font_size = "510px", "9px"

    cells_html: list[str] = []
    for r in range(state.rows):
        for c in range(state.cols):
            coord = (r, c)
            cell = state.grid[r][c]
            cls = "etg-cell-path"
            symbol = ""

            if coord == state.player_pos:
                cls = "etg-cell-player"
                symbol = "P"
            elif coord == state.exit_pos:
                cls = "etg-cell-exit"
                symbol = "E"
            elif coord == state.start_pos:
                cls = "etg-cell-start"
                symbol = "S"
            elif cell == CellType.WALL.value:
                cls = "etg-cell-wall"
            elif hint_coord is not None and coord == hint_coord:
                cls = "etg-cell-hint"
                symbol = "★"
            elif coord in solution_cells:
                cls = "etg-cell-solution"
                symbol = "•"
            elif coord in state.visited_cells:
                cls = "etg-cell-visited"
                symbol = "·"

            cells_html.append(
                f'<div class="etg-cell {cls}" style="font-size:{font_size};">{symbol}</div>'
            )

    grid_style = (
        f"grid-template-columns: repeat({state.cols}, minmax(0, 1fr)); "
        f"max-width: {max_width};"
    )
    return (
        f'<div class="etg-maze-frame">'
        f'<div class="etg-maze-grid" style="{grid_style}">'
        f'{"".join(cells_html)}'
        f"</div>"
        f"</div>"
    )


def _get_remaining_steps_cached(state: GameState) -> Optional[int]:
    """
    Compute remaining optimal steps to EXIT without unnecessary BFS reruns.
    """
    if check_victory(state):
        return 0

    cached_bfs: Optional[BFSResult] = st.session_state.get("cached_bfs_result")
    if (
        cached_bfs
        and cached_bfs.found
        and st.session_state.get("cached_bfs_maze_id") == st.session_state.get("maze_id")
        and state.player_pos in cached_bfs.path
    ):
        idx = cached_bfs.path.index(state.player_pos)
        return len(cached_bfs.path) - 1 - idx

    rem_cache: dict = st.session_state.setdefault("remaining_cache", {})
    key = (st.session_state.get("maze_id"), state.player_pos)
    if key in rem_cache:
        return rem_cache[key]

    bfs = solve_maze(state.grid, state.player_pos, state.exit_pos)
    steps = bfs.steps if bfs.found else None
    rem_cache[key] = steps
    return steps


def _render_progress_html(state: GameState) -> str:
    """Render live escape progress bar using cached remaining BFS distance."""
    if check_victory(state):
        pct = 100
        label = "EXIT REACHED (100%)"
    elif state.optimal_steps and state.optimal_steps > 0:
        rem_steps = _get_remaining_steps_cached(state)
        if rem_steps is not None:
            done = max(0, state.optimal_steps - rem_steps)
            pct = min(99, int((done / state.optimal_steps) * 100))
            label = f"{rem_steps} optimal steps remaining"
        else:
            pct = 0
            label = "Calculating distance..."
    else:
        pct = 0
        label = "In progress"

    return f"""
    <div class="etg-progress-wrap">
        <div class="etg-progress-meta">
            <span>ESCAPE PROGRESS</span>
            <span>{label}</span>
        </div>
        <div class="etg-progress-track">
            <div class="etg-progress-fill" style="width:{pct}%;"></div>
        </div>
    </div>
    """


def _render_victory_html(state: GameState) -> str:
    """Render the glowing victory card with real completion metrics."""
    opt = state.optimal_steps
    if opt and opt > 0 and state.moves > 0:
        efficiency = min(100, int((opt / state.moves) * 100))
        eff_chip = f'<span class="etg-v-chip">⚡ Efficiency: {efficiency}%</span>'
        opt_chip = f'<span class="etg-v-chip">🧠 BFS Optimal: {opt} moves</span>'
    else:
        eff_chip = ""
        opt_chip = ""

    return f"""
    <div class="etg-victory">
        <div class="etg-victory-title">🏆 ESCAPE SUCCESSFUL — GRID CLEARED</div>
        <p class="etg-victory-sub">
            You navigated the <strong>{state.difficulty}</strong> CSP-generated maze
            from <code>{state.start_pos}</code> to <code>{state.exit_pos}</code>.
            Movement is locked until you start a new game, reset, or watch AI replay.
        </p>
        <div class="etg-victory-metrics">
            <span class="etg-v-chip">🎯 Your Moves: {state.moves}</span>
            {opt_chip}
            {eff_chip}
            <span class="etg-v-chip">👣 Visited: {len(state.visited_cells)} cells</span>
        </div>
    </div>
    """


def _render_csp_and_bfs_dashboard_html(state: GameState) -> str:
    """Render both live CSP generation telemetry and BFS solver statistics."""
    if state.csp_result is None:
        return ""

    ai = get_ai_statistics(state.csp_result)
    gen_label = "SUCCESS" if ai["success"] else "FAILED"
    gen_color = "#00FF9C" if ai["success"] else "#FF3B5C"

    # Choose the active BFS result for statistics (hint recompute -> AI SOLVE -> cache -> validation)
    bfs_res: Optional[BFSResult] = st.session_state.get("solution_result")
    from_cache = bool(st.session_state.get("bfs_from_cache"))
    if bfs_res is None:
        bfs_res = st.session_state.get("hint_bfs_result")
        from_cache = False
    if bfs_res is None:
        bfs_res = st.session_state.get("cached_bfs_result")
        from_cache = bfs_res is not None
    if bfs_res is None and state.csp_result.validation:
        bfs_res = state.csp_result.validation.bfs_result
        from_cache = True

    bfs_stats = get_bfs_statistics(bfs_res, from_cache=from_cache)
    bfs_color = "#FFD166" if bfs_stats["found"] else "#FF3B5C"
    cache_label = "CACHED" if bfs_stats["from_cache"] else "FRESH RUN"

    return f"""
    <div class="etg-panel">
        <div class="etg-panel-title">🧠 LIVE CSP STATISTICS (MAZE GENERATION)</div>
        <div class="etg-ai-grid">
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Variables (X)</div>
                <div class="etg-ai-item-value">{ai['total_variables']}</div>
            </div>
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Domain Size (|D|)</div>
                <div class="etg-ai-item-value">{ai['domain_size']}</div>
            </div>
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Constraints (|C|)</div>
                <div class="etg-ai-item-value">{ai['num_constraints']}</div>
            </div>
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Backtracks</div>
                <div class="etg-ai-item-value">{ai['backtracks']}</div>
            </div>
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Violations</div>
                <div class="etg-ai-item-value">{ai['constraint_violations']}</div>
            </div>
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Forward Checks</div>
                <div class="etg-ai-item-value">{ai['forward_checks']}</div>
            </div>
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Generation Time</div>
                <div class="etg-ai-item-value">{ai['elapsed_ms']} ms</div>
            </div>
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Generation Status</div>
                <div class="etg-ai-item-value" style="color:{gen_color};">{gen_label}</div>
            </div>
        </div>
        <div class="etg-panel-title" style="margin-top:0.85rem;">🔍 LIVE BFS STATISTICS (MAZE SOLVING)</div>
        <div class="etg-ai-grid" style="margin-bottom:0;">
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Visited Nodes</div>
                <div class="etg-ai-item-value">{bfs_stats['visited_nodes']}</div>
            </div>
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Explored Nodes</div>
                <div class="etg-ai-item-value">{bfs_stats['nodes_explored']}</div>
            </div>
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Solution Length</div>
                <div class="etg-ai-item-value" style="color:#FFD166;">{bfs_stats['solution_path_length']}</div>
            </div>
            <div class="etg-ai-item">
                <div class="etg-ai-item-label">Solver Time</div>
                <div class="etg-ai-item-value">{bfs_stats['elapsed_ms']} ms</div>
            </div>
            <div class="etg-ai-item" style="grid-column: span 2;">
                <div class="etg-ai-item-label">Shortest Path Status</div>
                <div class="etg-ai-item-value" style="color:{bfs_color};font-size:0.86rem;">{bfs_stats['status']} · {cache_label}</div>
            </div>
        </div>
    </div>
    """


def _render_algorithm_comparison_html() -> str:
    """Render the panel clearly distinguishing maze generation vs maze solving."""
    return """
    <div class="etg-panel">
        <div class="etg-panel-title">⚖ ALGORITHM COMPARISON — GENERATION VS SOLVING</div>
        <div class="etg-compare-grid">
            <div class="etg-compare-card">
                <span class="etg-compare-tag etg-tag-gen">GENERATION</span>
                <strong>CSP</strong>
                <span>Models the grid as variables, finite domains, and rules to construct a guaranteed-valid maze configuration.</span>
            </div>
            <div class="etg-compare-card">
                <span class="etg-compare-tag etg-tag-gen">GENERATION</span>
                <strong>BACKTRACKING</strong>
                <span>Recursively tries cell assignments and reverses choices whenever a constraint or dead end is encountered.</span>
            </div>
            <div class="etg-compare-card">
                <span class="etg-compare-tag etg-tag-gen">GENERATION</span>
                <strong>FORWARD CHECKING</strong>
                <span>Prunes impossible values from unassigned neighbors immediately after each assignment to detect wipeouts early.</span>
            </div>
            <div class="etg-compare-card">
                <span class="etg-compare-tag etg-tag-solve">SOLVING</span>
                <strong>BFS</strong>
                <span>Runs independently on the completed maze using a FIFO queue to guarantee a shortest 4-directional escape route.</span>
            </div>
        </div>
    </div>
    """


def _render_how_ai_solves_html() -> str:
    """Render the exact 8-step academic walkthrough inside an expander."""
    steps = [
        ("1", "CSP defines maze cells as variables."),
        ("2", "Each variable receives a domain of possible values: WALL, PATH, START, EXIT."),
        ("3", "Constraints restrict invalid configurations (unique terminals, bounds, connectivity)."),
        ("4", "Backtracking searches for valid assignments and undoes invalid choices."),
        ("5", "Forward checking removes impossible future assignments before dead ends grow."),
        ("6", "The completed maze is independently validated via validate_maze()."),
        ("7", "BFS searches in 4 directions for a guaranteed shortest escape route."),
        ("8", "The solution is highlighted directly on the game grid without altering the maze."),
    ]
    items = "".join(
        f'<div class="etg-think-step">'
        f'<span class="etg-step-num">{n}</span>'
        f"<span>{text}</span>"
        f"</div>"
        for n, text in steps
    )
    return f'<div class="etg-think-grid">{items}</div>'


def _render_legend_html() -> str:
    """Render colored maze legend swatches for the sidebar."""
    items = [
        ("linear-gradient(135deg,#00FF9C,#05C47C)", "Start (S)"),
        ("linear-gradient(135deg,#FF3B5C,#E11D48)", "Exit (E)"),
        ("linear-gradient(135deg,#00E5FF,#0284C7)", "Player (P)"),
        ("#0A101D;border:1px solid #334155", "Wall"),
        ("#2C3F5B", "Path"),
        ("#1C3E61", "Visited (·)"),
        ("linear-gradient(135deg,#FFD166,#F59E0B)", "AI Path (•)"),
        ("linear-gradient(135deg,#FACC15,#00E5FF)", "Hint (★)"),
    ]
    rows = "".join(
        f'<div class="etg-legend-item">'
        f'<span class="etg-swatch" style="background:{bg};"></span>'
        f"<span>{label}</span>"
        f"</div>"
        for bg, label in items
    )
    return f'<div class="etg-legend">{rows}</div>'


def _inject_keyboard_listener() -> None:
    """
    Zero-dependency keyboard listener mapping Arrow Keys and WASD to real
    Streamlit directional buttons.
    """
    script_html = """
        <script>
        (function() {
            const parentWin = window.parent;
            if (!parentWin || parentWin.__etgKeyListenerAttached) return;
            parentWin.__etgKeyListenerAttached = true;

            const keyToLabel = {
                ArrowUp: "UP", w: "UP", W: "UP",
                ArrowDown: "DOWN", s: "DOWN", S: "DOWN",
                ArrowLeft: "LEFT", a: "LEFT", A: "LEFT",
                ArrowRight: "RIGHT", d: "RIGHT", D: "RIGHT"
            };

            parentWin.document.addEventListener("keydown", function(event) {
                if (event.repeat) return;
                const tag = (event.target && event.target.tagName) ? event.target.tagName.toLowerCase() : "";
                if (tag === "input" || tag === "textarea" || tag === "select") return;

                const dir = keyToLabel[event.key];
                if (!dir) return;
                if (event.key.startsWith("Arrow")) event.preventDefault();

                const buttons = Array.from(parentWin.document.querySelectorAll("button"));
                const targetBtn = buttons.find(function(btn) {
                    if (btn.disabled) return false;
                    const text = (btn.innerText || "").trim().toUpperCase();
                    return new RegExp("\\\\b" + dir + "\\\\b").test(text);
                });
                if (targetBtn) targetBtn.click();
            });
        })();
        </script>
    """
    if hasattr(st, "iframe"):
        st.iframe(script_html, height=1, width=1)
    else:
        import streamlit.components.v1 as components

        components.html(script_html, height=0, width=0)


# ----------------------------------------------------------------------
# Screen Views: IDLE, PLAYING, WON
# ----------------------------------------------------------------------


def _render_idle_screen() -> None:
    """Render the welcome screen shown before the player starts a game."""
    selected = st.session_state.get("difficulty_selector", "EASY")
    rows, cols = DIFFICULTY_SIZES[selected]
    st.markdown(
        f"""
        <div class="etg-hero">
            <span class="etg-ai-badge">READY TO DEPLOY — {selected} ({rows}×{cols})</span>
            <h2>ENTER THE AI-GENERATED LABYRINTH</h2>
            <p>
                Every maze is constructed on demand by a formal
                <strong>Constraint Satisfaction Problem (CSP)</strong> solver using
                recursive backtracking and forward checking, then independently verified
                by <strong>Breadth-First Search (BFS)</strong> for guaranteed solvability.
            </p>
            <div class="etg-feature-grid">
                <div class="etg-feature-card">
                    <strong>01 · CSP GENERATION</strong>
                    <span>Variables, finite domains, uniqueness rules, and forward checking build valid mazes across 8×8, 12×12, and 16×16 grids.</span>
                </div>
                <div class="etg-feature-card">
                    <strong>02 · SMART AI ASSISTANT</strong>
                    <span>Use <b>HINT</b> for the next move, <b>AI SOLVE</b> for the full optimal route, or <b>WATCH AI SOLVE</b> for live playback.</span>
                </div>
                <div class="etg-feature-card">
                    <strong>03 · DUAL CONTROLS</strong>
                    <span>Navigate smoothly with <b>Arrow Keys</b>, <b>W A S D</b>, or the responsive on-screen directional pad.</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, cta_col, _ = st.columns([1.4, 1.2, 1.4])
    with cta_col:
        st.button(
            "START GAME",
            key="hero_start_btn",
            type="primary",
            use_container_width=True,
            on_click=_handle_start_game,
        )

    st.markdown(_render_algorithm_comparison_html(), unsafe_allow_html=True)
    with st.expander("HOW THE AI SOLVES THE MAZE", expanded=False):
        st.markdown(_render_how_ai_solves_html(), unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(
        page_title="ESCAPE THE GRID — AI CSP Maze Game",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(get_base_css(), unsafe_allow_html=True)
    _ensure_session_initialized()
    _inject_keyboard_listener()

    state: Optional[GameState] = st.session_state.get("game_state")
    if state is not None and not isinstance(state, GameState):
        # Recover gracefully from any stale hot-reloaded session object
        state = None
        st.session_state["game_state"] = None
        _clear_ai_overlays(invalidate_cache=True)
    if state is not None and state.grid:
        current_status = (
            GameStatus.WON.value if check_victory(state) else GameStatus.PLAYING.value
        )
    else:
        current_status = "IDLE"

    st.session_state["game_status"] = current_status
    st.markdown(_render_header_html(current_status), unsafe_allow_html=True)

    if st.session_state.get("error_message"):
        st.error(st.session_state["error_message"])

    # Sidebar: Difficulty, core actions, instructions & legend
    with st.sidebar:
        st.markdown('<div class="etg-panel-title">⚙ MISSION SETUP</div>', unsafe_allow_html=True)
        st.selectbox(
            "Difficulty Level",
            options=DIFFICULTY_OPTIONS,
            format_func=lambda d: f"{d} ({DIFFICULTY_SIZES[d][0]}×{DIFFICULTY_SIZES[d][1]})",
            key="difficulty_selector",
            on_change=_handle_difficulty_change,
        )

        st.button(
            "START GAME",
            key="sidebar_start_btn",
            type="primary",
            use_container_width=True,
            on_click=_handle_start_game,
        )
        sb_c1, sb_c2 = st.columns(2)
        with sb_c1:
            st.button(
                "NEW MAZE",
                key="sidebar_new_btn",
                use_container_width=True,
                on_click=_handle_new_maze,
            )
        with sb_c2:
            st.button(
                "RESET GAME",
                key="sidebar_reset_btn",
                use_container_width=True,
                disabled=state is None,
                on_click=_handle_reset,
            )

        st.divider()
        st.markdown('<div class="etg-panel-title">🎮 INSTRUCTIONS</div>', unsafe_allow_html=True)
        st.markdown(
            """
            <div style="font-size:0.82rem;color:#CBD5E1;line-height:1.5;">
            • Reach <b style="color:#FF3B5C;">EXIT (E)</b> from <b style="color:#00FF9C;">START (S)</b>.<br>
            • Move 1 tile using <b>Arrow Keys</b>, <b>WASD</b>, or the D-pad.<br>
            • <b>HINT</b> highlights just the next optimal move.<br>
            • <b>AI SOLVE</b> displays the full BFS shortest path.<br>
            • <b>WATCH AI SOLVE</b> animates the escape step by step.
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.divider()
        st.markdown('<div class="etg-panel-title">🗺 MAZE LEGEND</div>', unsafe_allow_html=True)
        st.markdown(_render_legend_html(), unsafe_allow_html=True)

    # IDLE State
    if state is None or not state.grid:
        _render_idle_screen()
        return

    # Defensive runtime validation of active CSP maze
    validation = validate_maze(state.grid)
    if not validation.is_valid:
        st.error("Active maze failed validation: " + "; ".join(validation.errors))
        return

    # Pre-warm BFS cache once per maze so HINT / AI SOLVE / progress are instant
    _get_cached_bfs_solution(state)

    is_won = check_victory(state)
    gstats = get_game_statistics(state)

    # Victory Banner (WON State)
    if is_won:
        if not st.session_state.get("celebrated"):
            st.balloons()
            st.session_state["celebrated"] = True
        st.markdown(_render_victory_html(state), unsafe_allow_html=True)

    # Top Statistic Cards Row
    st.markdown(
        _render_stat_cards_html(
            moves=gstats["moves"],
            difficulty=gstats["difficulty"],
            visited_count=gstats["visited_cells"],
            solution_len=gstats["optimal_steps"],
            status=current_status,
        ),
        unsafe_allow_html=True,
    )

    # Active AI visualization overlays (never mutate state.grid!)
    solution_cells: Set[Coord] = set()
    if st.session_state.get("show_solution"):
        bfs_res: Optional[BFSResult] = st.session_state.get("solution_result")
        if bfs_res and bfs_res.found:
            solution_cells = set(bfs_res.path)
    hint_coord: Optional[Coord] = st.session_state.get("hint_coord")
    hint_result: Optional[HintResult] = st.session_state.get("hint_result")
    watch_active = bool(st.session_state.get("ai_watch_active"))

    # Main Workspace: Maze Grid (Left) + Command Console & D-pad (Right)
    board_col, control_col = st.columns([2.7, 2.1], gap="large")

    with board_col:
        st.markdown(
            _render_maze_html(state, solution_cells=solution_cells, hint_coord=hint_coord),
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="etg-feedback-bar">
                <span>📡 {state.last_message}</span>
                <span>GRID {state.rows}×{state.cols}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if hint_result is not None and hint_result.found:
            route_note = (
                "On optimal BFS path"
                if hint_result.on_cached_path
                else "Recomputed optimal route from current position"
            )
            st.markdown(
                f"""
                <div class="etg-hint-box">
                    <strong>★ AI HINT</strong> ({route_note})<br>
                    Current Position: <b>{hint_result.current_pos}</b> &nbsp;|&nbsp;
                    Recommended Move: <b>{hint_result.direction}</b> &nbsp;|&nbsp;
                    Next Position: <b>{hint_result.next_pos}</b>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown(_render_progress_html(state), unsafe_allow_html=True)

    with control_col:
        # Command Console
        st.markdown('<div class="etg-panel-title">🕹 COMMAND CONSOLE</div>', unsafe_allow_html=True)
        st.button(
            "START GAME",
            key="panel_start_btn",
            type="primary",
            use_container_width=True,
            on_click=_handle_start_game,
        )
        c1, c2 = st.columns(2)
        with c1:
            st.button(
                "NEW MAZE",
                key="panel_new_btn",
                use_container_width=True,
                on_click=_handle_new_maze,
            )
        with c2:
            st.button(
                "RESET",
                key="panel_reset_btn",
                use_container_width=True,
                on_click=_handle_reset,
            )

        ai_c1, ai_c2 = st.columns(2)
        with ai_c1:
            solve_label = (
                "HIDE SOLUTION" if st.session_state.get("show_solution") else "AI SOLVE"
            )
            st.button(
                solve_label,
                key="panel_solve_btn",
                use_container_width=True,
                on_click=_handle_ai_solve,
            )
        with ai_c2:
            st.button(
                "HINT",
                key="panel_hint_btn",
                use_container_width=True,
                disabled=is_won or watch_active,
                on_click=_handle_hint,
            )

        st.button(
            "WATCH AI SOLVE",
            key="panel_watch_btn",
            use_container_width=True,
            on_click=_handle_watch_ai_solve,
        )

        # Playback controls when WATCH AI SOLVE is active
        if watch_active:
            watch_path = st.session_state.get("ai_watch_path", ())
            watch_idx = st.session_state.get("ai_watch_index", 0)
            total_watch = max(0, len(watch_path) - 1)
            is_auto = bool(st.session_state.get("ai_watch_auto"))
            st.markdown(
                f"""
                <div class="etg-watch-box">
                    🤖 AI PLAYBACK: <b>Step {watch_idx} / {total_watch}</b>
                    &nbsp;|&nbsp; Mode: <b>{'AUTO' if is_auto else 'PAUSED'}</b>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.selectbox(
                "Playback Speed",
                options=list(WATCH_SPEED_DELAYS.keys()),
                key="ai_watch_speed",
                label_visibility="collapsed",
            )
            w1, w2, w3 = st.columns(3)
            with w1:
                st.button(
                    "⏸ PAUSE" if is_auto else "▶ AUTO",
                    key="watch_toggle_btn",
                    use_container_width=True,
                    on_click=_handle_watch_toggle_auto,
                )
            with w2:
                st.button(
                    "⏭ STEP",
                    key="watch_step_btn",
                    use_container_width=True,
                    on_click=_handle_watch_next_step,
                )
            with w3:
                st.button(
                    "⏹ STOP",
                    key="watch_stop_btn",
                    use_container_width=True,
                    on_click=_handle_watch_stop,
                )

        # Directional Pad
        st.markdown(
            '<div class="etg-panel-title" style="margin-top:0.85rem;">🎯 DIRECTIONAL PAD</div>',
            unsafe_allow_html=True,
        )
        move_disabled = is_won or watch_active
        _, up_col, _ = st.columns([1, 1, 1])
        with up_col:
            st.button(
                "▲ UP",
                key="dir_up_btn",
                use_container_width=True,
                disabled=move_disabled,
                on_click=_handle_move,
                args=(Direction.UP,),
            )
        left_col, down_col, right_col = st.columns([1, 1, 1])
        with left_col:
            st.button(
                "◀ LEFT",
                key="dir_left_btn",
                use_container_width=True,
                disabled=move_disabled,
                on_click=_handle_move,
                args=(Direction.LEFT,),
            )
        with down_col:
            st.button(
                "▼ DOWN",
                key="dir_down_btn",
                use_container_width=True,
                disabled=move_disabled,
                on_click=_handle_move,
                args=(Direction.DOWN,),
            )
        with right_col:
            st.button(
                "▶ RIGHT",
                key="dir_right_btn",
                use_container_width=True,
                disabled=move_disabled,
                on_click=_handle_move,
                args=(Direction.RIGHT,),
            )

        # Live Position Chips
        st.markdown(
            f"""
            <div class="etg-coord-row">
                <span class="etg-coord-chip">PLAYER: <b style="color:#00E5FF;">{gstats['player_pos']}</b></span>
                <span class="etg-coord-chip">START: <b style="color:#00FF9C;">{gstats['start_pos']}</b></span>
                <span class="etg-coord-chip">EXIT: <b style="color:#FF3B5C;">{gstats['exit_pos']}</b></span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Lower Panel: Live CSP + BFS Statistics & Algorithm Comparison
    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    stats_col, cmp_col = st.columns([1.3, 1.0], gap="large")
    with stats_col:
        st.markdown(_render_csp_and_bfs_dashboard_html(state), unsafe_allow_html=True)
    with cmp_col:
        st.markdown(_render_algorithm_comparison_html(), unsafe_allow_html=True)

    # Expandable 8-step Academic Walkthrough
    with st.expander("HOW THE AI SOLVES THE MAZE", expanded=False):
        st.markdown(_render_how_ai_solves_html(), unsafe_allow_html=True)

    # Safe bounded single-step auto-advance for WATCH AI SOLVE (no infinite loops!)
    if (
        st.session_state.get("ai_watch_active")
        and st.session_state.get("ai_watch_auto")
        and not check_victory(state)
    ):
        delay = WATCH_SPEED_DELAYS.get(
            st.session_state.get("ai_watch_speed", "Normal (0.3s)"), 0.3
        )
        time.sleep(delay)
        if _advance_watch_step(state):
            st.rerun()


if __name__ == "__main__":
    main()
