# Does native reuse repay startup?

Compare complete fresh-process latency for one synthetic supplier basket.
Run the same design separately on ordinary GIL-enabled CPython 3.13 and
3.15. This follow-up is independent of the earlier method selection.
Freeze this plan, the worker and the driver before timing.

## Calculation

A buyer orders 64 items in eight sections. Each section currently uses one
of two suppliers. Quote `i` starts at `1050 + 13*i` cents from the first
supplier and 37 cents more from the second. Section `g` starts with supplier
`g mod 2`. Quantity is `1 + (11*i mod 36)`. Goods cost 100 percent, 99 percent or 97 percent
of list price for quantities below 12, 12 through 23, or at least 24.
Round the discounted line amount to cents, ties upward. Cartons hold six
units and cost 90 or 120 cents per started carton depending on supplier.

Each pair of updates visits item `29*pair mod 64` with zero-based pairs.
First increase its selected price by one cent, then increase its dormant
price by one cent. At the start of every eighth pair, switch that section
to the other supplier before raising prices. This makes previously cold
changes relevant. Ask in order for the grand total, section subtotal,
current line, another line three positions ahead within that section,
current unit price, supplier and grand total again. Write each complete
seven-integer tuple in ASCII with a line feed.

Use 2, 16, 256 and 4,096 updates. They are nested prefixes of the same
online stream. The number of requested scalars is seven times the updates.
The basket is fixed in size. The stream includes repeated totals and
unchanged answers after dormant edits, a favorable condition for reuse.

## Fixed methods

- `plain` uses a hand-written Python calculation of all lines, section
  sums and the total with direct indexing. It knows the formula and
  imports no package. It rebuilds the entire basket on every update.
- `checked` uses `speedups.nested.NestedQueries` with checking enabled.
- `trusted` uses the same class with `trusted=True` on these valid inputs.
- `native` uses `speedups.fastqueries.load` with a previously compiled
  trusted extension, then the checked native factory.

All use the same integer line formula, event generator, requests and wire
format. The three packaged engines share one nested Python function and
have no access to future edits. The primary ratio is the checked Python
median divided by the native median for each length. Give all four
medians. Do not pick a winner across lengths, drop outliers or retune
the stream based on timings.

## Protocol

Each trial gets a new temporary directory containing the worker plus
only the needed package files. The native method also receives the
prebuilt binary there. Exclude compilation, file staging, verification
and cleanup. Start the parent monotonic clock immediately before
`subprocess.run` and stop immediately on return after output capture and
exit. Invoke the same interpreter with `-I -B -S`, no standard input and
separate stdout and stderr pipes. Each child pays for interpreter startup,
its imports, worker parsing, initial inputs, event generation, setup, all
calls, formatting, writes and shutdown. These are fresh interpreters with
potentially warm OS caches. Filesystem writes to prepare the fixtures
can themselves warm the caches.

For each length, run one excluded warm round and eight measured rounds.
Use two four-round blocks. In each block shift the indices `(0,1,3,2)`
by 0 through 3 modulo four. Use method labels in the order above rotated
by the length index and then permuted in the second block by `(0,2,3,1)`.
Each method occurs twice at every position and each ordered neighboring
pair occurs twice per length. Total launches per interpreter are 144,
including 16 excluded warmups.

Require success, empty stderr and exact complete output on every launch
including warmups. Check the bytes after stopping the clock against a
separate parent calculation with a mutable two-row price matrix and
independently rounded rebates. Record each order, duration in nanoseconds,
byte count and SHA-256, plus source and binary hashes. Fail the run on
any discrepancy. Offline verification checks the schedule and output
signatures without rerunning the benchmark.
