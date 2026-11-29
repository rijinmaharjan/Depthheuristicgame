"""
Connect Four AI — Module B: Depth-Limited Heuristic
====================================================

A 6x7 Connect Four engine with:
  * Minimax search with optional Alpha-Beta pruning (toggle via `use_pruning`)
  * A depth limit, with a strategic heuristic evaluation at the cut-off
  * Instrumentation: nodes visited + execution time

The heuristic (see `heuristic` and `_score_window`) rewards:
  1. Center control   - pieces in the middle column (and, less, its neighbours)
  2. Blocking         - heavy penalty for open opponent 3-in-a-rows
  3. Traps            - threat analysis: double threats, stacked threats and
                        odd/even row parity that lead to a forced win

Run `python3 connect4.py` to play against the AI in the terminal.
Pure Python 3, no third-party dependencies.
"""

import math
import random
import time

ROWS = 6
COLS = 7
EMPTY = 0
HUMAN = 1   # moves first
AI = 2
WINDOW = 4
CENTER = COLS // 2

WIN_SCORE = 1_000_000

# Search moves center-out: good move ordering makes alpha-beta far more effective.
MOVE_ORDER = sorted(range(COLS), key=lambda c: abs(CENTER - c))  # [3, 2, 4, 1, 5, 0, 6]


# ---------------------------------------------------------------------------
# Board helpers  (row 0 is the BOTTOM row)
# ---------------------------------------------------------------------------

def create_board():
    return [[EMPTY] * COLS for _ in range(ROWS)]


def copy_board(board):
    return [row[:] for row in board]


def is_valid_location(board, col):
    return board[ROWS - 1][col] == EMPTY


def get_valid_locations(board):
    return [c for c in MOVE_ORDER if is_valid_location(board, c)]


def get_next_open_row(board, col):
    for r in range(ROWS):
        if board[r][col] == EMPTY:
            return r
    return None


def drop_piece(board, row, col, piece):
    board[row][col] = piece


def opponent(piece):
    return HUMAN if piece == AI else AI


def winning_move(board, piece):
    # horizontal
    for r in range(ROWS):
        for c in range(COLS - 3):
            if board[r][c] == piece and board[r][c + 1] == piece and \
               board[r][c + 2] == piece and board[r][c + 3] == piece:
                return True
    # vertical
    for c in range(COLS):
        for r in range(ROWS - 3):
            if board[r][c] == piece and board[r + 1][c] == piece and \
               board[r + 2][c] == piece and board[r + 3][c] == piece:
                return True
    # diagonal /
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            if board[r][c] == piece and board[r + 1][c + 1] == piece and \
               board[r + 2][c + 2] == piece and board[r + 3][c + 3] == piece:
                return True
    # diagonal \
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            if board[r][c] == piece and board[r - 1][c + 1] == piece and \
               board[r - 2][c + 2] == piece and board[r - 3][c + 3] == piece:
                return True
    return False


def is_terminal_node(board):
    return winning_move(board, HUMAN) or winning_move(board, AI) or \
        len(get_valid_locations(board)) == 0


# Pre-computed list of every 4-cell window on the board (69 of them).
# Each window is a list of (row, col) coordinates.
def _build_windows():
    wins = []
    for r in range(ROWS):
        for c in range(COLS - 3):
            wins.append([(r, c + i) for i in range(4)])
    for c in range(COLS):
        for r in range(ROWS - 3):
            wins.append([(r + i, c) for i in range(4)])
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            wins.append([(r + i, c + i) for i in range(4)])
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            wins.append([(r - i, c + i) for i in range(4)])
    return wins


ALL_WINDOWS = _build_windows()


# ---------------------------------------------------------------------------
# Heuristic evaluation
# ---------------------------------------------------------------------------

# Weights (tuned by hand; positive = good for `piece`)
W_FOUR = 100_000      # should be caught as terminal, but keep it dominant
W_THREE = 5           # own open three (3 + 1 empty)
W_TWO = 2             # own open two   (2 + 2 empty)
W_OPP_THREE = -8      # opponent open three -> must be blocked (weighted > own three)
W_OPP_TWO = -1        # opponent open two
W_CENTER = 4          # per piece in the center column
W_NEAR_CENTER = 2     # per piece in columns 2 and 4

