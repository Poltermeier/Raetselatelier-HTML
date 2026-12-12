from itertools import product
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from raetselkalender.feedback_ui import FeedbackUI
from raetselkalender.paired_maze import (
    BOARD_FORMS, DOWN, MAZE_FORMS, RANDOM_FORM, Board, MINOTAUR, MIRROR, RIGHT, UP, WAIT,
    PairedMaze, generate_maze,
    grid_neighbours, shortest_moves,
)
from raetselkalender.paired_maze_ui import PairedMazeUI


def open_board(width, height, *, wall=None):
    neighbours = [list(row) for row in grid_neighbours(width, height)]
    if wall:
        first, second = wall
        neighbours[first][neighbours[first].index(second)] = first
        neighbours[second][neighbours[second].index(first)] = second
    return Board(width, height, tuple(map(tuple, neighbours)))


class PairedMazeTests(unittest.TestCase):
    def test_minotaur_moves_horizontally_first_and_captures_as_soon_as_it_arrives(self):
        board = open_board(3, 3)
        maze = PairedMaze(MINOTAUR, (board,), (0, 8), (2,))
        self.assertEqual(maze.trace(maze.start, RIGHT), ((1, 8), (1, 7), (1, 4)))
        waiting = maze.trace((1, 4), WAIT)
        self.assertEqual(waiting, ((1, 4), (1, 1)))
        self.assertEqual(maze.result(waiting[-1]), "caught")

    def test_minotaur_uses_vertical_step_behind_wall_and_can_capture_on_exit(self):
        board = open_board(3, 3, wall=(7, 8))
        maze = PairedMaze(MINOTAUR, (board,), (0, 8), (1,))
        self.assertEqual(maze.trace(maze.start, RIGHT), ((1, 8), (1, 5), (1, 4)))
        self.assertEqual(maze.result(maze.trace((0, 2), RIGHT)[-1]), "caught")
        self.assertEqual(maze.result(maze.trace((0, 8), RIGHT)[-1]), "won")

    def test_mirror_moves_each_piece_independently_and_requires_both_goals(self):
        left = open_board(2, 2, wall=(0, 1))
        right = open_board(2, 2)
        maze = PairedMaze(MIRROR, (left, right), (0, 1), (2, 0))
        self.assertEqual(maze.trace(maze.start, RIGHT), ((0, 0),))
        self.assertIsNone(maze.result((0, 0)))
        self.assertEqual(maze.trace(maze.start, UP), ())
        self.assertEqual(maze.trace(maze.start, WAIT), ())
        self.assertEqual(maze.result((2, 0)), "won")

    def test_generated_mazes_have_seeded_solutions_in_both_difficulties(self):
        for variant, difficulty in product((MINOTAUR, MIRROR), ("mittel", "schwer")):
            with self.subTest(variant=variant, difficulty=difficulty):
                examples = [generate_maze(variant, seed, difficulty) for seed in (0, 41, -73)]
                self.assertEqual(len({example.view["maze"] for example in examples}), 3)
                self.assertEqual(examples[0].view, generate_maze(variant, 0, difficulty).view)
                for puzzle in examples:
                    maze = puzzle.view["maze"]
                    route = shortest_moves(maze)
                    self.assertEqual(len(route), puzzle.analysis["shortest_moves"])
                    self.assertEqual(tuple(puzzle.solution.values()), route)
                    state = maze.start
                    for action in route:
                        self.assertIsNone(maze.result(state))
                        state = maze.trace(state, action)[-1]
                    self.assertEqual(maze.result(state), "won")
                    if variant == MINOTAUR:
                        row, col = divmod(maze.goals[0], maze.boards[0].width)
                        self.assertTrue(row in (0, maze.boards[0].height - 1)
                                        or col in (0, maze.boards[0].width - 1))


    def test_each_maze_type_has_three_playable_and_structurally_different_forms(self):
        for variant, difficulty in product((MINOTAUR, MIRROR), ("mittel", "schwer")):
            with self.subTest(variant=variant, difficulty=difficulty):
                dimensions = set()
                for form in MAZE_FORMS:
                    puzzle = generate_maze(variant, 0, difficulty, form=form)
                    maze = puzzle.view["maze"]
                    self.assertEqual(puzzle.view["form"], form)
                    self.assertEqual(len(shortest_moves(maze)), puzzle.analysis["shortest_moves"])
                    first = maze.boards[0]
                    dimensions.add((first.width, first.height))
                    if form == "Kammern":
                        _, _, _, rooms = BOARD_FORMS[variant][form][difficulty == "schwer"]
                        for board in maze.boards:
                            open_rooms = sum(
                                board.step(i, RIGHT) == i + 1
                                and board.step(i, DOWN) == i + board.width
                                and board.step(i + 1, DOWN) == i + board.width + 1
                                and board.step(i + board.width, RIGHT) == i + board.width + 1
                                for i in range(board.width * (board.height - 1))
                                if i % board.width < board.width - 1
                            )
                            self.assertGreaterEqual(open_rooms, rooms)
                self.assertEqual(len(dimensions), 3)

    def test_random_form_is_seeded_and_uses_each_form(self):
        forms = set()
        for seed in range(12):
            puzzle = generate_maze(MINOTAUR, seed, "mittel", form=RANDOM_FORM)
            form = puzzle.view["form"]
            forms.add(form)
            self.assertEqual(puzzle.view, generate_maze(MINOTAUR, seed, "mittel", form=form).view)
        self.assertEqual(forms, set(MAZE_FORMS))

    def test_completion_popup_waits_for_the_played_route_to_finish(self):
        for variant in (MINOTAUR, MIRROR):
            with self.subTest(variant=variant):
                puzzle = generate_maze(variant, 42, "mittel")
                maze = puzzle.view["maze"]
                ui = FeedbackUI()
                ui.puzzle = puzzle
                ui.maze_game = maze
                ui.maze_caption = 1
                ui.maze_state = maze.start
                ui.maze_history = [maze.start]
                ui.maze_frames = []
                ui.maze_action_buttons = {}
                ui.maze_undo_button = Mock()
                ui.maze_restart_button = Mock()
                ui.solution_button = Mock()
                ui.canvas = Mock()
                ui.status = Mock()
                ui.busy = False
                ui.showing_solution = False
                ui.success_visible = ui.success_dismissed = ui.celebrated = False
                ui.cancel_validation = Mock()
                ui.dismiss_error = Mock()
                ui.stop_confetti = Mock()
                ui.start_confetti = Mock()
                ui.board_holder = SimpleNamespace(winfo_width=lambda: 600)
                ui.success_panel = Mock()
                ui.success_heading = Mock()
                ui.success_explanation = Mock()
                ui.success_continue_button = Mock()
                ui.victory_sound = Mock()
                ui.preferences = {"volume": .5}

                for action in puzzle.solution.values():
                    ui.maze_state = maze.trace(ui.maze_state, action)[-1]
                    ui.maze_history.append(ui.maze_state)
                    ui.maze_frames = [ui.maze_state]
                    PairedMazeUI.update_maze_status(ui)
                    ui.success_panel.place.assert_not_called()
                    ui.maze_frames.clear()
                    if maze.result(ui.maze_state) is None:
                        PairedMazeUI.update_maze_status(ui)
                        ui.success_panel.place.assert_not_called()

                ui.showing_solution = True
                PairedMazeUI.update_maze_status(ui)
                ui.success_panel.place.assert_not_called()

                ui.showing_solution = False
                PairedMazeUI.update_maze_status(ui)
                self.assertTrue(ui.success_visible)
                ui.dismiss_success()
                PairedMazeUI.update_maze_status(ui)
                ui.success_panel.place.assert_called_once()
                ui.start_confetti.assert_called_once()
