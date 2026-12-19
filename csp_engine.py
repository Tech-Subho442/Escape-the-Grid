"""
csp_engine.py
=============
Constraint Satisfaction Problem (CSP) Engine for "ESCAPE THE GRID".

Formal CSP Definition
---------------------
    CSP = (X, D, C)

Where:
  - Variables (X): Every grid cell coordinate (row, col) in the rows × cols grid.
  - Domains (D):   Each variable x ∈ X has the finite domain:
                       {WALL, PATH, START, EXIT}
  - Constraints (C):
      1. Domain Constraint (unary, one per cell):
           Every assigned value must belong to {WALL, PATH, START, EXIT}.
      2. Boundary Constraint:
           All cell assignments and 4-directional transitions must stay inside
           0 <= row < rows and 0 <= col < cols.
      3. Exactly One START:
           count(START) == 1 across the complete grid.
      4. Exactly One EXIT:
           count(EXIT) == 1 across the complete grid.
      5. Distinct START and EXIT:
           pos(START) != pos(EXIT) (and >= min_distance apart).
      6. Connected 4-Directional Route (Global Connectivity Constraint):
           There must exist a valid path from START to EXIT using only UP,
           DOWN, LEFT, and RIGHT steps through passable (non-WALL) cells.
      7. Wall Cardinality Bounds:
           min_walls <= count(WALL) <= max_walls so the CSP builds genuine
           mazes instead of degenerate all-PATH grids.

How the AI Builds a Maze (Two-Stage CSP Construction)
-----------------------------------------------------
When ``use_backbone=True`` (the default for ``generate_maze(rows, cols)``):
  - Stage 1 (Connected Backbone Path via Backtracking + Forward Checking):
      Assign START and EXIT variables respecting uniqueness, bounds, and
      minimum distance. Then use recursive backtracking to carve a simple
      4-directional connected route from START to EXIT, forward-checking at
      every step that EXIT remains reachable through unassigned cells so dead
      ends are pruned early.
  - Stage 2 (Remaining Cells via Backtracking + Forward Checking):
      Lock the backbone variables to {PATH} and terminals to {START}/{EXIT}.
      Run recursive CSP backtracking with MRV variable selection and
      trail-based forward checking to assign every remaining cell to WALL or
      PATH while respecting wall cardinality bounds and preserving connectivity.

When ``use_backbone=False``:
  - Pure full-grid CSP backtracking assigns every variable (including START
    and EXIT) directly from {WALL, PATH, START, EXIT} using MRV, forward
    checking, wall cardinality propagation, and reachability pruning.

All statistics recorded in ``CSPStats`` come directly from real search
operations — nothing is simulated or fabricated.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

from maze_solver import (
    BFSResult,
    Coord,
    get_cardinal_neighbors,
    get_reachable_cells,
    has_reachable_path,
    solve_maze,
    validate_maze,
)


class CellType(str, Enum):
    """Finite domain of values allowed for every grid cell variable."""

    WALL = "WALL"
    PATH = "PATH"
    START = "START"
    EXIT = "EXIT"


ALL_DOMAIN_VALUES: Tuple[CellType, ...] = (
    CellType.WALL,
    CellType.PATH,
    CellType.START,
    CellType.EXIT,
)

# Difficulty presets for generate_maze()
DIFFICULTY_PRESETS: Dict[str, Dict[str, Any]] = {
    "easy": {
        "rows": 8,
        "cols": 8,
        "min_wall_ratio": 0.22,
        "max_wall_ratio": 0.38,
        "wall_preference": 0.32,
        "min_start_exit_ratio": 0.45,
    },
    "medium": {
        "rows": 12,
        "cols": 12,
        "min_wall_ratio": 0.30,
        "max_wall_ratio": 0.48,
        "wall_preference": 0.42,
        "min_start_exit_ratio": 0.55,
    },
    "hard": {
        "rows": 16,
        "cols": 16,
        "min_wall_ratio": 0.36,
        "max_wall_ratio": 0.56,
        "wall_preference": 0.50,
        "min_start_exit_ratio": 0.65,
    },
}


def manhattan_distance(a: Coord, b: Coord) -> int:
    """Return the 4-directional Manhattan distance |r1 - r2| + |c1 - c2|."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


