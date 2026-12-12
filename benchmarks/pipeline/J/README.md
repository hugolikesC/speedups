# Cash available across 16 branches

A treasury desk wants the full cash position after each posting or exchange
rate update. Each branch has USD, EUR, GBP, CAD and AUD accounts and its own
reserve target. The report gives 152 fields covering accounts, branches and
the company. Even an unchanged refresh returns the complete JSON document.

A single revised quote reaches 16 accounts. Across seeds 1 and 2 it changed
47–52 fields. Updating all four quotes changed 100–105 fields. On each of
the ten days, settling a held payment changed two inputs and left the entire
report unchanged. These counts describe the data, with no timing assumptions.

## Run

Use Python 3.10 or later with the standard library.

```sh
python3 -B -bb check.py
```

```python
from app import case, direct

initial, nodes, targets, names, frames = case(1)
report = direct(initial, names)
opening = report.apply(frames[0])
after_quotes = report.apply(frames[1])
```

Apply frames cumulatively. Each dictionary replaces the indicated input
slots. The answer is an ASCII byte string containing a compact JSON array
of name and value pairs sorted by name, followed by one newline.

## Cash and funding rules

The first four inputs give USD cents per foreign cent in millionths for EUR,
GBP, CAD and AUD. Each branch then contributes eleven inputs — posted and
held cents for USD, EUR, GBP, CAD and AUD in that order, followed by the
branch's USD reserve in cents.

Subtract holds from each posted balance before conversion. Round each
foreign account separately to the nearest US cent with ties to even. All
monetary **outputs are US cents**. For example, `branch/01/EUR` is the USD
value of that branch's euro account. `company/EUR` sums the sixteen rounded
values. At a rate of 1.25, two accounts with ten and two euro cents contribute
twelve and two US cents. Moving four euro cents from the first to the second
leaves six in each. They now contribute eight US cents each, so the reported
total rises by two US cents while the euro balance stays fixed.

Each branch also reports `available` across its five accounts, `margin`
above or below reserve and recommended `funding`. Round each funding gap
up to a whole multiple of 100 USD. The branch `alert` is `"overdrawn"` for
negative combined cash, `"below reserve"` for other deficits and `null`
otherwise. Company fields sum the five currency columns, available cash
and suggested funding. `company/short_count` counts branches needing funds.
Surpluses at other branches do not reduce the funding recommendation.

## Workload and checks

The initial empty frame precedes ten business days of ten refreshes each.
The 100 subsequent frames comprise 53 local events, 10 single quotes, 20
full quote refreshes, 12 batches of receipts or payroll and five unchanged
refreshes. Local events include payment holds and settlements, supplier
payments, transfers, reserve revisions and operating expenses.

The graph has 180 inputs, 216 formulas and 152 targets. Formula parents
index the inputs followed by earlier results. Full traversal makes 21,816
formula calls across all 101 frames. The direct implementation uses the
fixed row layout, sorts field positions once and builds a reusable JSON
encoder. It recomputes every balance and aggregate and encodes every answer
from scratch.

`check.py` replays both seeds, validates graph structure and every computed
value's type and bounds, and compares exact output bytes with full traversal.
An independent calculation uses rational numbers to check every report.
Fixtures cover both signs of half-cent ties, transfers, funding boundaries,
an overdraft and a near tie that can lose precision in floating point.

The inputs are synthetic. Accounts may go negative, and recommendations
never move money automatically. The model omits credit limits, trading
spreads, transaction costs and bank connectivity.
