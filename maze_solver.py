"""
maze_solver.py
==============
Breadth-First Search (BFS) maze solver, reachability helper, and standalone
maze validator for "ESCAPE THE GRID".

Architectural Separation
------------------------
This module is strictly separated from csp_engine.py:
  - csp_engine.py GENERATES valid mazes using CSP = (X, D, C), backtracking
    search, and forward checking.
  - maze_solver.py SOLVES completed mazes using Breadth-First Search (BFS)
    and independently validates maze integrity.

This module has zero UI or CSP dependencies.

Why BFS Guarantees the Shortest Path
------------------------------------
In an unweighted 2D grid where every move (UP, DOWN, LEFT, RIGHT) has cost 1,
BFS explores cells in increasing order of distance from START using a FIFO queue.
  - Completeness: Guaranteed to find a route if one exists.
  - Optimality: The first time BFS reaches EXIT, the reconstructed path has
    the minimum possible number of steps.
  - Complexity: Time O(V + E) = O(rows * cols), Space O(rows * cols).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import time
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

# Type aliases for beginner readability
Coord = Tuple[int, int]
Grid = Sequence[Sequence[str]]

# Four allowed cardinal directions: UP, DOWN, LEFT, RIGHT (no diagonals)
DIRECTIONS: Tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))

# Cell value constants matching CellType in csp_engine.py
WALL = "WALL"
PATH = "PATH"
START = "START"
EXIT = "EXIT"
VALID_CELL_VALUES = frozenset({WALL, PATH, START, EXIT})


@dataclass(frozen=True)
class BFSResult:
    """Stores the full outcome and diagnostic trace of a BFS solve."""

    found: bool
    path: Tuple[Coord, ...]
    visited_order: Tuple[Coord, ...]
    nodes_explored: int
    message: str = ""
    visited_nodes: int = 0
    elapsed_ms: float = 0.0

    @property
    def steps(self) -> int:
        """Number of moves from START to EXIT, or 0 if no path exists."""
        return max(0, len(self.path) - 1)

    @property
    def path_length(self) -> int:
        """Alias for ``steps`` kept for compatibility with Phase 1 code."""
        return self.steps


@dataclass(frozen=True)
class HintResult:
    """Single-step directional hint returned by ``get_next_hint()``."""

    found: bool
    current_pos: Coord
    next_pos: Optional[Coord]
    direction: Optional[str]
    remaining_steps: int
    on_cached_path: bool
    message: str = ""
    bfs_result: Optional[BFSResult] = None


@dataclass
class MazeValidationResult:
    """Detailed validation report returned by validate_maze(maze)."""

    is_valid: bool
    errors: List[str] = field(default_factory=list)
    rows: int = 0
    cols: int = 0
    start_pos: Optional[Coord] = None
    exit_pos: Optional[Coord] = None
    wall_count: int = 0
    path_count: int = 0
    open_count: int = 0
    bfs_result: Optional[BFSResult] = None


def get_cardinal_neighbors(row: int, col: int, rows: int, cols: int) -> list[Coord]:
    """Return all in-bounds 4-directional neighbors of (row, col)."""
    neighbors: list[Coord] = []
    for d_row, d_col in DIRECTIONS:
        n_row, n_col = row + d_row, col + d_col
        if 0 <= n_row < rows and 0 <= n_col < cols:
            neighbors.append((n_row, n_col))
    return neighbors


def get_reachable_cells(
    rows: int,
    cols: int,
    origin: Coord,
    assignment: Mapping[Coord, str],
    allow_unassigned: bool = True,
) -> set[Coord]:
    """
    Return every cell reachable from ``origin`` via 4-directional moves.

    Used by csp_engine.py for reachability-based forward checking:
      - When ``allow_unassigned=True``, cells not yet assigned are treated as
        potentially walkable so partial assignments are only pruned when
        connectivity is already mathematically impossible.
      - When ``allow_unassigned=False``, only explicitly assigned non-WALL
        cells are walkable.
    """
    if not (0 <= origin[0] < rows and 0 <= origin[1] < cols):
        return set()
    if assignment.get(origin) == WALL:
        return set()

    queue: deque[Coord] = deque([origin])
    visited: set[Coord] = {origin}

    while queue:
        r, c = queue.popleft()
        for neighbor in get_cardinal_neighbors(r, c, rows, cols):
            if neighbor in visited:
                continue

            value = assignment.get(neighbor)
            if value == WALL:
                continue
            if value is None and not allow_unassigned:
                continue

            visited.add(neighbor)
            queue.append(neighbor)

    return visited


def has_reachable_path(
    rows: int,
    cols: int,
    start: Coord,
    goal: Coord,
    assignment: Mapping[Coord, str],
    allow_unassigned: bool = True,
) -> bool:
    """Return True if a 4-directional path can connect ``start`` and ``goal``."""
    if start == goal:
        return False
    if assignment.get(start) == WALL or assignment.get(goal) == WALL:
        return False

    return goal in get_reachable_cells(
        rows,
        cols,
        start,
        assignment,
        allow_unassigned=allow_unassigned,
    )


def solve_maze(
    maze: Grid,
    start: Optional[Coord] = None,
    exit: Optional[Coord] = None,
) -> BFSResult:
    """
    Solve a completed maze using Breadth-First Search (BFS).

    Parameters
    ----------
    maze : 2D grid of cell strings ("WALL", "PATH", "START", "EXIT")
    start : optional (row, col) start coordinate. Auto-located if omitted.
    exit : optional (row, col) exit coordinate. Auto-located if omitted.

    Returns
    -------
    BFSResult containing:
      - found: whether a valid 4-directional route exists
      - path: tuple of (row, col) coordinates from start to exit
      - steps: number of moves (edges) in the shortest path
      - visited_order: order in which BFS expanded cells
      - nodes_explored: total cells popped and inspected
      - message: human-readable status message
    """
    if not maze or not maze[0]:
        return BFSResult(
            found=False,
            path=(),
            visited_order=(),
            nodes_explored=0,
            message="Maze is empty.",
        )

    rows = len(maze)
    cols = len(maze[0])
    if any(len(row) != cols for row in maze):
        return BFSResult(
            found=False,
            path=(),
            visited_order=(),
            nodes_explored=0,
            message="Maze rows have inconsistent lengths.",
        )

    # Locate START and EXIT automatically when not provided explicitly
    if start is None or exit is None:
        for r in range(rows):
            for c in range(cols):
                cell = maze[r][c]
                if start is None and cell == START:
                    start = (r, c)
                elif exit is None and cell == EXIT:
                    exit = (r, c)

    if start is None:
        return BFSResult(
            found=False,
            path=(),
            visited_order=(),
            nodes_explored=0,
            message="No START cell found.",
        )
    if exit is None:
        return BFSResult(
            found=False,
            path=(),
            visited_order=(),
            nodes_explored=0,
            message="No EXIT cell found.",
        )
    if not (0 <= start[0] < rows and 0 <= start[1] < cols):
        return BFSResult(
            found=False,
            path=(),
            visited_order=(),
            nodes_explored=0,
            message=f"START {start} is out of bounds.",
        )
    if not (0 <= exit[0] < rows and 0 <= exit[1] < cols):
        return BFSResult(
            found=False,
            path=(),
            visited_order=(),
            nodes_explored=0,
            message=f"EXIT {exit} is out of bounds.",
        )
    if start == exit:
        return BFSResult(
            found=False,
            path=(),
            visited_order=(),
            nodes_explored=0,
            message="START and EXIT must be different cells.",
        )
    if maze[start[0]][start[1]] == WALL or maze[exit[0]][exit[1]] == WALL:
        return BFSResult(
            found=False,
            path=(),
            visited_order=(),
            nodes_explored=0,
            message="START or EXIT cannot be a WALL cell.",
        )

    # Standard FIFO queue for BFS (timed with high-resolution clock)
    t_start = time.perf_counter()
    queue: deque[Coord] = deque([start])
    visited: set[Coord] = {start}
    parent: dict[Coord, Optional[Coord]] = {start: None}
    visited_order: list[Coord] = []

    while queue:
        current = queue.popleft()
        visited_order.append(current)

        if current == exit:
            # Reconstruct the shortest path from parent pointers
            path: list[Coord] = []
            node: Optional[Coord] = current
            while node is not None:
                path.append(node)
                node = parent[node]
            path.reverse()
            elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
            return BFSResult(
                found=True,
                path=tuple(path),
                visited_order=tuple(visited_order),
                nodes_explored=len(visited_order),
                message=f"Shortest path found in {len(path) - 1} steps.",
                visited_nodes=len(visited),
                elapsed_ms=elapsed_ms,
            )

        r, c = current
        for neighbor in get_cardinal_neighbors(r, c, rows, cols):
            if neighbor in visited:
                continue
            cell = maze[neighbor[0]][neighbor[1]]
            if cell not in VALID_CELL_VALUES or cell == WALL:
                continue

            visited.add(neighbor)
            parent[neighbor] = current
            queue.append(neighbor)

    elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
    return BFSResult(
        found=False,
        path=(),
        visited_order=tuple(visited_order),
        nodes_explored=len(visited_order),
        message="No valid 4-directional path exists from START to EXIT.",
        visited_nodes=len(visited),
        elapsed_ms=elapsed_ms,
    )


def _direction_name(origin: Coord, target: Coord) -> Optional[str]:
    """Return 'UP', 'DOWN', 'LEFT', or 'RIGHT' for adjacent cardinal cells."""
    delta = (target[0] - origin[0], target[1] - origin[1])
    mapping = {
        (-1, 0): "UP",
        (1, 0): "DOWN",
        (0, -1): "LEFT",
        (0, 1): "RIGHT",
    }
    return mapping.get(delta)


def get_next_hint(
    maze: Grid,
    player_pos: Coord,
    exit_pos: Coord,
    cached_path: Optional[Sequence[Coord]] = None,
) -> HintResult:
    """
    Compute a single optimal next move for the player without revealing the
    entire solution path.

    Performance & Off-Path Handling:
      1. If ``cached_path`` is provided and ``player_pos`` lies on it (before
         the final EXIT cell), the next cell is read directly in O(path) time
         without re-running BFS.
      2. If the player stepped off ``cached_path``, BFS is invoked freshly from
         ``player_pos`` to ``exit_pos`` so the hint always stays optimal.
    """
    if player_pos == exit_pos:
        return HintResult(
            found=False,
            current_pos=player_pos,
            next_pos=None,
            direction=None,
            remaining_steps=0,
            on_cached_path=True,
            message="You are already at the EXIT!",
        )

    # Fast path: reuse cached shortest path when player is already on it
    if cached_path and player_pos in cached_path:
        idx = list(cached_path).index(player_pos)
        if idx + 1 < len(cached_path) and cached_path[-1] == exit_pos:
            next_pos = cached_path[idx + 1]
            direction = _direction_name(player_pos, next_pos)
            remaining = len(cached_path) - 1 - idx
            if direction is not None:
                return HintResult(
                    found=True,
                    current_pos=player_pos,
                    next_pos=next_pos,
                    direction=direction,
                    remaining_steps=remaining,
                    on_cached_path=True,
                    message=(
                        f"Current Position: {player_pos} | "
                        f"Recommended Move: {direction} | "
                        f"Next Position: {next_pos}"
                    ),
                )

    # Off-path fallback: compute a fresh optimal shortest route via BFS
    bfs = solve_maze(maze, start=player_pos, exit=exit_pos)
    if not bfs.found or len(bfs.path) < 2:
        return HintResult(
            found=False,
            current_pos=player_pos,
            next_pos=None,
            direction=None,
            remaining_steps=0,
            on_cached_path=False,
            message=bfs.message or "No valid hint available from this position.",
            bfs_result=bfs,
        )

    next_pos = bfs.path[1]
    direction = _direction_name(player_pos, next_pos)
    return HintResult(
        found=direction is not None,
        current_pos=player_pos,
        next_pos=next_pos,
        direction=direction,
        remaining_steps=bfs.steps,
        on_cached_path=False,
        message=(
            f"Current Position: {player_pos} | "
            f"Recommended Move: {direction} | "
            f"Next Position: {next_pos} (recomputed route)"
        ),
        bfs_result=bfs,
    )


def get_bfs_statistics(
    result: Optional[BFSResult],
    from_cache: bool = False,
) -> Dict[str, Any]:
    """
    Extract real BFS solver statistics for display in Streamlit (app.py).
    """
    if result is None:
        return {
            "found": False,
            "visited_nodes": 0,
            "nodes_explored": 0,
            "solution_path_length": 0,
            "status": "NOT RUN",
            "elapsed_ms": 0.0,
            "from_cache": False,
        }

    return {
        "found": result.found,
        "visited_nodes": result.visited_nodes or result.nodes_explored,
        "nodes_explored": result.nodes_explored,
        "solution_path_length": result.steps if result.found else 0,
        "status": "SHORTEST PATH FOUND" if result.found else "NO PATH FOUND",
        "elapsed_ms": result.elapsed_ms,
        "from_cache": from_cache,
    }


def solve_maze_bfs(
    grid: Grid,
    start: Optional[Coord] = None,
    goal: Optional[Coord] = None,
) -> BFSResult:
    """Backward-compatible wrapper around ``solve_maze``."""
    return solve_maze(grid, start=start, exit=goal)


def validate_maze(maze: Grid) -> MazeValidationResult:
    """
    Independently validate a maze grid against all structural and AI rules.

    Checks performed:
      1. Maze dimensions are valid (non-empty, rectangular, at least 2x2).
      2. Every cell contains a valid domain value (WALL, PATH, START, EXIT).
      3. START exists and is unique (exactly one).
      4. EXIT exists and is unique (exactly one).
      5. START and EXIT are distinct coordinates.
      6. At least one 4-directional solution path exists (verified via BFS).
    """
    errors: List[str] = []

    if not maze or not isinstance(maze, Sequence) or not maze[0]:
        return MazeValidationResult(
            is_valid=False,
            errors=["Maze is empty or has invalid dimensions."],
        )

    rows = len(maze)
    cols = len(maze[0])

    if rows < 2 or cols < 2:
        errors.append(f"Maze dimensions must be at least 2x2 (got {rows}x{cols}).")

    if any(len(row) != cols for row in maze):
        errors.append("Maze is not rectangular (rows have different lengths).")
        return MazeValidationResult(
            is_valid=False,
            errors=errors,
            rows=rows,
            cols=cols,
        )

    starts: List[Coord] = []
    exits: List[Coord] = []
    wall_count = 0
    path_count = 0

    for r in range(rows):
        for c in range(cols):
            val = maze[r][c]
            if val not in VALID_CELL_VALUES:
                errors.append(f"Invalid cell value {val!r} at {(r, c)}.")
                continue
            if val == START:
                starts.append((r, c))
            elif val == EXIT:
                exits.append((r, c))
            elif val == WALL:
                wall_count += 1
            elif val == PATH:
                path_count += 1

    if len(starts) == 0:
        errors.append("START cell is missing.")
    elif len(starts) > 1:
        errors.append(f"START must be unique (found {len(starts)} at {starts}).")

    if len(exits) == 0:
        errors.append("EXIT cell is missing.")
    elif len(exits) > 1:
        errors.append(f"EXIT must be unique (found {len(exits)} at {exits}).")

    start_pos = starts[0] if len(starts) == 1 else None
    exit_pos = exits[0] if len(exits) == 1 else None

    if start_pos is not None and exit_pos is not None and start_pos == exit_pos:
        errors.append("START and EXIT must be different cells.")

    bfs_result: Optional[BFSResult] = None
    if start_pos is not None and exit_pos is not None and start_pos != exit_pos:
        bfs_result = solve_maze(maze, start=start_pos, exit=exit_pos)
        if not bfs_result.found:
            errors.append("No valid 4-directional route exists from START to EXIT.")

    open_count = path_count + len(starts) + len(exits)
    return MazeValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        rows=rows,
        cols=cols,
        start_pos=start_pos,
        exit_pos=exit_pos,
        wall_count=wall_count,
        path_count=path_count,
        open_count=open_count,
        bfs_result=bfs_result,
    )
