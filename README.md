# Connect Four: Alpha-Beta Pruning and a Depth-Limited Heuristic

This is a Connect Four AI built in a Jupyter notebook. You can play against it.

- **Module A:** alpha-beta pruning in `minimax`. It returns the same move as plain minimax but explores about 94 % fewer nodes.
- **Module B:** a strategic heuristic in `_score_window` and `heuristic`, covering center control, blocking opponent threes, and traps such as double, stacked and parity threats.
- **Player vs AI:** click a column on the board to play against the AI.
- **Q1 / Q2:** experiments and written analysis, inside the notebook and in [`ANSWERS.md`](ANSWERS.md).

## Repository contents

| File | Description |
|---|---|
| `game2.ipynb` | Main notebook. Saved with all outputs. |
| `requirements.txt` | Python dependencies |
| `ANSWERS.md` | Heuristic design plus Q1 and Q2 answers |
| `standalone/` | Optional pure-Python command-line version. It is not needed to run the notebook. |

## Installation

You need **Python 3.9 or newer** and `git`.

**1. Clone the repository.**
```bash
git clone https://github.com/rijinmaharjan/Depthheuristicgame.git
cd Depthheuristicgame
```

**2. Create and activate a virtual environment.**

On macOS or Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows (PowerShell):
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**3. Install the dependencies.**
```bash
pip install -r requirements.txt
```

## Running

```bash
jupyter lab game2.ipynb
```

Then choose **Kernel → Restart Kernel and Run All Cells**. The whole notebook runs in about 20 seconds. Most of that time is the Q1 cell, because plain minimax is slow on purpose.

### Playing against the AI
1. Scroll to **Step 6 — Player vs AI**.
2. Click any column to drop your piece. The AI replies right away and shows its column, the nodes it searched, and how long it took.
3. To change the setup, edit the first lines of that cell and run it again:
   - `HUMAN_PLAYER = 1` makes you Red and you move first. `-1` lets the AI open.
   - `AI_DEPTH = 5` is the search depth. 4 is faster, and 6 is stronger but slower.
4. Run the **RESET Player vs AI** cell to start a new game.

The interactive boards use `%matplotlib widget`, which needs `ipympl` from `requirements.txt`. If a board shows as a static picture, restart the kernel and run all cells again inside JupyterLab.

### Optional: command-line version
```bash
python3 standalone/connect4.py 5         # play in the terminal, depth 5
python3 standalone/benchmark.py          # reproduce the Q1/Q2 numbers
```

## Results summary

| | Plain minimax (depth 5) | Alpha-beta (depth 5) |
|---|---|---|
| Nodes, 3 positions | 57,892 | 3,459 (**−94 %**) |
| Time | 11.5 s | 0.63 s |
| Same move and score? | yes | yes |

| Alpha-beta depth | Time per move | Feel |
|---|---|---|
| 4 | 0.04–0.07 s | instant |
| 5 | 0.14–0.33 s | instant (**recommended**) |
| 6 | 0.35–0.94 s | noticeable "thinking" delay |
