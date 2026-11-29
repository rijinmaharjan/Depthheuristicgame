# Connect Four — Alpha-Beta + Depth-Limited Heuristic: Answers

All code and live results are in **`game2.ipynb`**, the instructor's starter notebook, completed. Set it up with `requirements.txt`:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
jupyter lab game2.ipynb
```

What was implemented:
- **Module A:** alpha-beta pruning in `minimax`. `USE_PRUNING = False` turns it into plain minimax, for Q1.
- **Module B:** `_score_window` and `heuristic`, covering center control, blocking and traps.
- **Step 6:** a clickable Player vs AI board, like the Tic-Tac-Toe notebook. Use `HUMAN_PLAYER` to choose your colour and `AI_DEPTH` to set the search depth.

`standalone/` holds an earlier pure-Python command-line version. It has the same heuristic and gives the same node counts. It is not needed for the submission.

---
## Module B — Heuristic

The starter heuristic only counted pieces. This one follows the three strategic requirements.

**`_score_window(window, player)`** scores one 4-cell window from `player`'s point of view:

```
Window pattern                 Score   Why
4 own                        +100000   win
3 own   + 1 empty                 +5   open threat
2 own   + 2 empty                 +2   potential
3 opp   + 1 empty                 -8   BLOCKING: weighs more than our own three
2 opp   + 2 empty                 -1   early blocking
both colours in window             0   dead window: nobody can win through it
```

**`heuristic(board)`** adds up:

1. **Center control.** Each piece in the middle column scores ±4 and each piece in columns 2 and 4 scores ±2. The center column takes part in the most 4-windows.
2. **Lines and blocking.** The sum of `_score_window` over all 69 windows.
3. **Traps (forced wins).** A *threat square* is an empty cell that would complete a four.
   - **Immediate win (+10000):** the side to move has a playable threat square.
   - **Double threat (+5000):** two threat squares are playable at once, and the opponent can block only one.
   - **Stacked threat (+800):** two threat squares sit one directly above the other in the same column. Blocking the lower one gives away the upper one.
   - **Playable threat (+40 each):** a threat square that can be filled on the very next move.
   - **Parity (+25 each):** with zugzwang, Red (moving first) usually cashes in threats on *odd* rows counted from the bottom, and Yellow on *even* rows.

   This is computed for both sides, and the opponent's trap score is subtracted.

The score is always returned from **Red's (+1) perspective**, as minimax expects. The asymmetric weights, where blocking counts for more than attacking, are applied from the AI's side, which is `AI_PLAYER`.

---
## Q1 — The Efficiency Gap



These are measured values from the run above (MacBook, Python 3.9, numpy 2.0, depth 5).

| Position | Minimax nodes | Minimax time | Alpha-Beta nodes | Alpha-Beta time | Node reduction | Same move & score? |
|---|---|---|---|---|---|---|
| Opening | 19,608 | 3.91 s | 771 | 0.14 s | **96.1 %** | ✅ col 3, −1 |
| Early game | 19,186 | 3.81 s | 1,841 | 0.34 s | **90.4 %** | ✅ col 2, −20 |
| Midgame | 19,098 | 3.80 s | 847 | 0.16 s | **95.6 %** | ✅ col 3, −105 |
| **Total** | **57,892** | **11.5 s** | **3,459** | **0.63 s** | **94.0 %** | |

Percentage reduction = (minimax nodes − alpha-beta nodes) / minimax nodes.

For the opening this is (19,608 − 771) / 19,608 = **96.1 %**. Over all three positions, alpha-beta explored **94 % fewer nodes** and ran about **11–28× faster**.

**Why does pruning reach the same conclusion while ignoring so much of the tree?**

- **α** is the score Max (Red) is *already guaranteed* by a branch it has explored, so it is Max's floor.
- **β** is the score Min (Yellow) is already guaranteed, so it is Min's ceiling.
- Suppose that at some node **α ≥ β**. The player choosing *above* this node already has an option at least as good as anything this node could give. A rational opponent would never let play reach it.
- Whatever the unexplored children contain, they can only make this branch *worse* for the player who would pick it, never better. So the branch cannot change the decision at the root, and we `break`.
- Pruning therefore removes only branches that are **provably irrelevant**. It does not approximate. Minimax returns the same minimax value and the same move, as the "same move & score: True" checks confirm.

The size of the saving comes from **move ordering**. `_COL_ORDER` searches the center columns first, and those are usually the best moves. Strong α/β bounds are found early, so most of the later siblings are cut off right away.

With perfect ordering, alpha-beta examines about b^(d/2) nodes instead of b^d. For b = 7 and d = 5, that is about 130 leaves instead of about 16,800. Our 771–1,841 nodes are close to that best case.


---
## Q2 — Depth 4, 5, 6



These are measured alpha-beta times per move.

| Depth | Opening | Early game | Midgame | Feel |
|---|---|---|---|---|
| **4** | 414 nodes / 0.07 s | 250 / 0.04 s | 232 / 0.04 s | instant |
| **5** | 771 / 0.14 s | 1,841 / 0.33 s | 847 / 0.15 s | essentially instant (≈0.1–0.3 s) |
| **6** | 5,510 / **0.94 s** | 3,455 / 0.60 s | 2,097 / 0.35 s | **noticeable "thinking" delay** |

**When does the AI go from "instant" to "thinking"?**

- Depths **4 and 5** answer in about 0.04–0.33 s. A response under about 0.2–0.3 s feels immediate to a person.
- At **depth 6** the delay rises to **0.35–0.94 s**, which is up to almost a second in the opening, where the tree is widest. This is where the AI starts to visibly "think".
- Each extra ply multiplies the work by about **2–7×**. That is the effective branching factor left after pruning.
- Even depths grow faster, because the search ends on the opponent's reply and the ordering is less effective there.
- In the simulated Player-vs-AI game at depth 5, most moves took 0.04–0.28 s. One sharp midgame position took 1.3 s.

**Which depth for limited processing power?**

**Depth 5.**

- On this laptop it costs at most about 0.3 s per move in typical positions. On hardware 3–5× slower, such as a low-end phone, a Raspberry Pi or a browser, that becomes about 1–1.5 s, which is still acceptable.
- Depth 6 on the same hardware would take 3–5 s per move, and the game would feel sluggish.
- Depth 5 is odd, so the AI always looks one move past the opponent's reply: its move, their reply, its move, their reply, its move. It sees every short tactic.
- The **trap terms** in the heuristic (immediate, double and stacked threats, and parity) detect forced wins *beyond* the search horizon. This recovers much of what depth 6–7 would add.
- Depth 4 is cheaper again, but it misses some two-move combinations.

**Further improvement:** use *iterative deepening with a time budget*, for example 250 ms. Search depth 4, then 5, then 6, and so on, and play the best move from the deepest search that finished in time. Weak devices settle at about depth 4–5. Fast ones go deeper, especially in the endgame where the tree shrinks, and the user never waits.
