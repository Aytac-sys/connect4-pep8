"""Connect 4 rules, computer players and a console version of the game.

The module contains no web-server code. The public functions are kept
compatible with the original server and test suite. Run it as a script
to play in the terminal, or add --benchmark to compare search depths.
"""

import random
import sys
import time
from typing import TypeAlias


Board: TypeAlias = list[list[int]]
Move: TypeAlias = list[int]
State: TypeAlias = dict[str, object]

ROWS = 6
COLUMNS = 7
WIN_LENGTH = 4

EMPTY = 0
RED = 1
YELLOW = 2

CENTER_COLUMN = COLUMNS // 2
MOVE_ORDER = [
    CENTER_COLUMN,
    CENTER_COLUMN - 1,
    CENTER_COLUMN + 1,
    CENTER_COLUMN - 2,
    CENTER_COLUMN + 2,
    0,
    COLUMNS - 1,
]
DIRECTIONS = [
    (0, 1),
    (1, 0),
    (1, 1),
    (-1, 1),
]

INVALID_ROW = -1
STATS_KEY = "nodes"
WIN_SCORE = 100_000
HARD_DEPTH = 5
INFINITY = 10**9

CENTER_BONUS = 3
THREE_IN_A_ROW_SCORE = 5
TWO_IN_A_ROW_SCORE = 2
OPPONENT_THREAT_PENALTY = 4

# A window is "three in a row" when one slot short of a win.
THREE_IN_A_ROW = WIN_LENGTH - 1
TWO_IN_A_ROW = WIN_LENGTH - 2
ONE_EMPTY = WIN_LENGTH - THREE_IN_A_ROW
TWO_EMPTY = WIN_LENGTH - TWO_IN_A_ROW

MODE_BOT = "bot"
MODE_TWO = "two"
LEVEL_EASY = "easy"
LEVEL_MEDIUM = "medium"
LEVEL_HARD = "hard"
HUMAN = "human"

BENCHMARK_FLAG = "--benchmark"
BENCHMARK_OPENING = (
    (CENTER_COLUMN, RED),
    (CENTER_COLUMN, RED),
    (CENTER_COLUMN + 1, YELLOW),
)
BENCHMARK_SETTINGS = ((4, False), (4, True), (5, True), (6, True))

PIECE_SYMBOLS = {EMPTY: ".", RED: "R", YELLOW: "Y"}
PLAYER_NAMES = {RED: "Red", YELLOW: "Yellow"}
COLUMN_LABEL_OFFSET = 1


def new_board() -> Board:
    """Create an empty board with the standard Connect 4 dimensions."""
    return [[EMPTY for _ in range(COLUMNS)] for _ in range(ROWS)]


def valid_moves(board: Board) -> list[int]:
    """Return available columns, preferring moves near the centre."""
    return [
        column
        for column in MOVE_ORDER
        if board[0][column] == EMPTY
    ]


def drop(board: Board, col: int, player: int) -> int:
    """Drop a piece into a column and return its row, or INVALID_ROW."""
    for row in range(ROWS - 1, -1, -1):
        if board[row][col] == EMPTY:
            board[row][col] = player
            return row
    return INVALID_ROW


def undo(board: Board, row: int, column: int) -> None:
    """Remove a piece from the specified board position."""
    board[row][column] = EMPTY


def walk(
    board: Board,
    row: int,
    column: int,
    row_step: int,
    column_step: int,
    player: int,
) -> list[list[int]]:
    """Collect matching pieces in one direction.

    Stop at the board edge or a different piece.
    """
    cells = []
    row += row_step
    column += column_step

    while (
        0 <= row < ROWS
        and 0 <= column < COLUMNS
        and board[row][column] == player
    ):
        cells.append([row, column])
        row += row_step
        column += column_step

    return cells


def check_win(
    board: Board,
    row: int,
    column: int,
    player: int,
) -> list[list[int]]:
    """Return the winning line through the latest piece.

    Return an empty list when the move does not complete a win.
    """
    for row_step, column_step in DIRECTIONS:
        line = (
            [[row, column]]
            + walk(
                board,
                row,
                column,
                row_step,
                column_step,
                player,
            )
            + walk(
                board,
                row,
                column,
                -row_step,
                -column_step,
                player,
            )
        )
        if len(line) >= WIN_LENGTH:
            return line

    return []


def new_state(mode: str, level: str) -> State:
    """Create a fresh game state for the selected mode and bot level."""
    return {
        "board": new_board(),
        "turn": RED,
        "mode": mode,
        "level": level,
        "count": 0,
        "over": False,
        "winner": EMPTY,
        "cells": [],
    }