W_PLAYABLE_THREAT = 40     # a threat square that can be filled right now
W_DOUBLE_THREAT = 5_000    # two simultaneous playable threats = forced win
W_STACKED_THREAT = 800     # two threats directly on top of each other = forced win
W_PARITY_THREAT = 25       # threat on the "right" row parity (zugzwang win)


def _score_window(window, piece):
    """
    Score one 4-cell window (a list of cell values) from `piece`'s perspective.

    Not just a piece count:
      * own 3 + 1 empty     -> strong positive (one move from a win)
      * own 2 + 2 empty     -> small positive (building)
      * opp 3 + 1 empty     -> strong NEGATIVE, larger in magnitude than our own
                              three, so the search prefers BLOCKING the
                              opponent over extending a line of its own.
      * mixed windows       -> 0 (dead: nobody can win through them)
    """
    opp = opponent(piece)
    mine = window.count(piece)
    theirs = window.count(opp)
    empty = window.count(EMPTY)

    if mine and theirs:          # blocked window - worthless for both
        return 0

    if mine == 4:
        return W_FOUR
    if mine == 3 and empty == 1:
        return W_THREE
    if mine == 2 and empty == 2:
        return W_TWO

    if theirs == 4:
        return -W_FOUR
    if theirs == 3 and empty == 1:
        return W_OPP_THREE
    if theirs == 2 and empty == 2:
        return W_OPP_TWO

    return 0


def _threat_squares(board, piece):
    """
    Empty cells that would complete a four for `piece`
    (i.e. the empty cell of every window holding 3 of `piece` + 1 empty).
    """
    threats = set()
    for win in ALL_WINDOWS:
        vals = [board[r][c] for r, c in win]
        if vals.count(piece) == 3 and vals.count(EMPTY) == 1:
            threats.add(win[vals.index(EMPTY)])
    return threats


def _is_playable(board, cell):
    r, c = cell
    return r == 0 or board[r - 1][c] != EMPTY


def _trap_score(board, piece, to_move):
    """
    Recognise board states that lead to a FORCED win for `piece`.

      * Double threat  - two threat squares that are both playable now: the
                         opponent can block only one.
      * Stacked threat - two threat squares in the same column, one directly
                         above the other: when the opponent blocks the lower
                         one, the upper one becomes playable.
      * Parity         - in the endgame the first player (HUMAN) tends to get
                         odd rows (1,3,5 counting from 1) and the second
                         player (AI) even rows. Threats on "your" parity are
                         much more likely to be cashed in eventually.
      * Immediate win  - if it is `piece`'s turn and it has a playable threat,
                         the position is effectively won already.
    """
    threats = _threat_squares(board, piece)
    if not threats:
        return 0

    playable = [t for t in threats if _is_playable(board, t)]

    # Immediate win available on our turn
    if playable and to_move == piece:
        return W_DOUBLE_THREAT * 2

    score = W_PLAYABLE_THREAT * len(playable)

    if len(playable) >= 2:
        score += W_DOUBLE_THREAT

    for (r, c) in threats:
        if (r + 1, c) in threats:
            score += W_STACKED_THREAT

    good_parity = 0 if piece == HUMAN else 1  # row index parity (row 0 = 1st row = odd)
    for (r, _c) in threats:
        if r % 2 == good_parity:
            score += W_PARITY_THREAT

    return score


def heuristic(board, piece, to_move=None):
    """
    Evaluate a non-terminal board from `piece`'s point of view.

    score = center control + sum of all window scores + trap analysis
    `to_move` (whose turn it is at this leaf) lets the trap analysis spot
    immediate wins/losses. Defaults to `piece`.
    """
    if to_move is None:
        to_move = piece
    opp = opponent(piece)
    score = 0

    # 1. Center control -------------------------------------------------
    for r in range(ROWS):
        cell = board[r][CENTER]
        if cell == piece:
            score += W_CENTER
        elif cell == opp:
            score -= W_CENTER
        for c in (CENTER - 1, CENTER + 1):
            cell = board[r][c]
            if cell == piece:
                score += W_NEAR_CENTER
            elif cell == opp:
                score -= W_NEAR_CENTER

    # 2. Lines + blocking (all 69 windows) ------------------------------
    for win in ALL_WINDOWS:
        score += _score_window([board[r][c] for r, c in win], piece)

    # 3. Traps / forced wins --------------------------------------------
    score += _trap_score(board, piece, to_move)
    score -= _trap_score(board, opp, to_move)

    return score


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

