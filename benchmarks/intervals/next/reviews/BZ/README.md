# Audit of ordered summaries under edits

Run `python3 -B audit.py interval.py candidate.py` with the two reviewed
source files. The script imports and executes both modules. Use only
trusted files. A discrepancy raises an exception with the application,
step, engine and request. Counts below are API calls per engine.

| Application | Query | Repeat | Replace | Clear |
|---|---:|---:|---:|---:|
| Purchases | 73 | 579 | 30 | 6 |
| Dispatches | 557 | 41 | 22 | 2 |

Both implementations passed all 1,310 calls each. The audit also
rechecked all 2,500 saved replies after later changes and cache clears.
It verifies the types and order of nested fields, the supplied identity
on empty requests and the return value of each mutator. Opaque items
and contributions reject comparison, truth testing, mutation and hashing.

## Purchases

A daily order earns one stamp per unit, doubled every seventh day.
Twelve stamps redeem a discount. An inactive day loses one stamp if
available. Reports include the closing stamp count, days, total charge
and sum of running balances. A left charge carries through every day
in the right interval, so join order matters.

The ordinary stream mixes weekly reviews, standing orders and corrections.
Direct replay checks ranges. For a repeated purchase, cumulative discounts
through visit j equal the incoming stamps plus j times the daily gain,
divided by twelve and rounded down. Within each residue class of j modulo
twelve this is an arithmetic progression. Summing those progressions
checks counts through 2⁶³ − 1 without building a route table. Additional
requests cross the short and long repetition boundary, enter an existing
path and fill the repetition cache with disjoint cycles before edits.

## Dispatches

The adversarial stream produces a full manifest of stop numbers, parcel
counts and priority flags. Direct enumeration checks every record. A
grid of 280 windows reuses endpoints across different split points.
Five successive corrections per selected block exercise the deferred
tree repair. Reads include, exclude or partially cross that block before
a change moves to another block. The last block has just seven stops.
A final batch edits six of eleven blocks before querying again.

No mismatch appeared in these traces. The audit leaves large arrays
with automatically increased block widths untested. Windows with multiple
states and new endpoints can still require a fresh scan of every item.
The checks establish no runtime comparison.