def play(state: State, col: int) -> Move:
    """Apply the current player's move.

    Return the row, column, and player as a three-item list.
    """
    if state["over"]:
        raise ValueError("The game is over")

    if not isinstance(col, int) or not 0 <= col < COLUMNS:
        raise ValueError(
            f"Column must be a number from 0 to {COLUMNS - 1}"
        )

    board = state["board"]
    player = state["turn"]
    row = drop(board, col, player)

    if row == INVALID_ROW:
        raise ValueError("This column is full")

    state["count"] += 1
    winning_cells = check_win(board, row, col, player)

    if winning_cells:
        state["over"] = True
        state["winner"] = player
        state["cells"] = winning_cells
    elif is_board_full(state):
        state["over"] = True
    else:
        state["turn"] = YELLOW if player == RED else RED

    return [row, col, player]


def easy_move(board: Board) -> int:
    """Choose a random legal move."""
    return random.choice(valid_moves(board))


def wins_with(board: Board, col: int, player: int) -> bool:
    """Check whether a player can win by moving in the given column."""
    row = drop(board, col, player)
    if row == INVALID_ROW:
        return False

    won = bool(check_win(board, row, col, player))
    undo(board, row, col)
    return won


def medium_move(board: Board, me: int, opp: int) -> int:
    """Choose a tactical move for the medium-level bot.

    Win immediately, block an opponent, or choose the first legal move.
    """
    moves = valid_moves(board)

    for column in moves:
        if wins_with(board, column, me):
            return column

    for column in moves:
        if wins_with(board, column, opp):
            return column

    return moves[0]


def make_windows() -> list[list[tuple[int, int]]]:
    """Build every possible group of four connected board positions."""
    windows = []

    for row in range(ROWS):
        for column in range(COLUMNS):
            for row_step, column_step in DIRECTIONS:
                end_row = row + (WIN_LENGTH - 1) * row_step
                end_column = column + (WIN_LENGTH - 1) * column_step

                if not (
                    0 <= end_row < ROWS
                    and 0 <= end_column < COLUMNS
                ):
                    continue

                window = [
                    (
                        row + offset * row_step,
                        column + offset * column_step,
                    )
                    for offset in range(WIN_LENGTH)
                ]
                windows.append(window)

    return windows


WINDOWS = make_windows()


def count_window(
    board: Board,
    window: list[tuple[int, int]],
    me: int,
    opp: int,
) -> tuple[int, int, int]:
    """Count my pieces, opponent pieces and empty cells in a window."""
    pieces = [board[row][column] for row, column in window]
    return pieces.count(me), pieces.count(opp), pieces.count(EMPTY)


def evaluate(board: Board, me: int, opp: int) -> int:
    """Score a board position from the computer player's perspective."""
    score = sum(
        CENTER_BONUS
        for row in range(ROWS)
        if board[row][CENTER_COLUMN] == me
    )

    for window in WINDOWS:
        mine, theirs, empty = count_window(board, window, me, opp)

        if mine == THREE_IN_A_ROW and empty == ONE_EMPTY:
            score += THREE_IN_A_ROW_SCORE
        elif mine == TWO_IN_A_ROW and empty == TWO_EMPTY:
            score += TWO_IN_A_ROW_SCORE

        if theirs == THREE_IN_A_ROW and empty == ONE_EMPTY:
            score -= OPPONENT_THREAT_PENALTY

    return score


def minimax(
    board: Board,
    depth: int,
    alpha: int,
    beta: int,
    maximizing: bool,
    me: int,
    opp: int,
    prune: bool,
    node_counter: dict[str, int],
) -> int:
    """Evaluate future moves using minimax.

    Alpha-beta pruning skips branches that cannot affect the result.
    """
    node_counter[STATS_KEY] += 1
    moves = valid_moves(board)

    if not moves:
        return 0
    if depth == 0:
        return evaluate(board, me, opp)

    player = me if maximizing else opp
    best_score = -INFINITY if maximizing else INFINITY

    for column in moves:
        row = drop(board, column, player)

        if check_win(board, row, column, player):
            score = WIN_SCORE + depth
            if not maximizing:
                score = -score
        else:
            score = minimax(
                board,
                depth - 1,
                alpha,
                beta,
                not maximizing,
                me,
                opp,
                prune,
                node_counter,
            )

        undo(board, row, column)

        if maximizing:
            best_score = max(best_score, score)
            alpha = max(alpha, best_score)
        else:
            best_score = min(best_score, score)
            beta = min(beta, best_score)

        if prune and alpha >= beta:
            break

    return best_score


