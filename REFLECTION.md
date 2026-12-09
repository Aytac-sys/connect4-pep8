# Reflection

I started with 14 flake8 issues in the original file and finished with 0.
All 14 were E501 (line too long), mostly long comments and docstrings next
to the code. A formatter could not shorten them for me, so I rewrote them
by hand.

My three most important changes were these. First, I replaced the magic
numbers in `evaluate` and `run_benchmark` with named constants such as
`THREE_IN_A_ROW`, `ONE_EMPTY` and `BENCHMARK_OPENING`, so every score rule
can be read without guessing what a 3 or a 2 means. Second, I split the
counting of a window into `count_window`, and I split the console game into
small functions (`get_player_move`, `human_turn`, `bot_turn`,
`announce_result`). Each one does a single job. Third, I added `main()` with
the `__main__` guard, and I removed the global `stats` dictionary. The node
counter is now passed into `minimax` and returned by `hard_move`.

The hardest PEP 8 rule was the 79-character limit. Breaking long calls and
f-strings inside brackets without making them ugly took several tries.

If a classmate wants a "play again" feature, they only need to wrap
`play_console_game()` in a loop and ask a yes/no question. The game state is
created by `new_state`, so a new round starts clean and no global data has
to be reset.

I tested it by playing a horizontal win, a vertical win and a full-board
draw, and by typing letters, empty lines and wrong numbers. The 19 original
unit tests still pass. I used an AI tool (Claude) to help find the remaining
flake8 error and to write the console part. I checked the code myself and
can explain it.