@dataclass
class CSPConfig:
    """Configuration parameters defining a maze CSP instance."""

    rows: int = 8
    cols: int = 8
    start_pos: Optional[Coord] = None
    exit_pos: Optional[Coord] = None
    min_wall_ratio: float = 0.25
    max_wall_ratio: float = 0.52
    wall_preference: float = 0.42
    min_start_exit_distance: Optional[int] = None
    max_search_steps: int = 50_000
    use_backbone: bool = True
    seed: Optional[int] = None
    difficulty: str = "custom"

    def validate(self) -> None:
        """Reject invalid CSP configurations before search starts."""
        if self.rows < 2 or self.cols < 2:
            raise ValueError("Grid dimensions must be at least 2x2.")

        if self.start_pos is not None:
            r, c = self.start_pos
            if not (0 <= r < self.rows and 0 <= c < self.cols):
                raise ValueError(f"start_pos {self.start_pos} is outside the grid.")

        if self.exit_pos is not None:
            r, c = self.exit_pos
            if not (0 <= r < self.rows and 0 <= c < self.cols):
                raise ValueError(f"exit_pos {self.exit_pos} is outside the grid.")

        if (
            self.start_pos is not None
            and self.exit_pos is not None
            and self.start_pos == self.exit_pos
        ):
            raise ValueError("start_pos and exit_pos must be different cells.")

        if not (0.0 <= self.min_wall_ratio <= self.max_wall_ratio <= 1.0):
            raise ValueError(
                "Wall ratios must satisfy 0.0 <= min_wall_ratio <= max_wall_ratio <= 1.0."
            )

        if not (0.0 <= self.wall_preference <= 1.0):
            raise ValueError("wall_preference must be between 0.0 and 1.0.")

        if self.min_start_exit_distance is not None:
            max_possible = (self.rows - 1) + (self.cols - 1)
            if self.min_start_exit_distance < 1:
                raise ValueError("min_start_exit_distance must be at least 1.")
            if self.min_start_exit_distance > max_possible:
                raise ValueError(
                    f"min_start_exit_distance ({self.min_start_exit_distance}) "
                    f"exceeds maximum Manhattan distance ({max_possible})."
                )
            if (
                self.start_pos is not None
                and self.exit_pos is not None
                and manhattan_distance(self.start_pos, self.exit_pos)
                < self.min_start_exit_distance
            ):
                raise ValueError(
                    "Pinned start_pos and exit_pos violate min_start_exit_distance."
                )

        if self.max_search_steps < 1:
            raise ValueError("max_search_steps must be positive.")


@dataclass
class CSPStats:
    """Real search metrics collected during CSP maze construction."""

    total_variables: int = 0
    domain_size: int = len(ALL_DOMAIN_VALUES)
    num_constraints: int = 0
    nodes_visited: int = 0
    backtracks: int = 0
    constraint_checks: int = 0
    constraint_violations: int = 0
    forward_checks: int = 0
    pruned_values: int = 0
    backbone_length: int = 0
    elapsed_ms: float = 0.0


@dataclass
class ValidationReport:
    """Detailed report from validating all CSP constraints on a completed grid."""

    is_valid: bool
    errors: List[str] = field(default_factory=list)
    start_pos: Optional[Coord] = None
    exit_pos: Optional[Coord] = None
    wall_count: int = 0
    path_count: int = 0
    open_count: int = 0
    bfs_result: Optional[BFSResult] = None


@dataclass
class MazeCSPResult:
    """Complete result object returned by MazeCSP.generate() and generate_maze()."""

    success: bool
    grid: List[List[str]]
    start_pos: Optional[Coord]
    exit_pos: Optional[Coord]
    stats: CSPStats
    validation: Optional[ValidationReport]
    difficulty: str = "custom"
    message: str = ""


