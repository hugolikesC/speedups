# Send complete reports with fixed labels

Use `FixedRows` when a program repeatedly returns the same columns in a
JSON document. Supply the labels once. On each update, pass every value in
the original order. The writer sorts the names, reuses unchanged fragments
and returns the full document. No IDs, edit notifications or graph are
required.

~~~python
from speedups import FixedRows

report = FixedRows(("waiting", "bay", "eta"))
first = report.encode((4, "north", None))
assert first == b'[["bay","north"],["eta",null],["waiting",4]]\n'
second = report.encode((4, "north", 12))
assert second == b'[["bay","north"],["eta",12],["waiting",4]]\n'
report.clear()
assert report.encode((4, "north", None)) == first
~~~

## Input and output

- Labels form a plain tuple of distinct plain strings. Their original
  order determines each input slot. They sort by Python Unicode order
  before escaping. Empty strings and lone surrogates are allowed.
- Values form a plain tuple of the same length. Each value is a plain
  integer from −10¹⁸ to 10¹⁸, a plain string or `None`. Booleans and
  floating point numbers are outside this contract.
- `encode` validates the input. Wrong types raise `TypeError`. Duplicate
  names, incorrect widths and out-of-range integers raise `ValueError`.
  Rejected inputs do not change the current document.
- `encode_trusted` checks only the tuple type and width. Use it only if
  the producer has already established every scalar invariant. A
  boolean can compare equal to a cached integer and silently yield the
  wrong JSON if this contract is violated.
- Use one caller at a time. Returned bytes are immutable. `clear()`
  discards the last input tuple, value fragments and output, retaining
  the label layout. Start a new writer when labels change.

The reference output for one pair of input tuples is as follows.

~~~python
import json

def reference(names, values):
    rows = sorted(zip(names, values))
    text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return (text + "\n").encode("ascii")
~~~

Every reply is a compact ASCII JSON array followed by a line feed.
Applications that need arbitrary nested values and have stable value IDs
can use [SnapshotEncoder](snapshots.md).

## Costs

Construction sorts all names, escapes them and prepares a destination
position for each source slot. Checking a new tuple may inspect every
value. A changed document requires joining all its pieces and copying the
complete bytes. An equal tuple can return the preceding reply. Two equal
but separately allocated long strings may require a full string comparison.
During an update both the previous and next output can occupy memory.

The [matched application study](../benchmarks/pipeline/RESULTS.md) tests
the research version of fragment reuse. It uses prevalidated data. First
responses can cost more than direct encoding. See the
[independent package checks](../benchmarks/pipeline/package/README.md)
for invalid types, retained replies and mixed calls.

## How much did validation cost?

On [22 application streams](../benchmarks/pipeline/package/RESULTS.md), each method ran the same hand-written calculations and returned the complete document after every edit. On CPython 3.13 the fastest of three direct writers per stream took 102.82 ms in total. With validation the total was 74.45 ms. With prevalidated inputs it was 64.34 ms. The corresponding times on 3.15 were 92.45, 69.80 and 62.08 ms. Each total sums the individual stream medians on one host.

Both package paths beat the direct methods in 20 of 22 streams. The exceptions were two recordings of a motion-tracking report with its own format for integers. First replies usually cost more. Keep your existing implementation as a check and compare whole streams, including setup, on the data you expect.

For fixed scalar labels in longer-running processes, try the [optional
native implementation](fastrows.md). Its checked interface has the same
value limits. [Independent tests](../benchmarks/pipeline/accelerated/RESULTS.md)
include cases where a specialized writer wins.
