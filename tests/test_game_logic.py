"""
tests/test_game_logic.py
========================
Automated Phase 3 test suite covering gameplay mechanics, error handling,
and state transitions:
  1. Player moves upward.
  2. Player moves downward.
  3. Player moves left.
  4. Player moves right.
  5. Player cannot enter walls.
  6. Player cannot cross maze boundaries.
  7. Move counter updates correctly (and ignores invalid moves).
  8. Reset returns player to START and resets counters.
  9. New Maze generates a different maze.
  10. Difficulty selection creates 8x8, 12x12, and 16x16 games.
  11. Reaching EXIT triggers victory (WON).
  12. Player cannot move after winning.
  13. Error handling for missing maze, invalid coords, invalid direction.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from game_logic import (
    Direction,
    GameStatus,
    check_victory,
    create_game_state,
    get_game_statistics,
    initialize_game,
    move_player,
    reset_game,
)


def _open_3x3_state(start=(1, 1), exit_pos=(0, 2)):
    """Create a predictable 3x3 maze with START at the center by default."""
    grid = [["PATH" for _ in range(3)] for _ in range(3)]
    grid[start[0]][start[1]] = "START"
    grid[exit_pos[0]][exit_pos[1]] = "EXIT"
    return create_game_state(grid, start, exit_pos, difficulty="EASY")


class TestGameMechanics(unittest.TestCase):
    """Tests for all Phase 3 gameplay rules and error checks."""

    def test_01_move_up(self):
        state = _open_3x3_state()
        self.assertTrue(move_player(state, Direction.UP))
        self.assertEqual(state.player_pos, (0, 1))
        self.assertEqual(state.moves, 1)

    def test_02_move_down(self):
        state = _open_3x3_state()
        self.assertTrue(move_player(state, Direction.DOWN))
        self.assertEqual(state.player_pos, (2, 1))
        self.assertEqual(state.moves, 1)

    def test_03_move_left(self):
        state = _open_3x3_state()
        self.assertTrue(move_player(state, Direction.LEFT))
        self.assertEqual(state.player_pos, (1, 0))
        self.assertEqual(state.moves, 1)

    def test_04_move_right(self):
        state = _open_3x3_state()
        self.assertTrue(move_player(state, "RIGHT"))  # also tests string direction
        self.assertEqual(state.player_pos, (1, 2))
        self.assertEqual(state.moves, 1)

    def test_05_cannot_enter_wall(self):
        grid = [
            ["START", "WALL", "EXIT"],
            ["PATH", "PATH", "PATH"],
            ["WALL", "PATH", "PATH"],
        ]
        state = create_game_state(grid, (0, 0), (0, 2))
        self.assertFalse(move_player(state, Direction.RIGHT))
        self.assertEqual(state.player_pos, (0, 0))
        self.assertEqual(state.moves, 0)
        self.assertIn("wall", state.last_message.lower())

    def test_06_cannot_cross_boundaries(self):
        state = _open_3x3_state(start=(0, 0), exit_pos=(2, 2))
        self.assertFalse(move_player(state, Direction.UP))
        self.assertEqual(state.player_pos, (0, 0))
        self.assertFalse(move_player(state, Direction.LEFT))
        self.assertEqual(state.player_pos, (0, 0))
        self.assertEqual(state.moves, 0)

        # Move to bottom-right edge-adjacent and verify bottom/right boundaries
        state2 = _open_3x3_state(start=(2, 2), exit_pos=(0, 0))
        self.assertFalse(move_player(state2, Direction.DOWN))
        self.assertFalse(move_player(state2, Direction.RIGHT))
        self.assertEqual(state2.player_pos, (2, 2))
        self.assertEqual(state2.moves, 0)

    def test_07_move_counter_and_visited_cells(self):
        state = _open_3x3_state(start=(1, 1), exit_pos=(0, 2))
        self.assertEqual(state.moves, 0)
        self.assertEqual(len(state.visited_cells), 1)

        self.assertTrue(move_player(state, Direction.LEFT))   # (1, 0)
        self.assertTrue(move_player(state, Direction.RIGHT))  # back to (1, 1)
        self.assertFalse(move_player(state, "DIAGONAL"))      # invalid direction
        self.assertEqual(state.moves, 2)
        self.assertEqual(len(state.visited_cells), 2)

        stats = get_game_statistics(state)
        self.assertEqual(stats["moves"], 2)
        self.assertEqual(stats["visited_cells"], 2)
        self.assertEqual(stats["status"], GameStatus.PLAYING.value)

    def test_08_reset_returns_player_to_start(self):
        state = _open_3x3_state(start=(1, 1), exit_pos=(0, 2))
        original_grid = state.grid
        move_player(state, Direction.LEFT)
        move_player(state, Direction.DOWN)
        self.assertEqual(state.moves, 2)

        self.assertTrue(reset_game(state))
        self.assertEqual(state.player_pos, (1, 1))
        self.assertEqual(state.moves, 0)
        self.assertEqual(state.visited_cells, {(1, 1)})
        self.assertEqual(state.status, GameStatus.PLAYING)
        self.assertEqual(state.grid, original_grid)

    def test_09_new_maze_generates_different_maze(self):
        game1 = initialize_game(difficulty="EASY")
        game2 = initialize_game(difficulty="EASY", avoid_grid=game1.grid)
        self.assertNotEqual(game1.grid, game2.grid)
        self.assertEqual(game2.status, GameStatus.PLAYING)
        self.assertEqual(game2.moves, 0)

    def test_10_difficulty_selection_sizes(self):
        easy = initialize_game(difficulty="EASY", seed=1)
        medium = initialize_game(difficulty="MEDIUM", seed=2)
        hard = initialize_game(difficulty="HARD", seed=3)

        self.assertEqual((easy.rows, easy.cols, easy.difficulty), (8, 8, "EASY"))
        self.assertEqual((medium.rows, medium.cols, medium.difficulty), (12, 12, "MEDIUM"))
        self.assertEqual((hard.rows, hard.cols, hard.difficulty), (16, 16, "HARD"))

        with self.assertRaises(ValueError):
            initialize_game(difficulty="IMPOSSIBLE")

    def test_11_reaching_exit_triggers_victory(self):
        state = _open_3x3_state(start=(0, 0), exit_pos=(0, 2))
        self.assertFalse(check_victory(state))
        self.assertTrue(move_player(state, Direction.RIGHT))
        self.assertEqual(state.status, GameStatus.PLAYING)
        self.assertTrue(move_player(state, Direction.RIGHT))
        self.assertTrue(check_victory(state))
        self.assertEqual(state.status, GameStatus.WON)
        self.assertEqual(state.moves, 2)

    def test_12_cannot_move_after_winning(self):
        state = _open_3x3_state(start=(0, 0), exit_pos=(0, 1))
        self.assertTrue(move_player(state, Direction.RIGHT))
        self.assertEqual(state.status, GameStatus.WON)

        self.assertFalse(move_player(state, Direction.LEFT))
        self.assertFalse(move_player(state, Direction.DOWN))
        self.assertEqual(state.player_pos, (0, 1))
        self.assertEqual(state.moves, 1)

    def test_13_error_handling(self):
        # Missing maze
        self.assertFalse(move_player(None, Direction.UP))
        self.assertFalse(reset_game(None))
        self.assertFalse(check_victory(None))
        self.assertEqual(get_game_statistics(None)["status"], "NO_GAME")

        # Empty grid / missing START or EXIT
        with self.assertRaises(ValueError):
            create_game_state([], (0, 0), (1, 1))
        with self.assertRaises(ValueError):
            create_game_state([["PATH", "EXIT"], ["PATH", "PATH"]], (0, 0), (0, 1))

        # Invalid player coordinate
        state = _open_3x3_state()
        state.player_pos = (99, 99)
        self.assertFalse(move_player(state, Direction.UP))
        self.assertIn("invalid", state.last_message.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
