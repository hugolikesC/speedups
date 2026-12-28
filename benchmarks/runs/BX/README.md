# Label printer

`workload.cases(seed)["label-printer"]` gives a transition table pair and 80 independent requests. A continuous roll has four rows per page and a seeded width W of 18–21 cells. Each request prints two batches of one to four records. Long blank spans precede the batches. Each record contains a wide heading and padded text, with optional extra lines and form feeds.

The state is the zero-based offset `row * W + column` within a page. In `spec = (nexts, costs)`, entries at `[state][symbol]` give the new state and charge for one event. A request `(start, runs)` repeats each `(symbol, count)` in order, with counts from zero through `2**63 - 1`. Empty runs and zero counts have no effect. The reply is `(final_state, total_charge)`.

| Symbol | Action |
| --- | --- |
| 0 PAD | Advance one blank cell. |
| 1 TEXT | Ink one cell and advance. |
| 2 WIDE | Ink two adjacent cells and advance. Skip a lone remaining cell first. |
| 3 LINE | Move to the start of the next row. |
| 4 FORM | Move to the start of the next page, even from its first cell. |

Filling a row wraps immediately. Crossing the bottom row starts a new page. The synthetic charge is one unit per inked cell, four per row advanced and twelve extra per page crossed, including rows and pages crossed by feeds.

## Example

With seed 1 the width is 18. At the last cell of a page a wide glyph skips one cell, crosses the page boundary and inks two cells. Sixteen spaces then finish that row. The charge is `2 + 2*4 + 12 = 22`.

```python
from workload import PAD, WIDE, cases, special

spec, requests = cases(1)["label-printer"]
printer = special(spec)
assert printer.apply((71, ((WIDE, 1), (PAD, 16)))) == (18, 22)
```

## Specialist

`special(spec)` assumes these exact symbols, geometry and charges. It reads the width from the first line feed and the page size from the state count. It keeps an absolute cell position and ink total within each request. Positive feeds round down to a row or page boundary and add the requested number of strides. Differences in row and page indices give the total feed charge at the end.

For a wide run, fit as many pairs as possible in the current row. If more glyphs remain, skip any leftover cell. On odd widths each fresh row fits `W // 2` pairs, leaving a cell that is skipped only when another pair follows. Thus for `k > 0` remaining glyphs the extra skips are `(k - 1) // (W // 2)`. Even widths require no further skips.

Construction uses constant work. A request with R runs takes O(1 + R) integer operations and a constant number of working integers. Their bit lengths grow with the accumulated position and charge. No run is expanded by the specialist.

Run `python3 -B check.py` from this directory with CPython 3.10 or newer. The checks compare seeds 1 and 2 and small boundary cases with direct simulation, and use repeated squaring for huge counts.
