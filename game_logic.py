"""
game_logic.py
=============
UI-independent gameplay mechanics and game-state management for
"ESCAPE THE GRID".

Responsibilities:
  - Difficulty presets mapping EASY/MEDIUM/HARD to 8x8, 12x12, 16x16 grids.
  - Game initialization backed directly by Phase 2's CSP engine.
  - Safe 4-directional player movement with boundary, wall, and error checks.
  - Move counter, visited-cells tracking, reset, victory detection, and stats.

Keeping this module completely independent of Streamlit makes it straightforward
to test and guarantees consistent behavior between keyboard and button inputs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple, Union

from csp_engine import CellType, MazeCSPResult, generate_maze
from maze_solver import Coord, solve_maze, validate_maze

# Difficulty presets explicitly requested for Phase 3
DIFFICULTY_SIZES: Dict[str, Tuple[int, int]] = {
    "EASY": (8, 8),
    "MEDIUM": (12, 12),
    "HARD": (16, 16),
}


class Direction(Enum):
    """Allowed 4-directional player movements mapped to (d_row, d_col)."""

    UP = (-1, 0)
    DOWN = (1, 0)
    LEFT = (0, -1)
    RIGHT = (0, 1)


class GameStatus(str, Enum):
    """Lifecycle states of a game session."""

    PLAYING = "PLAYING"
    WON = "WON"


@dataclass
class GameState:
    """Complete mutable state for a single maze escape game session."""

    grid: Tuple[Tuple[str, ...], ...]
    start_pos: Coord
    exit_pos: Coord
    player_pos: Coord
    difficulty: str = "EASY"
    moves: int = 0
    visited_cells: Set[Coord] = field(default_factory=set)
    path_history: List[Coord] = field(default_factory=list)
    status: GameStatus = GameStatus.PLAYING
    last_message: str = "Game started. Reach the EXIT!"
    optimal_steps: Optional[int] = None
    csp_result: Optional[MazeCSPResult] = None

    @property
    def rows(self) -> int:
        return len(self.grid)

    @property
    def cols(self) -> int:
        return len(self.grid[0]) if self.grid else 0


def _normalize_difficulty(difficulty: str) -> str:
    """Validate and normalize difficulty key to EASY, MEDIUM, or HARD."""
    if not isinstance(difficulty, str):
        raise ValueError(
            f"Invalid difficulty {difficulty!r}. Choose from {list(DIFFICULTY_SIZES)}."
        )
    key = difficulty.strip().upper()
    if key not in DIFFICULTY_SIZES:
        raise ValueError(
            f"Unsupported difficulty {difficulty!r}. Choose from {list(DIFFICULTY_SIZES)}."
        )
    return key


def _normalize_direction(direction: Union[Direction, str]) -> Optional[Direction]:
    """Convert a Direction enum or string ('UP', 'DOWN', 'LEFT', 'RIGHT') safely."""
    if isinstance(direction, Direction):
        return direction
    if isinstance(direction, str):
        key = direction.strip().upper()
        try:
            return Direction[key]
        except KeyError:
            return None
    return None


def _is_valid_coord(coord: Optional[Coord], rows: int, cols: int) -> bool:
    """Return True if coord is a valid in-bounds (row, col) integer tuple."""
    if coord is None or len(coord) != 2:
        return False
    r, c = coord
    return isinstance(r, int) and isinstance(c, int) and 0 <= r < rows and 0 <= c < cols


def create_game_state(
    grid: Sequence[Sequence[str]],
    start_pos: Coord,
    exit_pos: Coord,
    difficulty: str = "EASY",
    optimal_steps: Optional[int] = None,
    csp_result: Optional[MazeCSPResult] = None,
) -> GameState:
    """
    Build a validated ``GameState`` from an existing grid, START, and EXIT.

    Raises ValueError if the maze is missing, malformed, or lacks valid
    START/EXIT coordinates.
    """
    if not grid or not grid[0]:
        raise ValueError("Cannot create game state: maze grid is empty.")

    validation = validate_maze(grid)
    if not validation.is_valid:
        raise ValueError(
            "Cannot create game state from invalid maze: " + "; ".join(validation.errors)
        )

    rows = len(grid)
    cols = len(grid[0])

    if not _is_valid_coord(start_pos, rows, cols):
        raise ValueError(f"Invalid START coordinate: {start_pos}.")
    if not _is_valid_coord(exit_pos, rows, cols):
        raise ValueError(f"Invalid EXIT coordinate: {exit_pos}.")
    if start_pos == exit_pos:
        raise ValueError("START and EXIT coordinates must be different.")
    if grid[start_pos[0]][start_pos[1]] != CellType.START.value:
        raise ValueError(f"Cell at start_pos {start_pos} is not START.")
    if grid[exit_pos[0]][exit_pos[1]] != CellType.EXIT.value:
        raise ValueError(f"Cell at exit_pos {exit_pos} is not EXIT.")

    if optimal_steps is None and validation.bfs_result is not None:
        optimal_steps = validation.bfs_result.steps

    diff_key = difficulty.strip().upper() if isinstance(difficulty, str) else "CUSTOM"
    immutable_grid = tuple(tuple(row) for row in grid)
    return GameState(
        grid=immutable_grid,
        start_pos=start_pos,
        exit_pos=exit_pos,
        player_pos=start_pos,
        difficulty=diff_key,
        moves=0,
        visited_cells={start_pos},
        path_history=[start_pos],
        status=GameStatus.PLAYING,
        last_message="Game started. Reach the EXIT!",
        optimal_steps=optimal_steps,
        csp_result=csp_result,
    )


def initialize_game(
    difficulty: str = "EASY",
    seed: Optional[int] = None,
    avoid_grid: Optional[Sequence[Sequence[str]]] = None,
) -> GameState:
    """
    Generate a fresh maze using the Phase 2 CSP engine and return a new
    ``GameState`` with the player placed at START and status set to PLAYING.

    Parameters
    ----------
    difficulty : "EASY" (8x8), "MEDIUM" (12x12), or "HARD" (16x16)
    seed : optional RNG seed for reproducible games/tests
    avoid_grid : optional previous grid; when seed is None, retries once/twice
                 if the generated grid happens to match ``avoid_grid``.
    """
    diff_key = _normalize_difficulty(difficulty)
    rows, cols = DIFFICULTY_SIZES[diff_key]
    prev_sig = (
        tuple(tuple(row) for row in avoid_grid) if avoid_grid is not None else None
    )

    result: Optional[MazeCSPResult] = None
    max_attempts = 1 if seed is not None else 3
    for _ in range(max_attempts):
        candidate = generate_maze(
            rows=rows,
            cols=cols,
            difficulty=diff_key.lower(),
            seed=seed,
        )
        if not candidate.success:
            raise RuntimeError(f"CSP maze generation failed: {candidate.message}")
        result = candidate
        if prev_sig is None or tuple(tuple(r) for r in candidate.grid) != prev_sig:
            break

    if result is None or not result.grid:
        raise RuntimeError("CSP maze generation did not return a maze grid.")
    if result.start_pos is None or result.exit_pos is None:
        raise RuntimeError("Generated maze is missing START or EXIT coordinates.")

    bfs = (
        result.validation.bfs_result
        if (result.validation and result.validation.bfs_result)
        else solve_maze(result.grid, result.start_pos, result.exit_pos)
    )
    optimal_steps = bfs.steps if bfs.found else None

    return create_game_state(
        grid=result.grid,
        start_pos=result.start_pos,
        exit_pos=result.exit_pos,
        difficulty=diff_key,
        optimal_steps=optimal_steps,
        csp_result=result,
    )


def get_valid_moves(state: Optional[GameState]) -> List[Direction]:
    """Return every cardinal direction the player can legally move into."""
    if state is None or not state.grid or state.status == GameStatus.WON:
        return []
    if not _is_valid_coord(state.player_pos, state.rows, state.cols):
        return []

    r, c = state.player_pos
    valid: List[Direction] = []
    for direction in Direction:
        d_row, d_col = direction.value
        nr, nc = r + d_row, c + d_col
        if 0 <= nr < state.rows and 0 <= nc < state.cols:
            if state.grid[nr][nc] != CellType.WALL.value:
                valid.append(direction)
    return valid


def check_victory(state: Optional[GameState]) -> bool:
    """
    Check whether the player has reached the EXIT cell.

    If ``player_pos == exit_pos``, ensures ``state.status`` is updated to ``WON``.
    """
    if state is None or not state.grid:
        return False
    if state.status == GameStatus.WON:
        return True
    if state.player_pos == state.exit_pos:
        state.status = GameStatus.WON
        state.last_message = f"Victory! Escaped in {state.moves} moves."
        return True
    return False


def move_player(
    state: Optional[GameState],
    direction: Union[Direction, str],
) -> bool:
    """
    Attempt to move the player exactly one cell in ``direction``.

    Returns True on a valid move and False on any invalid move (missing maze,
    invalid coordinates, invalid direction, wall collision, out-of-bounds move,
    or game already won). Invalid moves never modify position or move counter.
    """
    if state is None or not state.grid:
        return False

    if state.status == GameStatus.WON:
        state.last_message = "You already won! Start a new game or press RESET."
        return False

    dir_enum = _normalize_direction(direction)
    if dir_enum is None:
        state.last_message = f"Invalid direction: {direction!r}. Use UP, DOWN, LEFT, or RIGHT."
        return False

    if not _is_valid_coord(state.player_pos, state.rows, state.cols):
        state.last_message = f"Invalid player position: {state.player_pos}."
        return False
    if not _is_valid_coord(state.exit_pos, state.rows, state.cols):
        state.last_message = f"Invalid EXIT position: {state.exit_pos}."
        return False

    d_row, d_col = dir_enum.value
    r, c = state.player_pos
    nr, nc = r + d_row, c + d_col

    if not (0 <= nr < state.rows and 0 <= nc < state.cols):
        state.last_message = f"Blocked: cannot leave maze boundary moving {dir_enum.name}."
        return False

    if state.grid[nr][nc] == CellType.WALL.value:
        state.last_message = f"Blocked: wall ahead moving {dir_enum.name}."
        return False

    # Valid move: update position, counter, visited set, and path history
    state.player_pos = (nr, nc)
    state.moves += 1
    state.visited_cells.add((nr, nc))
    state.path_history.append((nr, nc))

    if check_victory(state):
        return True

    state.last_message = f"Moved {dir_enum.name} to {(nr, nc)}."
    return True


def reset_game(state: Optional[GameState]) -> bool:
    """
    Reset the player to the original START position, clear the move counter and
    visited history, and restore game status to PLAYING on the same maze.
    """
    if state is None or not state.grid:
        return False
    if not _is_valid_coord(state.start_pos, state.rows, state.cols):
        state.last_message = f"Cannot reset: invalid START position {state.start_pos}."
        return False

    state.player_pos = state.start_pos
    state.moves = 0
    state.visited_cells = {state.start_pos}
    state.path_history = [state.start_pos]
    state.status = GameStatus.PLAYING
    state.last_message = "Game reset to START."
    return True


def get_game_statistics(state: Optional[GameState]) -> Dict[str, Any]:
    """
    Return a dictionary of live player/game statistics suitable for Streamlit.
    """
    if state is None:
        return {
            "difficulty": "N/A",
            "moves": 0,
            "player_pos": None,
            "start_pos": None,
            "exit_pos": None,
            "status": "NO_GAME",
            "visited_cells": 0,
            "optimal_steps": None,
            "last_message": "No active game.",
        }

    return {
        "difficulty": state.difficulty,
        "moves": state.moves,
        "player_pos": state.player_pos,
        "start_pos": state.start_pos,
        "exit_pos": state.exit_pos,
        "status": state.status.value,
        "visited_cells": len(state.visited_cells),
        "optimal_steps": state.optimal_steps,
        "last_message": state.last_message,
    }
