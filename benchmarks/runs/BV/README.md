# Arcade streaks

`workload.cases(seed)["arcade-streaks"]` gives a scoring spec and 90 independent games. Each request is `(start, runs)`. Starting with zero points and streak `s = start`, process each `(symbol, count)` in order. A zero count does nothing. Each event awards points using the **old** multiplier `x = s + 1`, then changes the streak, clipping it to 0–7.

| Symbol | Event | Points | New streak before clipping |
|---|---|---:|---:|
| 0 | Miss | −10 − 5s | 0 |
| 1 | Graze | 2x | s − 1 |
| 2 | Hit | 10x | s + 1 |
| 3 | Perfect | 20x | s + 1 |
| 4 | Bonus | Bx | s + 2 |

The seed selects B from 30, 35, 40, 45 and 50. The two matrices in `spec` hold the clipped next streak and points, both indexed by streak then symbol. Each game has three rounds of 19–21 runs. Each round mixes one sustained scoring burst of 400–640 events with short runs of 1–4 events. The first game also opens with a cancelled miss. This leaves over 94% of runs short.

```python
from workload import cases, special

spec, games = cases(1)["arcade-streaks"]
scorer = special(spec)
assert scorer.apply((6, ((2, 3), (0, 0), (1, 1)))) == (6, 246)
```

The three hits score 70, 80 and 80. The cancelled miss preserves the streak of 7. The graze earns 16 and drops it to 6.

## Specialist

For each symbol and starting streak, tabulate the final streak and cumulative points for counts 0 through 7 by adding one event per row. Seven identical events always reach a common fixed streak for that symbol, either 0 or 7. For larger counts, add the remaining count times the points at that fixed streak. This shortcut depends on these arcade rules and does not cover arbitrary transition matrices.

With S streaks and M symbols, setup takes O(M S²) time and space. Each request takes O(number of runs) arithmetic operations and O(1) extra integer slots. Exact integer costs grow with bit length. No games or answers are cached.

Run `python3 -B check.py` from this directory with Python 3.10 or newer. It replays both seeds against a stepwise scorer and checks extreme counts with exact formulas.
