"""
tests/test_ai_engine.py
=======================
Comprehensive automated test suite for the Phase 2 AI engine:
  1. Easy maze generation (8x8)
  2. Medium maze generation (12x12)
  3. Hard maze generation (16x16)
  4. Start and exit uniqueness & distinctness
  5. Maze connectivity (4-directional only)
  6. BFS shortest path optimality & no-path handling
  7. Invalid maze detection (validate_maze)
  8. Backtracking functionality (including pure full-grid mode & UNSAT)
  9. Forward checking (domain pruning, wipeout detection, counters)
  10. Repeated maze generation (validity + diversity across seeds)
  11. Real AI statistics accuracy (get_ai_statistics)
  12. Integration check with game_logic.py
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

# Allow running directly via `python -m unittest` from project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from csp_engine import (
    ALL_DOMAIN_VALUES,
    CellType,
    CSPConfig,
    MazeCSP,
    generate_maze,
    get_ai_statistics,
    get_csp_summary,
)
from game_logic import (
    Direction,
    GameStatus,
    create_game_state,
    get_valid_moves,
    move_player,
    reset_game,
)
from maze_solver import solve_maze, validate_maze


def _assert_valid_4dir_path(test_case: unittest.TestCase, grid, path, start, exit_pos):
    """Verify every consecutive step along ``path`` is a legal 4-directional move."""
    test_case.assertGreaterEqual(len(path), 2)
    test_case.assertEqual(path[0], start)
    test_case.assertEqual(path[-1], exit_pos)
    rows, cols = len(grid), len(grid[0])
    for (r1, c1), (r2, c2) in zip(path, path[1:]):
        test_case.assertTrue(0 <= r2 < rows and 0 <= c2 < cols)
        manhattan = abs(r1 - r2) + abs(c1 - c2)
        test_case.assertEqual(manhattan, 1, f"Illegal move {(r1, c1)} -> {(r2, c2)}")
        test_case.assertNotEqual(grid[r2][c2], CellType.WALL.value)


class TestAIEngine(unittest.TestCase):
    """End-to-end verification of CSP generation, backtracking, forward checking, and BFS."""

    def test_01_easy_maze_generation_8x8(self):
        result = generate_maze(8, 8, difficulty="easy", seed=10)
        self.assertTrue(result.success, result.message)
        self.assertEqual(len(result.grid), 8)
        self.assertEqual(len(result.grid[0]), 8)
        validation = validate_maze(result.grid)
        self.assertTrue(validation.is_valid, validation.errors)
        stats = get_ai_statistics(result)
        self.assertEqual(stats["total_variables"], 64)
        self.assertEqual(stats["total_open_cells"] + stats["total_wall_cells"], 64)

    def test_02_medium_maze_generation_12x12(self):
        result = generate_maze(12, 12, difficulty="medium", seed=20)
        self.assertTrue(result.success, result.message)
        self.assertEqual(len(result.grid), 12)
        self.assertEqual(len(result.grid[0]), 12)
        validation = validate_maze(result.grid)
        self.assertTrue(validation.is_valid, validation.errors)
        self.assertGreater(result.stats.backbone_length, 0)
        stats = get_ai_statistics(result)
        self.assertEqual(stats["total_variables"], 144)
        self.assertEqual(stats["total_open_cells"] + stats["total_wall_cells"], 144)

    def test_03_hard_maze_generation_16x16(self):
        result = generate_maze(16, 16, difficulty="hard", seed=30)
        self.assertTrue(result.success, result.message)
        self.assertEqual(len(result.grid), 16)
        self.assertEqual(len(result.grid[0]), 16)
        validation = validate_maze(result.grid)
        self.assertTrue(validation.is_valid, validation.errors)
        stats = get_ai_statistics(result)
        self.assertEqual(stats["total_variables"], 256)
        self.assertEqual(stats["total_open_cells"] + stats["total_wall_cells"], 256)
        self.assertGreater(stats["total_wall_cells"], 0)

    def test_04_start_and_exit_uniqueness(self):
        for rows, cols, seed in ((8, 8, 1), (12, 12, 2), (16, 16, 3)):
            result = generate_maze(rows, cols, seed=seed)
            self.assertTrue(result.success, result.message)
            flat = [cell for row in result.grid for cell in row]
            self.assertEqual(flat.count(CellType.START.value), 1)
            self.assertEqual(flat.count(CellType.EXIT.value), 1)
            self.assertNotEqual(result.start_pos, result.exit_pos)

        # Pinned equal start/exit must raise ValueError
        with self.assertRaises(ValueError):
            CSPConfig(rows=8, cols=8, start_pos=(2, 2), exit_pos=(2, 2)).validate()

    def test_05_maze_connectivity_4_directional(self):
        for rows, cols, diff in (
            (8, 8, "easy"),
            (12, 12, "medium"),
            (16, 16, "hard"),
        ):
            result = generate_maze(rows, cols, difficulty=diff, seed=42)
            self.assertTrue(result.success, result.message)
            bfs = solve_maze(result.grid, result.start_pos, result.exit_pos)
            self.assertTrue(bfs.found, bfs.message)
            _assert_valid_4dir_path(
                self, result.grid, bfs.path, result.start_pos, result.exit_pos
            )

    def test_06_bfs_shortest_path(self):
        # Hand-crafted grid with a single 5-step 4-directional route
        grid = [
            ["START", "PATH", "PATH", "PATH"],
            ["WALL", "WALL", "WALL", "PATH"],
            ["PATH", "PATH", "PATH", "EXIT"],
        ]
        bfs = solve_maze(grid, (0, 0), (2, 3))
        self.assertTrue(bfs.found)
        self.assertEqual(bfs.steps, 5)
        self.assertEqual(bfs.path[0], (0, 0))
        self.assertEqual(bfs.path[-1], (2, 3))

        # Two competing routes: optimal 2 steps straight across vs 6-step detour
        grid_unequal = [
            ["START", "PATH", "EXIT"],
            ["PATH", "WALL", "PATH"],
            ["PATH", "PATH", "PATH"],
        ]
        res_unequal = solve_maze(grid_unequal, (0, 0), (0, 2))
        self.assertTrue(res_unequal.found)
        self.assertEqual(res_unequal.steps, 2)
        self.assertEqual(res_unequal.path, ((0, 0), (0, 1), (0, 2)))

        # Diagonal-only gap must NOT be traversable
        diagonal_blocked = [
            ["START", "WALL"],
            ["WALL", "EXIT"],
        ]
        res_diag = solve_maze(diagonal_blocked, (0, 0), (1, 1))
        self.assertFalse(res_diag.found)
        self.assertEqual(res_diag.steps, 0)
        self.assertEqual(res_diag.path, ())

    def test_07_invalid_maze_detection(self):
        # Empty maze
        self.assertFalse(validate_maze([]).is_valid)
        # Too small (1x1)
        self.assertFalse(validate_maze([["START"]]).is_valid)
        # Ragged rows
        self.assertFalse(
            validate_maze([["START", "EXIT"], ["PATH"]]).is_valid
        )
        # Invalid cell token
        self.assertFalse(
            validate_maze([["START", "LAVA"], ["PATH", "EXIT"]]).is_valid
        )
        # Missing START
        self.assertFalse(
            validate_maze([["PATH", "PATH"], ["PATH", "EXIT"]]).is_valid
        )
        # Missing EXIT
        self.assertFalse(
            validate_maze([["START", "PATH"], ["PATH", "PATH"]]).is_valid
        )
        # Duplicate START
        self.assertFalse(
            validate_maze([["START", "START"], ["PATH", "EXIT"]]).is_valid
        )
        # Duplicate EXIT
        self.assertFalse(
            validate_maze([["START", "EXIT"], ["PATH", "EXIT"]]).is_valid
        )
        # Disconnected START and EXIT
        self.assertFalse(
            validate_maze(
                [
                    ["START", "WALL", "EXIT"],
                    ["WALL", "WALL", "PATH"],
                    ["PATH", "PATH", "PATH"],
                ]
            ).is_valid
        )

    def test_08_backtracking_functionality(self):
        # Test pure full-grid CSP backtracking (use_backbone=False)
        cfg = CSPConfig(rows=8, cols=8, use_backbone=False, seed=7)
        csp = MazeCSP(cfg)
        result = csp.generate()
        self.assertTrue(result.success, result.message)
        self.assertGreater(result.stats.nodes_visited, 0)
        self.assertGreater(result.stats.constraint_checks, 0)

        # Force real backtracking on an unsatisfiable CSP
        unsat_cfg = CSPConfig(
            rows=3,
            cols=3,
            start_pos=(0, 0),
            exit_pos=(2, 2),
            min_wall_ratio=0.95,
            max_wall_ratio=1.0,
            use_backbone=False,
            max_search_steps=5000,
        )
        unsat_res = MazeCSP(unsat_cfg).generate()
        self.assertFalse(unsat_res.success)
        self.assertGreater(unsat_res.stats.constraint_violations, 0)

    def test_09_forward_checking_pruning_and_wipeout(self):
        # Assigning START must prune START from every other variable's domain
        csp = MazeCSP(CSPConfig(rows=5, cols=5, min_start_exit_distance=3, seed=5))
        trail = []
        csp.assignment[(0, 0)] = CellType.START
        csp._start_pos = (0, 0)
        ok = csp._forward_check((0, 0), CellType.START, trail)
        self.assertTrue(ok)
        self.assertGreater(csp.stats.forward_checks, 0)
        self.assertGreater(csp.stats.pruned_values, 0)

        # Every other cell must have lost START from its domain
        for var in csp.variables:
            if var != (0, 0):
                self.assertNotIn(CellType.START, csp.domains[var])

        # Nearby cell (0, 1) has Manhattan distance 1 < 3 -> EXIT must be pruned too
        self.assertNotIn(CellType.EXIT, csp.domains[(0, 1)])

        # Restore trail must undo every pruned value exactly
        csp._restore_trail(trail)
        for var in csp.variables:
            self.assertEqual(csp.domains[var], set(ALL_DOMAIN_VALUES))

        # Domain wipeout check: emptying a domain must return False
        wipe_csp = MazeCSP(CSPConfig(rows=3, cols=3, min_start_exit_distance=1))
        wipe_csp.domains[(0, 1)] = {CellType.START}
        wipe_trail = []
        wipe_csp.assignment[(0, 0)] = CellType.START
        wipe_csp._start_pos = (0, 0)
        self.assertFalse(wipe_csp._forward_check((0, 0), CellType.START, wipe_trail))
        self.assertGreater(wipe_csp.stats.constraint_violations, 0)

    def test_10_repeated_maze_generation(self):
        seen_grids = set()
        for seed in range(15):
            result = generate_maze(8, 8, difficulty="easy", seed=seed)
            self.assertTrue(result.success, f"Seed {seed} failed: {result.message}")
            self.assertTrue(validate_maze(result.grid).is_valid)
            signature = tuple(tuple(row) for row in result.grid)
            seen_grids.add(signature)

        # Ensure CSP generates genuinely diverse layouts across seeds
        self.assertGreater(len(seen_grids), 10)

    def test_11_ai_statistics_match_actual_grid(self):
        result = generate_maze(12, 12, difficulty="medium", seed=99)
        self.assertTrue(result.success)
        stats = get_ai_statistics(result)

        actual_walls = sum(
            1 for row in result.grid for cell in row if cell == CellType.WALL.value
        )
        actual_open = sum(
            1 for row in result.grid for cell in row if cell != CellType.WALL.value
        )
        bfs = solve_maze(result.grid, result.start_pos, result.exit_pos)

        self.assertEqual(stats["total_variables"], 144)
        self.assertEqual(stats["domain_size"], 4)
        self.assertGreater(stats["num_constraints"], 144)
        self.assertEqual(stats["total_wall_cells"], actual_walls)
        self.assertEqual(stats["total_open_cells"], actual_open)
        self.assertEqual(stats["solution_path_length"], bfs.steps)
        self.assertTrue(stats["success"])
        self.assertGreater(stats["forward_checks"], 0)

        summary = get_csp_summary(MazeCSP(CSPConfig(rows=12, cols=12)))
        self.assertEqual(summary["total_variables"], 144)
        self.assertEqual(summary["domain_size"], 4)

    def test_12_game_logic_traverses_bfs_solution(self):
        result = generate_maze(8, 8, difficulty="easy", seed=123)
        self.assertTrue(result.success)
        bfs = solve_maze(result.grid, result.start_pos, result.exit_pos)
        self.assertTrue(bfs.found)

        state = create_game_state(result.grid, result.start_pos, result.exit_pos)
        self.assertEqual(state.status, GameStatus.PLAYING)
        for prev, nxt in zip(bfs.path, bfs.path[1:]):
            delta = (nxt[0] - prev[0], nxt[1] - prev[1])
            direction = next(d for d in Direction if d.value == delta)
            self.assertIn(direction, get_valid_moves(state))
            self.assertTrue(move_player(state, direction))

        self.assertEqual(state.status, GameStatus.WON)
        self.assertEqual(state.moves, bfs.steps)
        self.assertFalse(move_player(state, Direction.UP))

        reset_game(state)
        self.assertEqual(state.status, GameStatus.PLAYING)
        self.assertEqual(state.moves, 0)
        self.assertEqual(state.player_pos, result.start_pos)


if __name__ == "__main__":
    unittest.main(verbosity=2)
