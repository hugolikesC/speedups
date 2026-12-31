# Stopping inside a repeated schedule

If r ticks remain after the last complete period, apply the first r scheduled steps in order. Moving them before the periods can change the answer. A period that restores the starting state can still produce different intermediate values.

Eight cases cover an opening fragment, a reflection, both sides of a reset, an undo sequence, a coordinate rotation, scalar growth and fifteen steps of a sixteen-step period. Each distinguishes the correct answer from dropping the fragment, taking the suffix or stopping one tick early.

Run `python3 -IBS -bb check.py` to compare a literal simulator with eight independently calculated answers.
