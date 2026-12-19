"""
tests/test_phase5_ai_integration.py
===================================
Automated Phase 5 test suite verifying AI integration:
  1. AI Solve on an easy (8x8) maze.
  2. AI Solve on a medium (12x12) maze.
  3. AI Solve on a hard (16x16) maze.
  4. Solution path reaches EXIT.
  5. Solution path never passes through WALL cells (4-directional only).
  6. Hint gives the exact next move (Current, Recommended, Next).
  7. Hint updates correctly after player movement (on-path and off-path).
  8. BFS statistics reflect real solver counts & timing.
  9. CSP statistics reflect real generation metrics & timing.
 10. Solution never mutates the original maze data.
 11. Manual gameplay + Watch AI Solve step traversal reaches EXIT (WON).
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from csp_engine import CellType, get_ai_statistics
from game_logic import (
    Direction,
    GameStatus,
    create_game_state,
    initialize_game,
    move_player,
    reset_game,
)
from maze_solver import get_bfs_statistics, get_next_hint, solve_maze


def _assert_clean_solution_path(tc: unittest.TestCase, state, bfs):
    """Verify BFS path starts at START, ends at EXIT, and avoids all WALLs."""
    tc.assertTrue(bfs.found, bfs.message)
    tc.assertEqual(bfs.path[0], state.start_pos)
    tc.assertEqual(bfs.path[-1], state.exit_pos)
    tc.assertEqual(bfs.steps, len(bfs.path) - 1)
    for (r1, c1), (r2, c2) in zip(bfs.path, bfs.path[1:]):
        tc.assertEqual(abs(r1 - r2) + abs(c1 - c2), 1)
        tc.assertNotEqual(state.grid[r2][c2], CellType.WALL.value)


class TestPhase5AIIntegration(unittest.TestCase):
    """End-to-end verification of Phase 5 AI Solve, Hint, Playback, and Stats."""

    def test_01_ai_solve_easy_maze(self):
        state = initialize_game("EASY", seed=11)
        original = state.grid
        bfs = solve_maze(state.grid, state.start_pos, state.exit_pos)
        _assert_clean_solution_path(self, state, bfs)
        # Original maze must never be overwritten
        self.assertEqual(state.grid, original)

    def test_02_ai_solve_medium_maze(self):
        state = initialize_game("MEDIUM", seed=22)
        bfs = solve_maze(state.grid, state.start_pos, state.exit_pos)
        _assert_clean_solution_path(self, state, bfs)

    def test_03_ai_solve_hard_maze(self):
        state = initialize_game("HARD", seed=33)
        bfs = solve_maze(state.grid, state.start_pos, state.exit_pos)
        _assert_clean_solution_path(self, state, bfs)

    def test_04_hint_matches_exact_next_move_on_cached_path(self):
        grid = [
            ["START", "PATH", "PATH", "EXIT"],
            ["WALL", "WALL", "PATH", "WALL"],
        ]
        state = create_game_state(grid, (0, 0), (0, 3))
        bfs = solve_maze(state.grid, state.start_pos, state.exit_pos)
        hint = get_next_hint(state.grid, (0, 0), (0, 3), cached_path=bfs.path)

        self.assertTrue(hint.found)
        self.assertTrue(hint.on_cached_path)
        self.assertEqual(hint.current_pos, (0, 0))
        self.assertEqual(hint.direction, "RIGHT")
        self.assertEqual(hint.next_pos, (0, 1))
        self.assertEqual(hint.remaining_steps, 3)
        self.assertIn("Current Position: (0, 0)", hint.message)
        self.assertIn("Recommended Move: RIGHT", hint.message)
        self.assertIn("Next Position: (0, 1)", hint.message)

    def test_05_hint_updates_after_on_path_and_off_path_moves(self):
        grid = [
            ["START", "PATH", "EXIT"],
            ["PATH", "WALL", "PATH"],
            ["PATH", "PATH", "PATH"],
        ]
        state = create_game_state(grid, (0, 0), (0, 2))
        cached_bfs = solve_maze(state.grid, state.start_pos, state.exit_pos)
        self.assertEqual(cached_bfs.path, ((0, 0), (0, 1), (0, 2)))

        # Move off the shortest path: DOWN to (1, 0)
        self.assertTrue(move_player(state, Direction.DOWN))
        hint = get_next_hint(
            state.grid, state.player_pos, state.exit_pos, cached_path=cached_bfs.path
        )
        self.assertTrue(hint.found)
        self.assertFalse(hint.on_cached_path)  # recomputed via fresh BFS
        self.assertEqual(hint.current_pos, (1, 0))
        self.assertIn(hint.direction, ("UP", "DOWN"))
        self.assertIsNotNone(hint.bfs_result)

        # Move right back to START (0, 0) -> on cached path again
        self.assertTrue(move_player(state, Direction.UP))
        hint2 = get_next_hint(
            state.grid, state.player_pos, state.exit_pos, cached_path=cached_bfs.path
        )
        self.assertTrue(hint2.on_cached_path)
        self.assertEqual(hint2.direction, "RIGHT")
        self.assertEqual(hint2.next_pos, (0, 1))

    def test_06_bfs_and_csp_statistics_are_real(self):
        state = initialize_game("MEDIUM", seed=55)
        csp_stats = get_ai_statistics(state.csp_result)
        self.assertEqual(csp_stats["total_variables"], 144)
        self.assertEqual(csp_stats["domain_size"], 4)
        self.assertGreater(csp_stats["num_constraints"], 144)
        self.assertGreater(csp_stats["forward_checks"], 0)
        self.assertGreaterEqual(csp_stats["elapsed_ms"], 0.0)
        self.assertTrue(csp_stats["success"])

        bfs = solve_maze(state.grid, state.start_pos, state.exit_pos)
        bfs_stats = get_bfs_statistics(bfs, from_cache=False)
        self.assertTrue(bfs_stats["found"])
        self.assertGreaterEqual(bfs_stats["visited_nodes"], bfs_stats["nodes_explored"])
        self.assertEqual(bfs_stats["solution_path_length"], bfs.steps)
        self.assertGreaterEqual(bfs_stats["elapsed_ms"], 0.0)
        self.assertEqual(bfs_stats["status"], "SHORTEST PATH FOUND")
        self.assertFalse(bfs_stats["from_cache"])

        cached_stats = get_bfs_statistics(bfs, from_cache=True)
        self.assertTrue(cached_stats["from_cache"])

    def test_07_step_by_step_ai_playback_reaches_exit(self):
        state = initialize_game("EASY", seed=77)
        bfs = solve_maze(state.grid, state.start_pos, state.exit_pos)
        self.assertTrue(bfs.found)

        for prev, nxt in zip(bfs.path, bfs.path[1:]):
            delta = (nxt[0] - prev[0], nxt[1] - prev[1])
            direction = next(d for d in Direction if d.value == delta)
            self.assertTrue(move_player(state, direction))

        self.assertEqual(state.status, GameStatus.WON)
        self.assertEqual(state.moves, bfs.steps)
        self.assertEqual(state.player_pos, state.exit_pos)

        # Reset returns cleanly without modifying grid
        grid_copy = state.grid
        self.assertTrue(reset_game(state))
        self.assertEqual(state.status, GameStatus.PLAYING)
        self.assertEqual(state.player_pos, state.start_pos)
        self.assertEqual(state.grid, grid_copy)

    def test_08_hint_at_exit_and_unsolvable_maze(self):
        unsolvable = [
            ["START", "WALL", "EXIT"],
            ["WALL", "WALL", "WALL"],
            ["PATH", "PATH", "PATH"],
        ]
        bfs = solve_maze(unsolvable, (0, 0), (0, 2))
        self.assertFalse(bfs.found)
        self.assertEqual(bfs.steps, 0)
        stats = get_bfs_statistics(bfs)
        self.assertEqual(stats["status"], "NO PATH FOUND")

        # Hint when already at EXIT must report found=False gracefully
        at_exit = get_next_hint(unsolvable, (0, 2), (0, 2))
        self.assertFalse(at_exit.found)
        self.assertEqual(at_exit.remaining_steps, 0)

        # Hint from boxed-in START must report no valid hint gracefully
        boxed = get_next_hint(unsolvable, (0, 0), (0, 2))
        self.assertFalse(boxed.found)


if __name__ == "__main__":
    unittest.main(verbosity=2)
