"""
Benchmarks for Q1 (alpha-beta vs plain minimax) and Q2 (depth 4/5/6...).
Also runs sanity tests showing the heuristic's strategic behaviour.

Usage: python3 benchmark.py
"""

from connect4 import (AI, HUMAN, create_board, drop_piece, get_ai_move,
                      get_next_open_row)

def board_from_moves(moves):
    """Build a position from a move list (HUMAN moves first)."""
    b = create_board()
    piece = HUMAN
    for col in moves:
        drop_piece(b, get_next_open_row(b, col), col, piece)
        piece = AI if piece == HUMAN else HUMAN
    return b


# Test positions (AI to move in each, so every move list has odd length)
POSITIONS = {
    "Opening (1 move)":   [3],
    "Early game":         [3, 3, 2, 4, 4],
    "Midgame":            [3, 3, 2, 4, 2, 2, 4, 1, 5],
}


def q1(depth=5):
    print("=" * 78)
    print(f"Q1. Efficiency Gap — depth {depth}, with vs. without alpha-beta")
    print("=" * 78)
    print(f"{'Position':<20}{'Mode':<12}{'Move':>5}{'Score':>9}"
          f"{'Nodes':>12}{'Time (s)':>11}")
    rows = []
    for name, moves in POSITIONS.items():
        b = board_from_moves(moves)
        res = {}
        for prune in (False, True):
            col, score, st = get_ai_move(b, depth, use_pruning=prune)
            res[prune] = (col, score, st)
            print(f"{name:<20}{'Alpha-Beta' if prune else 'Minimax':<12}"
                  f"{col:>5}{score:>9}{st.nodes:>12,}{st.time:>11.4f}")
        (c0, s0, n0), (c1, s1, n1) = res[False], res[True]
        red = 100 * (1 - n1.nodes / n0.nodes)
        speed = n0.time / n1.time
        same = "YES" if (c0, s0) == (c1, s1) else "NO"
        print(f"{'':<20}-> node reduction {red:.1f}%, speed-up {speed:.1f}x, "
              f"same move & score: {same}\n")
        rows.append((name, n0.nodes, n1.nodes, n0.time, n1.time, red, same))
    return rows


def q2(depths=(4, 5, 6, 7, 8)):
    print("=" * 78)
    print("Q2. Alpha-Beta agent at increasing depth")
    print("=" * 78)
    print(f"{'Position':<20}{'Depth':>6}{'Move':>6}{'Nodes':>12}{'Time (s)':>11}")
    rows = []
    for name, moves in POSITIONS.items():
        b = board_from_moves(moves)
        for d in depths:
            col, score, st = get_ai_move(b, d, use_pruning=True)
            print(f"{name:<20}{d:>6}{col:>6}{st.nodes:>12,}{st.time:>11.4f}")
            rows.append((name, d, col, st.nodes, st.time))
        print()
    return rows


def sanity():
    print("=" * 78)
    print("Heuristic sanity checks (depth 4, alpha-beta)")
    print("=" * 78)
    checks = [
        # (description, moves, expected column)
        ("Takes an immediate win",
         [0, 3, 0, 3, 6, 3, 6], 3),            # AI has 3 stacked in col 3
        ("Blocks opponent 3-in-a-row",
         [0, 6, 1, 6, 2], 3),                  # HUMAN has 0,1,2 on bottom row
        ("Prefers center on an open board",
         [0], 3),
        ("Defuses a double-threat trap (_XX__ bottom)",
         [1, 6, 2], 3),                        # if HUMAN gets 1,2,3 then 0 AND 4 win
    ]
    for desc, moves, expected in checks:
        b = board_from_moves(moves)
        col, score, st = get_ai_move(b, 4)
        ok = "" if expected is None else ("PASS" if col == expected else f"FAIL (want {expected})")
        print(f"{desc:<45} AI plays {col}  {ok}")
    print()


if __name__ == "__main__":
    sanity()
    q1()
    q2()