class MazeCSP:
    """
    Models maze generation as a formal Constraint Satisfaction Problem (X, D, C)
    and solves it using recursive Backtracking Search + Forward Checking.
    """

    def __init__(self, config: Optional[CSPConfig] = None) -> None:
        self.config = config or CSPConfig()
        self.config.validate()

        self.rows: int = self.config.rows
        self.cols: int = self.config.cols
        self._rng = random.Random(self.config.seed)

        # Variables (X): every (row, col) coordinate in the grid
        self.variables: List[Coord] = [
            (r, c) for r in range(self.rows) for c in range(self.cols)
        ]

        # Derive integer wall bounds over the non-terminal cells (total - 2)
        non_terminal = self.rows * self.cols - 2
        self.min_walls: int = int(self.config.min_wall_ratio * non_terminal)
        self.max_walls: int = int(self.config.max_wall_ratio * non_terminal)
        if self.max_walls < self.min_walls:
            self.max_walls = self.min_walls

        # Minimum Manhattan distance between START and EXIT
        if self.config.min_start_exit_distance is not None:
            self.min_distance = self.config.min_start_exit_distance
        elif self.config.start_pos is not None and self.config.exit_pos is not None:
            self.min_distance = 1
        else:
            self.min_distance = max(1, (self.rows + self.cols - 2) // 2)

        # Formal count of active constraints in C:
        #   - 1 unary domain validity constraint per variable (rows * cols)
        #   - 7 global/structural constraints:
        #       1. Unique START (count == 1)
        #       2. Unique EXIT (count == 1)
        #       3. Distinct START != EXIT
        #       4. Grid boundary & 4-directional movement constraint
        #       5. Global connectivity (valid route START -> EXIT)
        #       6. Minimum START-EXIT Manhattan distance
        #       7. Wall cardinality bounds (min_walls, max_walls)
        self.num_global_constraints: int = 7
        self.num_constraints: int = len(self.variables) + self.num_global_constraints

        # Domains (D) and current partial assignment
        self.domains: Dict[Coord, Set[CellType]] = {}
        self.assignment: Dict[Coord, CellType] = {}

        # Incremental state bookkeeping for fast constraint checking
        self._start_pos: Optional[Coord] = None
        self._exit_pos: Optional[Coord] = None
        self._wall_count: int = 0
        self._backbone_cells: Set[Coord] = set()
        self.stats = self._new_stats()

        self._initialize_domains()

    def _new_stats(self) -> CSPStats:
        """Create a fresh CSPStats object initialized with problem dimensions."""
        return CSPStats(
            total_variables=len(self.variables),
            domain_size=len(ALL_DOMAIN_VALUES),
            num_constraints=self.num_constraints,
        )

    def _initialize_domains(self) -> None:
        """
        Reset variable domains D[x] for every cell x ∈ X.

        If START or EXIT coordinates are pinned in CSPConfig, restrict those
        domains immediately and prune the special value from every other cell.
        """
        self.domains = {var: set(ALL_DOMAIN_VALUES) for var in self.variables}
        self.assignment = {}
        self._start_pos = None
        self._exit_pos = None
        self._wall_count = 0
        self._backbone_cells = set()
        self.stats = self._new_stats()

        if self.config.start_pos is not None:
            for var in self.variables:
                if var == self.config.start_pos:
                    self.domains[var] = {CellType.START}
                else:
                    if CellType.START in self.domains[var]:
                        self.domains[var].remove(CellType.START)
                        self.stats.pruned_values += 1
                        self.stats.forward_checks += 1

        if self.config.exit_pos is not None:
            for var in self.variables:
                if var == self.config.exit_pos:
                    self.domains[var] = {CellType.EXIT}
                else:
                    if CellType.EXIT in self.domains[var]:
                        self.domains[var].remove(CellType.EXIT)
                        self.stats.pruned_values += 1
                        self.stats.forward_checks += 1

    # ------------------------------------------------------------------
    # Constraint Checking
    # ------------------------------------------------------------------

    def _in_bounds(self, coord: Coord) -> bool:
        """Boundary constraint: verify (row, col) lies inside the grid."""
        r, c = coord
        return 0 <= r < self.rows and 0 <= c < self.cols

    def is_consistent(self, var: Coord, value: CellType) -> bool:
        """
        Check whether assigning ``var = value`` satisfies all CSP constraints
        given the current partial assignment.

        Records both total checks and real constraint violations.
        """
        self.stats.constraint_checks += 1

        # C0: Boundary constraint
        if not self._in_bounds(var):
            self.stats.constraint_violations += 1
            return False

        # C1: Value must belong to the variable's current domain D[var]
        if value not in self.domains.get(var, set()):
            self.stats.constraint_violations += 1
            return False

        # C2 & C3: At most one START and at most one EXIT
        if value == CellType.START and self._start_pos is not None:
            self.stats.constraint_violations += 1
            return False
        if value == CellType.EXIT and self._exit_pos is not None:
            self.stats.constraint_violations += 1
            return False

        # C4: START and EXIT must be distinct and satisfy min_distance
        if value == CellType.START and self._exit_pos is not None:
            if var == self._exit_pos:
                self.stats.constraint_violations += 1
                return False
            if manhattan_distance(var, self._exit_pos) < self.min_distance:
                self.stats.constraint_violations += 1
                return False

        if value == CellType.EXIT and self._start_pos is not None:
            if var == self._start_pos:
                self.stats.constraint_violations += 1
                return False
            if manhattan_distance(var, self._start_pos) < self.min_distance:
                self.stats.constraint_violations += 1
                return False

        # C5: Wall cardinality bounds (min_walls <= walls <= max_walls)
        unassigned_after = len(self.variables) - len(self.assignment) - 1
        remaining_terminals = int(
            self._start_pos is None and value != CellType.START
        ) + int(self._exit_pos is None and value != CellType.EXIT)
        if unassigned_after < remaining_terminals:
            self.stats.constraint_violations += 1
            return False

        new_walls = self._wall_count + (1 if value == CellType.WALL else 0)
        if new_walls > self.max_walls:
            self.stats.constraint_violations += 1
            return False
        if new_walls + (unassigned_after - remaining_terminals) < self.min_walls:
            self.stats.constraint_violations += 1
            return False

        # C6: Global 4-directional connectivity constraint (optimistic BFS check)
        # Skip the expensive BFS when a locked backbone path already guarantees
        # connectivity and we are not modifying a backbone cell.
        if not (self._backbone_cells and var not in self._backbone_cells):
            start_after = var if value == CellType.START else self._start_pos
            exit_after = var if value == CellType.EXIT else self._exit_pos
            if start_after is not None and exit_after is not None:
                if value in (CellType.WALL, CellType.START, CellType.EXIT):
                    temp_view = {k: v.value for k, v in self.assignment.items()}
                    temp_view[var] = value.value
                    if not has_reachable_path(
                        self.rows,
                        self.cols,
                        start_after,
                        exit_after,
                        temp_view,
                        allow_unassigned=True,
                    ):
                        self.stats.constraint_violations += 1
                        return False

        return True

    def validate_grid(self, grid: List[List[str]]) -> ValidationReport:
        """
        Validate a completed grid against BOTH general maze validity rules
        (via maze_solver.validate_maze) AND this CSP's structural bounds.
        """
        base = validate_maze(grid)
        errors = list(base.errors)

        if base.rows != self.rows or base.cols != self.cols:
            errors.append(
                f"Grid size mismatch: expected {self.rows}x{self.cols}, "
                f"got {base.rows}x{base.cols}."
            )

        if (
            base.start_pos is not None
            and base.exit_pos is not None
            and base.start_pos != base.exit_pos
        ):
            dist = manhattan_distance(base.start_pos, base.exit_pos)
            if dist < self.min_distance:
                errors.append(
                    f"Constraint violation: START-EXIT distance {dist} < {self.min_distance}."
                )

        if not (self.min_walls <= base.wall_count <= self.max_walls):
            errors.append(
                f"Constraint violation: wall_count={base.wall_count} outside "
                f"[{self.min_walls}, {self.max_walls}]."
            )

        return ValidationReport(
            is_valid=len(errors) == 0,
            errors=errors,
            start_pos=base.start_pos,
            exit_pos=base.exit_pos,
            wall_count=base.wall_count,
            path_count=base.path_count,
            open_count=base.open_count,
            bfs_result=base.bfs_result,
        )

    # ------------------------------------------------------------------
    # Forward Checking / Trail-Based Constraint Propagation
    # ------------------------------------------------------------------

    def _prune(
        self,
        var: Coord,
        value: CellType,
        trail: List[Tuple[Coord, CellType]],
    ) -> bool:
        """
        Remove ``value`` from ``domains[var]`` and push the change onto ``trail``
        so it can be undone cleanly if the search backtracks.

        Returns False immediately when a domain becomes empty (domain wipeout),
        signaling that the current branch cannot lead to a valid solution.
        """
        domain = self.domains[var]
        if value in domain:
            domain.remove(value)
            trail.append((var, value))
            self.stats.pruned_values += 1
            if not domain:
                # Domain wipeout detected by forward checking!
                self.stats.constraint_violations += 1
                return False
        return True

    def _forward_check(
        self,
        assigned_var: Coord,
        value: CellType,
        trail: List[Tuple[Coord, CellType]],
    ) -> bool:
        """
        Perform Forward Checking after tentatively assigning ``assigned_var = value``.

        How it works:
          1. START/EXIT uniqueness: removing START (or EXIT) from every other
             unassigned variable's domain ensures at most one terminal exists.
          2. Distance pruning: when START (or EXIT) is placed, prune the
             companion terminal from any cell closer than ``min_distance``.
          3. Wall cardinality pruning:
               - If wall_count == max_walls, prune WALL from all unassigned cells.
               - If every remaining non-terminal slot must be a WALL to meet
                 min_walls, prune PATH from all unassigned cells.
          4. Reachability pruning (when no backbone path is locked yet):
               - If one terminal is assigned and the other is not, prune the
                 missing terminal from any unassigned cell that is unreachable.
          5. At-least-one survival check:
               - Verify at least one unassigned variable still holds START (if
                 unassigned) and EXIT (if unassigned) in its domain.

        Every checked rule increments ``stats.forward_checks`` and returns
        False on any empty domain or violated cardinality invariant.
        """
        self.stats.forward_checks += 1
        unassigned = [v for v in self.variables if v not in self.assignment]

        # 1 & 2. Terminal uniqueness and distance forward checking
        if value == CellType.START:
            for other in unassigned:
                self.stats.forward_checks += 1
                if not self._prune(other, CellType.START, trail):
                    return False
                if manhattan_distance(assigned_var, other) < self.min_distance:
                    if not self._prune(other, CellType.EXIT, trail):
                        return False

        elif value == CellType.EXIT:
            for other in unassigned:
                self.stats.forward_checks += 1
                if not self._prune(other, CellType.EXIT, trail):
                    return False
                if manhattan_distance(assigned_var, other) < self.min_distance:
                    if not self._prune(other, CellType.START, trail):
                        return False

        # 3. Wall cardinality forward checking
        if unassigned:
            if self._wall_count == self.max_walls:
                for other in unassigned:
                    self.stats.forward_checks += 1
                    if not self._prune(other, CellType.WALL, trail):
                        return False

            remaining_slots = len(unassigned)
            remaining_terminals = int(self._start_pos is None) + int(
                self._exit_pos is None
            )
            needed_walls = self.min_walls - self._wall_count
            if needed_walls > remaining_slots - remaining_terminals:
                self.stats.constraint_violations += 1
                return False

            if needed_walls == remaining_slots - remaining_terminals:
                for other in unassigned:
                    self.stats.forward_checks += 1
                    if not self._prune(other, CellType.PATH, trail):
                        return False

        # 4. Global reachability forward checking (only needed when no locked backbone exists)
        if not self._backbone_cells and (
            self._start_pos is not None or self._exit_pos is not None
        ):
            if value in (CellType.WALL, CellType.START, CellType.EXIT):
                assignment_view = {k: v.value for k, v in self.assignment.items()}
                if self._start_pos is not None and self._exit_pos is None:
                    self.stats.forward_checks += 1
                    reachable = get_reachable_cells(
                        self.rows, self.cols, self._start_pos, assignment_view, True
                    )
                    for other in unassigned:
                        if other not in reachable:
                            if not self._prune(other, CellType.EXIT, trail):
                                return False
                elif self._exit_pos is not None and self._start_pos is None:
                    self.stats.forward_checks += 1
                    reachable = get_reachable_cells(
                        self.rows, self.cols, self._exit_pos, assignment_view, True
                    )
                    for other in unassigned:
                        if other not in reachable:
                            if not self._prune(other, CellType.START, trail):
                                return False

        # 5. Terminal survival (at-least-one) check
        if self._start_pos is None:
            if not any(CellType.START in self.domains[v] for v in unassigned):
                self.stats.constraint_violations += 1
                return False

        if self._exit_pos is None:
            if not any(CellType.EXIT in self.domains[v] for v in unassigned):
                self.stats.constraint_violations += 1
                return False

        return True

    def _restore_trail(self, trail: List[Tuple[Coord, CellType]]) -> None:
        """Undo every domain removal logged on ``trail`` during backtracking."""
        for var, value in reversed(trail):
            self.domains[var].add(value)

    # ------------------------------------------------------------------
    # Stage 1: Connected-Path Backbone Construction via CSP Backtracking
    # ------------------------------------------------------------------

    def _select_terminal_pair(self) -> Optional[Tuple[Coord, Coord]]:
        """
        Choose valid START and EXIT coordinates respecting pinned positions,
        distinctness, and ``min_distance``.
        """
        if self.config.start_pos is not None and self.config.exit_pos is not None:
            if self.config.start_pos == self.config.exit_pos:
                return None
            if (
                manhattan_distance(self.config.start_pos, self.config.exit_pos)
                < self.min_distance
            ):
                return None
            return self.config.start_pos, self.config.exit_pos

        if self.config.start_pos is not None:
            start = self.config.start_pos
            candidates = [
                v
                for v in self.variables
                if v != start and manhattan_distance(start, v) >= self.min_distance
            ]
            if not candidates:
                return None
            return start, self._rng.choice(candidates)

        if self.config.exit_pos is not None:
            goal = self.config.exit_pos
            candidates = [
                v
                for v in self.variables
                if v != goal and manhattan_distance(v, goal) >= self.min_distance
            ]
            if not candidates:
                return None
            return self._rng.choice(candidates), goal

        # Both terminals free: pick a valid pair satisfying min_distance
        all_cells = list(self.variables)
        self._rng.shuffle(all_cells)
        for start in all_cells:
            candidates = [
                v
                for v in all_cells
                if v != start and manhattan_distance(start, v) >= self.min_distance
            ]
            if candidates:
                return start, self._rng.choice(candidates)
        return None

    def _build_backbone_path(self, start: Coord, goal: Coord) -> Optional[List[Coord]]:
        """
        Use recursive backtracking with forward checking to construct a simple,
        winding 4-directional connected route from ``start`` to ``goal``.

        Constraints enforced at each recursive step:
          - Boundaries respected (cardinal neighbors inside grid).
          - No self-intersections (each cell visited at most once).
          - Path length capped so enough unassigned cells remain to meet
            ``min_walls`` in Stage 2.
          - Forward check: ``goal`` must remain reachable from the candidate
            neighbor through unvisited cells; otherwise prune and backtrack.
        """
        max_open_allowed = len(self.variables) - self.min_walls
        if max_open_allowed < 2:
            self.stats.constraint_violations += 1
            return None

        # Keep backbone winding yet bounded so Stage 2 still has ample room
        # for walls and Stage 1 backtracking stays fast on 16x16 grids.
        direct_dist = manhattan_distance(start, goal)
        soft_cap = max(
            direct_dist + 1,
            min(
                max_open_allowed,
                int(direct_dist * 2.2) + 4,
                int(len(self.variables) * 0.42),
            ),
        )

        visited: Set[Coord] = {start}
        path: List[Coord] = [start]

        def _carve(current: Coord) -> bool:
            if self.stats.nodes_visited >= self.config.max_search_steps:
                return False

            if current == goal:
                return True

            if len(path) >= soft_cap:
                self.stats.constraint_violations += 1
                return False

            neighbors = get_cardinal_neighbors(
                current[0], current[1], self.rows, self.cols
            )
            # Distance-guided randomized value ordering:
            # Favors progress toward EXIT so 16x16 backtracks stay fast, while
            # adding controlled noise so the carved route winds naturally.
            neighbors.sort(
                key=lambda cell: manhattan_distance(cell, goal)
                + self._rng.uniform(0.0, 2.5)
            )

            for nxt in neighbors:
                self.stats.constraint_checks += 1
                if nxt in visited:
                    self.stats.constraint_violations += 1
                    continue

                remaining_steps = soft_cap - len(path) - 1
                if nxt != goal and manhattan_distance(nxt, goal) > remaining_steps:
                    # Forward check: cannot possibly reach goal in remaining budget
                    self.stats.forward_checks += 1
                    self.stats.constraint_violations += 1
                    continue

                # Forward check: ensure goal is still reachable if we step to nxt
                if nxt != goal:
                    self.stats.forward_checks += 1
                    blocked_view = {cell: CellType.WALL.value for cell in visited}
                    if not has_reachable_path(
                        self.rows,
                        self.cols,
                        nxt,
                        goal,
                        blocked_view,
                        allow_unassigned=True,
                    ):
                        self.stats.constraint_violations += 1
                        continue

                self.stats.nodes_visited += 1
                visited.add(nxt)
                path.append(nxt)

                if _carve(nxt):
                    return True

                # Backtrack
                path.pop()
                visited.remove(nxt)
                self.stats.backtracks += 1

            return False

        if _carve(start):
            return path
        return None

    def _lock_backbone(self, start: Coord, goal: Coord, backbone: List[Coord]) -> bool:
        """
        Commit START, EXIT, and the connected backbone PATH cells into the CSP
        assignment and run forward checking on the remaining variables.
        """
        trail: List[Tuple[Coord, CellType]] = []

        # Assign START and EXIT first so uniqueness + distance propagation fire
        self.assignment[start] = CellType.START
        self._start_pos = start
        self.domains[start] = {CellType.START}
        self.stats.nodes_visited += 1
        if not self._forward_check(start, CellType.START, trail):
            self._restore_trail(trail)
            return False

        self.assignment[goal] = CellType.EXIT
        self._exit_pos = goal
        self.domains[goal] = {CellType.EXIT}
        self.stats.nodes_visited += 1
        if not self._forward_check(goal, CellType.EXIT, trail):
            self._restore_trail(trail)
            return False

        # Assign interior backbone cells to PATH and mark them locked
        self._backbone_cells = set(backbone)
        for cell in backbone[1:-1]:
            self.assignment[cell] = CellType.PATH
            self.domains[cell] = {CellType.PATH}
            self.stats.nodes_visited += 1

        # Remove START/EXIT from every remaining cell's domain (only WALL/PATH remain)
        for var in self.variables:
            if var not in self.assignment:
                self.stats.forward_checks += 1
                if not self._prune(var, CellType.START, trail):
                    return False
                if not self._prune(var, CellType.EXIT, trail):
                    return False

        self.stats.backbone_length = len(backbone)
        return True

    # ------------------------------------------------------------------
    # Variable & Value Ordering Heuristics
    # ------------------------------------------------------------------

    def _select_unassigned_variable(self) -> Optional[Coord]:
        """
        Select the next unassigned variable using the Minimum Remaining Values
        (MRV) heuristic (fail-first principle). Ties break randomly.
        """
        unassigned = [v for v in self.variables if v not in self.assignment]
        if not unassigned:
            return None

        if self._start_pos is None:
            start_cands = [v for v in unassigned if CellType.START in self.domains[v]]
            if len(start_cands) == 1:
                return start_cands[0]
        if self._exit_pos is None:
            exit_cands = [v for v in unassigned if CellType.EXIT in self.domains[v]]
            if len(exit_cands) == 1:
                return exit_cands[0]

        min_size = min(len(self.domains[v]) for v in unassigned)
        candidates = [v for v in unassigned if len(self.domains[v]) == min_size]
        return self._rng.choice(candidates)

    def _order_domain_values(self, var: Coord) -> List[CellType]:
        """
        Order domain values for ``var`` heuristically:
          - Single-value domains return immediately.
          - Unassigned terminals (START/EXIT) are tried first in pure CSP mode
            so global constraints prune the search tree early.
          - WALL and PATH are ordered probabilistically using ``wall_preference``.
        """
        domain = self.domains[var]
        if len(domain) <= 1:
            return list(domain)

        ordered: List[CellType] = []
        terminals = [t for t in (CellType.START, CellType.EXIT) if t in domain]
        self._rng.shuffle(terminals)
        ordered.extend(terminals)

        has_wall = CellType.WALL in domain
        has_path = CellType.PATH in domain
        if has_wall and has_path:
            if self._rng.random() < self.config.wall_preference:
                ordered.extend([CellType.WALL, CellType.PATH])
            else:
                ordered.extend([CellType.PATH, CellType.WALL])
        elif has_wall:
            ordered.append(CellType.WALL)
        elif has_path:
            ordered.append(CellType.PATH)

        return ordered

    # ------------------------------------------------------------------
    # Recursive Backtracking Search Driver
    # ------------------------------------------------------------------

    def _backtrack(self) -> bool:
        """
        Recursive CSP backtracking search with forward checking.

        Steps:
          1. Base case: if every variable is assigned, verify final bounds.
          2. Select an unassigned variable using MRV.
          3. Iterate over domain values:
               a. Check consistency against constraints C.
               b. Tentatively assign var = value.
               c. Run forward checking to prune incompatible future domains.
               d. Recurse. If recursion fails, restore pruned domains and
                  undo the assignment (Backtrack!).
        """
        if self.stats.nodes_visited >= self.config.max_search_steps:
            return False

        # Base case: complete assignment
        if len(self.assignment) == len(self.variables):
            return (
                self._start_pos is not None
                and self._exit_pos is not None
                and self._start_pos != self._exit_pos
                and self.min_walls <= self._wall_count <= self.max_walls
            )

        var = self._select_unassigned_variable()
        if var is None:
            return False

        for value in self._order_domain_values(var):
            if self.stats.nodes_visited >= self.config.max_search_steps:
                return False

            if not self.is_consistent(var, value):
                continue

            self.stats.nodes_visited += 1

            # Tentatively assign var = value
            self.assignment[var] = value
            prev_start = self._start_pos
            prev_exit = self._exit_pos
            prev_walls = self._wall_count

            if value == CellType.START:
                self._start_pos = var
            elif value == CellType.EXIT:
                self._exit_pos = var
            elif value == CellType.WALL:
                self._wall_count += 1

            # Forward check: update domains of unassigned variables
            trail: List[Tuple[Coord, CellType]] = []
            if self._forward_check(var, value, trail):
                if self._backtrack():
                    return True

            # Backtrack: restore domains and undo assignment
            self._restore_trail(trail)
            del self.assignment[var]
            self._start_pos = prev_start
            self._exit_pos = prev_exit
            self._wall_count = prev_walls
            self.stats.backtracks += 1

        return False

    def _assignment_to_grid(self) -> List[List[str]]:
        """Convert the completed assignment dictionary into a 2D list of strings."""
        return [
            [self.assignment[(r, c)].value for c in range(self.cols)]
            for r in range(self.rows)
        ]

    def generate(self) -> MazeCSPResult:
        """
        Solve the maze CSP and return a fully validated ``MazeCSPResult``.
        """
        self._initialize_domains()
        start_time = time.perf_counter()
        solved = False

        if self.config.use_backbone:
            pair = self._select_terminal_pair()
            if pair is not None:
                start_pos, exit_pos = pair
                backbone = self._build_backbone_path(start_pos, exit_pos)
                if backbone is not None and self._lock_backbone(
                    start_pos, exit_pos, backbone
                ):
                    solved = self._backtrack()
        else:
            solved = self._backtrack()

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        self.stats.elapsed_ms = round(elapsed_ms, 3)

        if not solved:
            return MazeCSPResult(
                success=False,
                grid=[],
                start_pos=None,
                exit_pos=None,
                stats=self.stats,
                validation=None,
                difficulty=self.config.difficulty,
                message=(
                    f"No valid maze configuration found within "
                    f"{self.config.max_search_steps} search steps."
                ),
            )

        grid = self._assignment_to_grid()
        validation = self.validate_grid(grid)

        return MazeCSPResult(
            success=validation.is_valid,
            grid=grid,
            start_pos=validation.start_pos,
            exit_pos=validation.exit_pos,
            stats=self.stats,
            validation=validation,
            difficulty=self.config.difficulty,
            message=(
                "Valid maze generated via CSP backtracking and verified via BFS."
                if validation.is_valid
                else "Generated grid failed validation: " + "; ".join(validation.errors)
            ),
        )


# ----------------------------------------------------------------------
# Public High-Level API (for app.py, tests, and external callers)
# ----------------------------------------------------------------------


def generate_maze(
    rows: int,
    cols: int,
    difficulty: Optional[str] = None,
    seed: Optional[int] = None,
    start_pos: Optional[Coord] = None,
    exit_pos: Optional[Coord] = None,
    use_backbone: bool = True,
    max_search_steps: int = 50_000,
) -> MazeCSPResult:
    """
    Generate a valid, solvable maze of size ``rows × cols`` using the CSP engine.

    Supports standard 8x8, 12x12, and 16x16 grids as well as any grid >= 2x2.
    Optionally accepts ``difficulty`` in {"easy", "medium", "hard"} to apply
    wall-density and start/exit separation presets.
    """
    diff_key = (difficulty or "custom").lower()
    if diff_key in DIFFICULTY_PRESETS:
        preset = DIFFICULTY_PRESETS[diff_key]
        min_wall_ratio = preset["min_wall_ratio"]
        max_wall_ratio = preset["max_wall_ratio"]
        wall_preference = preset["wall_preference"]
        min_dist = (
            None
            if (start_pos is not None and exit_pos is not None)
            else max(1, int((rows + cols - 2) * preset["min_start_exit_ratio"]))
        )
    else:
        min_wall_ratio = 0.25
        max_wall_ratio = 0.52
        wall_preference = 0.42
        min_dist = None

    config = CSPConfig(
        rows=rows,
        cols=cols,
        start_pos=start_pos,
        exit_pos=exit_pos,
        min_wall_ratio=min_wall_ratio,
        max_wall_ratio=max_wall_ratio,
        wall_preference=wall_preference,
        min_start_exit_distance=min_dist,
        max_search_steps=max_search_steps,
        use_backbone=use_backbone,
        seed=seed,
        difficulty=diff_key,
    )
    csp = MazeCSP(config)
    return csp.generate()


def get_ai_statistics(result: MazeCSPResult) -> Dict[str, Any]:
    """
    Extract a clean dictionary of real AI statistics from a ``MazeCSPResult``.

    Designed for direct display inside Streamlit (app.py) metrics/dashboards.
    """
    stats = result.stats
    validation = result.validation
    bfs = validation.bfs_result if validation else None

    open_cells = validation.open_count if validation else 0
    wall_cells = validation.wall_count if validation else 0
    solution_path_length = bfs.steps if (bfs and bfs.found) else 0

    return {
        "total_variables": stats.total_variables,
        "domain_size": stats.domain_size,
        "num_constraints": stats.num_constraints,
        "nodes_visited": stats.nodes_visited,
        "backtracks": stats.backtracks,
        "constraint_checks": stats.constraint_checks,
        "constraint_violations": stats.constraint_violations,
        "forward_checks": stats.forward_checks,
        "pruned_values": stats.pruned_values,
        "backbone_length": stats.backbone_length,
        "total_open_cells": open_cells,
        "total_wall_cells": wall_cells,
        "solution_path_length": solution_path_length,
        "elapsed_ms": stats.elapsed_ms,
        "success": result.success,
        "difficulty": result.difficulty,
    }


def get_csp_summary(csp: MazeCSP) -> Dict[str, Any]:
    """Return structural metadata describing a configured ``MazeCSP`` instance."""
    return {
        "rows": csp.rows,
        "cols": csp.cols,
        "total_variables": len(csp.variables),
        "domain_values": [v.value for v in ALL_DOMAIN_VALUES],
        "domain_size": len(ALL_DOMAIN_VALUES),
        "num_constraints": csp.num_constraints,
        "global_constraints": csp.num_global_constraints,
        "min_walls": csp.min_walls,
        "max_walls": csp.max_walls,
        "min_start_exit_distance": csp.min_distance,
        "use_backbone": csp.config.use_backbone,
    }
