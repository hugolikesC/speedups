# Tile ribbon match results

A tournament desk refreshes a sheet of two-seat matches as missing turns
arrive. Each row holds both twelve-turn histories. Its answer is the signed
match award, so a viewer can distinguish a draw, a win and a decisive win
without reordering the sheet. Equal rows still occupy separate positions.

## Rules

Each turn uses two bits, earliest turn first from the low end. The first
seat occupies bits 0 through 23 and the second occupies bits 24 through
47. Higher bits are ignored. Zero is a gap and codes 1, 2 and 3 are tile
colors. Each placed tile earns one point. Each consecutive equal pair
earns another point, as does each consecutive triple of three different
colors. Gaps break combinations. Overlapping windows count separately.

`score` subtracts the second seat's points from the first seat's points.
`post` returns zero for a draw. The winning seat gets two match points,
or three for a margin of at least four. A positive answer denotes the
first seat and a negative answer the second. For example, colors 1, 2,
3, 1 earn four placement points and two triple bonuses. Against 1, 1
that gives a margin of three and an award of +2.

## Two workloads

Each seat plays a shuffled set of four tiles of each color. The live
sheet starts with one missing turn per seat at 192 tables. Each of the
next 32 frames restores twelve turns. A batch can touch both seats at
one table. The archive instead presents 32 batches of complete matches
with varying batch sizes. Both send complete rows without change hints.

| Seed | Live rows | Distinct live rows | Draws | Changed rows | Winner or draw changed | Winner reversed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 6,336 | 571 | 1,095 | 379 | 210 | 91 |
| 2 | 6,336 | 570 | 1,403 | 378 | 246 | 101 |

Changes compare the same position in consecutive frames. The archive
contained 6,073 and 6,028 rows respectively, all distinct within each
stream. These are workload observations only.

## Exact shortcut

The direct scorer walks the turns. The specialist tests all positions
with integer masks. Combining the two bits of each code with OR marks
occupied turns. XOR of neighboring codes vanishes exactly for equal
colors. For three nonzero codes, XOR vanishes exactly for three different
colors. Any repeated pair would cancel and leave a nonzero third code.
Start masks prevent bonuses from crossing between seats.

A pair and a triple cannot both score at the same start because they
require opposite outcomes for the first two tiles. Their union therefore
needs just one bonus bit per turn. The specialist counts placement bits
and bonus bits in separate lanes. With no gaps, the placement totals
cancel and it counts only bonuses. Two population counts recover the
signed margin before applying the ordinary award rule.

## Transfer to other calculations

A general runtime can reuse the **final** answer of a pure pipeline
whose only input is an item. Initially the specialist maps both stages
directly. If a sample suggests overlap, it pairs the previous items
with their already computed answers to seed a dictionary. Each lookup
uses the full integer key. A miss evaluates both stages. Exact frame
equality also permits reusing the preceding tuple. Sampling can affect
cost only. No entry or answer is shared between jobs.

A frame with more than half its rows causing new insertions drops the
dictionary. If its size grows beyond four times the current row count,
the specialist keeps just the current frame's mapping. Fresh data can
make sampling and construction wasted work. The bit masks require the
specific local scoring rules. External state would also require a
validity check before reusing a cached answer.

Run `python3 -B check.py` with Python 3.10 or newer. It checks both
seeds, all replies and raw margins, hand-scored matches, every four-turn
pattern at each offset, full-board variants, repeats, reordering and
abrupt changes in batch size.
