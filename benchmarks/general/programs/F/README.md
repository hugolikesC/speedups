# Finding the first crossing after edits

A viewport asks for the source line at a display row. A stock planner needs the earliest time inventory reaches a requested level. A scheduler needs the first machine with enough free memory. These lookups share an ordering rule. A row can be the first answer to some threshold only if its score beats every earlier score.

Run `python3 -B -bb check.py` with Python 3.10 or newer. The checks compare every ordered reply with an independent reference, exercise small edit histories and report row counts. No dependencies are required.

## Example

```python
from trial import direct, strong, optimized

ledger = ((5, 4, 0), (10, 0, 3), (15, 5, 0),
          (20, 0, 1), (25, 0, 1), (30, 1, 0))
job = ("stock", ledger, (5, 4, (1, (10, 2, 0)), 5, 7, 3))
expected = ((2, 15, 6), (0, 5, 4), (1, 10, 6), (2, 15, 11), (0, 5, 4))
assert direct(job) == strong(job) == optimized(job) == expected
```

Balances at the first three timestamps start at 4, 1 and 6. The first request for five units reaches the third row. Replacing the second row changes those balances to 4, 6 and 11. The next request for five units succeeds one row earlier. The prior reply remains unchanged.

## Input and output

Each job is a tuple of application name, initial rows and ordered events. An integer requests the first score at least that high. A pair `(i, row)` replaces row `i` without producing a reply. Indices start at zero. Results form a tuple in request order with `None` for misses. Rows have fixed positions. The functions assume valid inputs and process events online.

| Application | Input rows | Returned fields |
| --- | --- | --- |
| `wrap` | Printable ASCII byte lines with optional tabs and no line endings | Source index, fragment index, fragment bytes |
| `stock` | Time, received units, reserved units | Index, time, running balance after that event |
| `host` | Name, capacity, current usage | Index, name, spare capacity after fitting the request |

Display rows start at one. Tabs expand to four-column stops before splitting at 64 columns. An empty line occupies one row. Stock starts at zero and can fall between receipts. Hosts are tested separately in input order. A placement is a query and makes no reservation. Counts are integers.

## Work and limits

* `direct` scans in order to the first hit with specialized loops.
* `strong` measures every row, then stores local scores and peaks in blocks of 32. It skips blocks by peak, accounting for signed changes to the running total. Within a qualifying block it uses binary search for increasing scores and a short scan otherwise. Edits only dirty the affected block. Repairs wait until a query reaches it.
* `optimized` extends a prefix only when its record highs cannot answer a query. Binary search finds the earliest qualifying record, including ties in the underlying data. Changes to a running total rewind this index to the previous record. A change to an independent score can only expose hidden rows up to the next record or suppress records it overtakes. The implementation repairs those gaps locally when affordable.

The prefix retains row measurements across rewinds. Once its allowance of one source length for forward scans, extra gap visits and shifted record pairs runs out, a query requiring more scanning switches to the block method. It reuses existing measurements and preserves all previous replies. With n rows and e replacements, this takes at most n + e row measurements, matching the eager upper bound. Each input position is measured at most once per version. The bound excludes indexing, comparisons, reply construction and cleanup. For example, both indexed methods expand winning text again to return its bytes.

All methods copy the initial row references. Auxiliary space is linear, plus answers. The first two examples usually inspect a short prefix. The server stream exercises deeper searches and frequent edits. The adverse ledger starts with a miss and revises early rows, so the prefix can pay for both strategies. Small or shallow one-off searches can favor the direct loop. Counts alone do not determine elapsed time.