def hard_move(
    board: Board,
    me: int,
    opp: int,
    depth: int = HARD_DEPTH,
    prune: bool = True,
) -> tuple[int | None, dict[int, int], int]:
    """Find the best move with the hard-level search.

    Return the best column, all move scores, and visited positions.
    """
    node_counter = {STATS_KEY: 0}
    scores = {}
    best_column = None
    best_score = -INFINITY

    for column in valid_moves(board):
        row = drop(board, column, me)

        if check_win(board, row, column, me):
            score = WIN_SCORE + depth
        else:
            score = minimax(
                board,
                depth - 1,
                -INFINITY,
                INFINITY,
                False,
                me,
                opp,
                prune,
                node_counter,
            )

        undo(board, row, column)
        scores[column] = score

        # Keep the first, most central move when scores are tied.
        if score > best_score:
            best_column = column
            best_score = score

    return best_column, scores, node_counter[STATS_KEY]


def bot_choose(state: State) -> tuple[int, dict[str, object]]:
    """Choose a bot move and return optional search statistics."""
    board = state["board"]
    level = state["level"]

    if level == LEVEL_EASY:
        return easy_move(board), {}

    if level == LEVEL_MEDIUM:
        return medium_move(board, YELLOW, RED), {}

    column, scores, nodes = hard_move(board, YELLOW, RED)
    return column, {STATS_KEY: nodes, "scores": scores}


def run_benchmark() -> None:
    """Run a search-depth comparison for the hard-level bot."""
    board = new_board()

    for column, player in BENCHMARK_OPENING:
        drop(board, column, player)

    for depth, prune in BENCHMARK_SETTINGS:
        started_at = time.time()
        column, scores, nodes = hard_move(
            board,
            YELLOW,
            RED,
            depth,
            prune,
        )
        elapsed = time.time() - started_at
        print(
            f"depth={depth} pruning={prune}: "
            f"column={column} positions={nodes} time={elapsed:.2f}s"
        )

    print("scores:", scores)


def format_board(board: Board) -> str:
    """Return the board as text with column numbers on top."""
    labels = " ".join(
        str(column + COLUMN_LABEL_OFFSET) for column in range(COLUMNS)
    )
    rows = [
        " ".join(PIECE_SYMBOLS[cell] for cell in row)
        for row in board
    ]
    return "\n".join([labels] + rows)


def is_board_full(state: State) -> bool:
    """Return True when every cell of the board has a piece."""
    return state["count"] == ROWS * COLUMNS


def get_player_move(player: int) -> int:
    """Ask until the player types a valid column; return it 0-based.

    Letters, empty lines and numbers outside the board are rejected.
    """
    prompt = (
        f"{PLAYER_NAMES[player]}, choose a column "
        f"({COLUMN_LABEL_OFFSET}-{COLUMNS}): "
    )
    while True:
        text = input(prompt).strip()
        if text.isdigit():
            column = int(text) - COLUMN_LABEL_OFFSET
            if 0 <= column < COLUMNS:
                return column
        print(f"Please type a number from {COLUMN_LABEL_OFFSET} "
              f"to {COLUMNS}.")


def human_turn(state: State) -> None:
    """Keep asking the current player until the move is accepted."""
    while True:
        column = get_player_move(state["turn"])
        try:
            play(state, column)
            return
        except ValueError as error:
            # play() rejects moves such as a full column.
            print(error)


def bot_turn(state: State) -> None:
    """Let the computer choose and play its move."""
    column, _ = bot_choose(state)
    play(state, column)
    print(f"Computer plays column {column + COLUMN_LABEL_OFFSET}.")


def choose_opponent() -> str:
    """Ask who Red plays against and return HUMAN or a bot level."""
    options = (HUMAN, LEVEL_EASY, LEVEL_MEDIUM, LEVEL_HARD)
    prompt = f"Opponent ({', '.join(options)}): "
    while True:
        answer = input(prompt).strip().lower()
        if answer in options:
            return answer
        print("Please choose one of the listed options.")


def announce_result(state: State) -> None:
    """Print the final board and who won, or that it is a draw."""
    print(format_board(state["board"]))
    if state["winner"] == EMPTY:
        print("The board is full. It is a draw.")
    else:
        print(f"{PLAYER_NAMES[state['winner']]} wins!")


def play_console_game() -> None:
    """Play one full game in the terminal."""
    opponent = choose_opponent()
    if opponent == HUMAN:
        state = new_state(MODE_TWO, LEVEL_EASY)
    else:
        state = new_state(MODE_BOT, opponent)

    while not state["over"]:
        print(format_board(state["board"]))
        if state["mode"] == MODE_BOT and state["turn"] == YELLOW:
            bot_turn(state)
        else:
            human_turn(state)

    announce_result(state)


def main(argv: list[str] | None = None) -> None:
    """Start the console game, or the benchmark with --benchmark."""
    args = sys.argv[1:] if argv is None else argv
    if BENCHMARK_FLAG in args:
        run_benchmark()
    else:
        play_console_game()


if __name__ == "__main__":
    main()
