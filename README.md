# Connect 4 (Python + web UI)

## Run the game

1. Open this folder in a terminal.
2. Run `python server.py`.
3. Open `http://localhost:8000` in a browser.

On Windows, `Oyunu_Ac.bat` can start the server and open the browser.

## Run the tests

Run `python -m unittest test_game.py -v`. The test suite checks the
board rules, bot moves, horizontal and vertical wins, and a full-board draw.

## Main files

- `connect4.py` contains the refactored game rules and bot algorithms.
- `connect4_original.py` is the unchanged original game logic.
- `server.py` serves the web interface and uses `connect4.py`.
- `index.html` contains the original web interface.
- `test_game.py` contains the regression tests.
- `lint_before.txt` and `lint_after.txt` contain the available style-audit
  results.
- `REFLECTION.md` explains the main refactoring decisions.

## Important functions

- `new_board()` creates the board.
- `drop()` places a piece in the lowest available cell.
- `check_win()` checks the four winning directions.
- `medium_move()` checks immediate wins and blocks.
- `minimax()` searches future moves.
- `hard_move()` selects the best move and reports search statistics.
