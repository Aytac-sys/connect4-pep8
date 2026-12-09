"""Connect 4 game logic (no web code here). Board: 6 rows x 7 columns, row 0 = top."""
import random
import time

ROWS, COLS = 6, 7
EMPTY, RED, YELLOW = 0, 1, 2
CENTER = 3
ORDER = [3, 2, 4, 1, 5, 0, 6]                  # center first (move ordering)
DIRECTIONS = [(0, 1), (1, 0), (1, 1), (-1, 1)]  # horizontal, vertical, diagonal down-right, diagonal up-right
WIN_SCORE = 100000
HARD_DEPTH = 5
INF = 10 ** 9
stats = {"nodes": 0}                           # counts positions checked by minimax


# ---------- board and rules ----------
def new_board():
    board = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            row.append(EMPTY)
        board.append(row)
    return board


def valid_moves(board):
    moves = []
    for c in ORDER:
        if board[0][c] == EMPTY:               # top cell empty = column not full
            moves.append(c)
    return moves


def drop(board, col, player):
    for r in range(ROWS - 1, -1, -1):          # look from the bottom up
        if board[r][col] == EMPTY:
            board[r][col] = player
            return r
    return -1                                  # column is full


def undo(board, r, c):
    board[r][c] = EMPTY


def walk(board, r, c, dr, dc, player):
    """Collect same-colour discs from (r, c) in ONE direction. Stops at the edge."""
    cells = []
    r += dr
    c += dc
    while 0 <= r < ROWS and 0 <= c < COLS and board[r][c] == player:
        cells.append([r, c])
        r += dr
        c += dc
    return cells


def check_win(board, r, c, player):
    """Check only the 4 lines through the last disc. Returns the winning cells or []."""
    for dr, dc in DIRECTIONS:
        line = [[r, c]] + walk(board, r, c, dr, dc, player) + walk(board, r, c, -dr, -dc, player)
        if len(line) >= 4:
            return line
    return []


def new_state(mode, level):
    return {"board": new_board(), "turn": RED, "mode": mode, "level": level,
            "count": 0, "over": False, "winner": 0, "cells": []}


def play(state, col):
    """Make one move for the player whose turn it is. Returns [row, col, player]."""
    if state["over"]:
        raise ValueError("The game is over")
    if not isinstance(col, int) or col < 0 or col >= COLS:
        raise ValueError("Column must be a number from 0 to 6")
    player = state["turn"]
    r = drop(state["board"], col, player)
    if r == -1:
        raise ValueError("This column is full")
    state["count"] += 1
    cells = check_win(state["board"], r, col, player)
    if cells:                                  # win is checked first
        state["over"], state["winner"], state["cells"] = True, player, cells
    elif state["count"] == ROWS * COLS:        # then draw: 42 moves and no winner
        state["over"] = True
    else:
        state["turn"] = 3 - player
    return [r, col, player]


# ---------- bots ----------
def easy_move(board):
    return random.choice(valid_moves(board))


def wins_with(board, col, player):
    r = drop(board, col, player)
    won = len(check_win(board, r, col, player)) > 0
    undo(board, r, col)
    return won


def medium_move(board, me, opp):
    moves = valid_moves(board)
    for col in moves:                          # 1) can I win now?
        if wins_with(board, col, me):
            return col
    for col in moves:                          # 2) must I block?
        if wins_with(board, col, opp):
            return col
    return moves[0]                            # 3) center-first


def make_windows():
    """All 69 groups of 4 cells in a line."""
    windows = []
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in DIRECTIONS:
                end_r, end_c = r + 3 * dr, c + 3 * dc
                if 0 <= end_r < ROWS and 0 <= end_c < COLS:
                    window = []
                    for i in range(4):
                        window.append((r + i * dr, c + i * dc))
                    windows.append(window)
    return windows


WINDOWS = make_windows()


def evaluate(board, me, opp):
    """Heuristic score of a position from the bot's point of view."""
    score = 0
    for r in range(ROWS):
        if board[r][CENTER] == me:
            score += 3                         # center column bonus
    for window in WINDOWS:
        mine = theirs = empty = 0
        for r, c in window:
            if board[r][c] == me:
                mine += 1
            elif board[r][c] == opp:
                theirs += 1
            else:
                empty += 1
        if mine == 3 and empty == 1:
            score += 5
        elif mine == 2 and empty == 2:
            score += 2
        if theirs == 3 and empty == 1:
            score -= 4
    return score


def minimax(board, depth, alpha, beta, maximizing, me, opp, prune):
    stats["nodes"] += 1
    moves = valid_moves(board)
    if not moves:
        return 0                               # draw
    if depth == 0:
        return evaluate(board, me, opp)
    player = me if maximizing else opp
    best = -INF if maximizing else INF
    for col in moves:
        r = drop(board, col, player)
        if check_win(board, r, col, player):
            # bigger 'depth' left = faster win/loss, so quick wins score higher
            score = WIN_SCORE + depth if maximizing else -(WIN_SCORE + depth)
        else:
            score = minimax(board, depth - 1, alpha, beta, not maximizing, me, opp, prune)
        undo(board, r, col)
        if maximizing:
            best = max(best, score)
            alpha = max(alpha, best)
        else:
            best = min(best, score)
            beta = min(beta, best)
        if prune and alpha >= beta:
            break                              # this branch cannot change the decision
    return best


def hard_move(board, me, opp, depth=HARD_DEPTH, prune=True):
    """Returns (best column, score of every column, positions checked)."""
    stats["nodes"] = 0
    scores = {}
    best_col, best_score = None, -INF
    for col in valid_moves(board):
        r = drop(board, col, me)
        if check_win(board, r, col, me):
            score = WIN_SCORE + depth
        else:
            score = minimax(board, depth - 1, -INF, INF, False, me, opp, prune)
        undo(board, r, col)
        scores[col] = score
        if score > best_score:                 # '>' keeps the first (most central) on ties
            best_col, best_score = col, score
    return best_col, scores, stats["nodes"]


def bot_choose(state):
    board = state["board"]
    if state["level"] == "easy":
        return easy_move(board), {}
    if state["level"] == "medium":
        return medium_move(board, YELLOW, RED), {}
    col, scores, nodes = hard_move(board, YELLOW, RED)
    return col, {"nodes": nodes, "scores": scores}


if __name__ == "__main__":                     # python game.py -> pruning and depth measurements
    b = new_board()
    for col in [3, 3, 4]:
        drop(b, col, RED if col == 3 else YELLOW)
    for depth, prune in [(4, False), (4, True), (5, True), (6, True)]:
        t = time.time()
        col, scores, nodes = hard_move(b, YELLOW, RED, depth, prune)
        print(f"depth={depth} pruning={prune}: column={col} positions={nodes} time={time.time() - t:.2f}s")
    print("scores:", scores)