class SearchStats:
    def __init__(self):
        self.nodes = 0
        self.time = 0.0


def minimax(board, depth, alpha, beta, maximizing, stats, use_pruning=True):
    """
    Depth-limited minimax. AI is the maximizer, HUMAN the minimizer.
    Returns (best_col, score). With use_pruning=False the alpha/beta bounds
    are still passed but never used to cut the search (plain minimax).
    """
    stats.nodes += 1
    valid = get_valid_locations(board)

    # Terminal checks (prefer quicker wins / slower losses via depth bonus)
    if winning_move(board, AI):
        return None, WIN_SCORE + depth
    if winning_move(board, HUMAN):
        return None, -WIN_SCORE - depth
    if not valid:
        return None, 0
    if depth == 0:
        return None, heuristic(board, AI, to_move=AI if maximizing else HUMAN)

    best_col = valid[0]
    if maximizing:
        value = -math.inf
        for col in valid:
            row = get_next_open_row(board, col)
            drop_piece(board, row, col, AI)
            _, new_score = minimax(board, depth - 1, alpha, beta, False, stats, use_pruning)
            board[row][col] = EMPTY
            if new_score > value:
                value, best_col = new_score, col
            if use_pruning:
                alpha = max(alpha, value)
                if alpha >= beta:
                    break          # beta cut-off
        return best_col, value
    else:
        value = math.inf
        for col in valid:
            row = get_next_open_row(board, col)
            drop_piece(board, row, col, HUMAN)
            _, new_score = minimax(board, depth - 1, alpha, beta, True, stats, use_pruning)
            board[row][col] = EMPTY
            if new_score < value:
                value, best_col = new_score, col
            if use_pruning:
                beta = min(beta, value)
                if alpha >= beta:
                    break          # alpha cut-off
        return best_col, value


def get_ai_move(board, depth=5, use_pruning=True):
    """Pick the AI's move. Returns (col, score, stats)."""
    stats = SearchStats()
    start = time.perf_counter()
    col, score = minimax(copy_board(board), depth, -math.inf, math.inf, True,
                         stats, use_pruning)
    stats.time = time.perf_counter() - start
    return col, score, stats


# ---------------------------------------------------------------------------
# Terminal UI
# ---------------------------------------------------------------------------

SYMBOLS = {EMPTY: ".", HUMAN: "X", AI: "O"}


def print_board(board):
    print()
    for r in range(ROWS - 1, -1, -1):
        print(" ".join(SYMBOLS[v] for v in board[r]))
    print(" ".join(str(c) for c in range(COLS)))
    print()


def play(depth=5, use_pruning=True):
    board = create_board()
    turn = HUMAN
    print(f"Connect Four — you are X, AI is O (depth {depth}, "
          f"alpha-beta {'ON' if use_pruning else 'OFF'})")
    print_board(board)
    while True:
        if turn == HUMAN:
            try:
                col = int(input("Your move (0-6): "))
            except (ValueError, EOFError):
                print("Enter a number 0-6.")
                continue
            if not (0 <= col < COLS) or not is_valid_location(board, col):
                print("Invalid column.")
                continue
        else:
            col, score, stats = get_ai_move(board, depth, use_pruning)
            print(f"AI plays {col}  (score {score}, nodes {stats.nodes:,}, "
                  f"{stats.time * 1000:.1f} ms)")
        drop_piece(board, get_next_open_row(board, col), col, turn)
        print_board(board)
        if winning_move(board, turn):
            print("You win!" if turn == HUMAN else "AI wins!")
            return
        if not get_valid_locations(board):
            print("Draw.")
            return
        turn = opponent(turn)


if __name__ == "__main__":
    import sys
    d = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    prune = not (len(sys.argv) > 2 and sys.argv[2].lower() in ("off", "0", "false"))
    play(d, prune)
