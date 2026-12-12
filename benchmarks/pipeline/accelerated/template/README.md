# Adaptive templates for fixed JSON rows

This is an experimental Python 3.10+ implementation of the `FixedRows`
contract. It uses the standard library and requires no build step. Run
`python3 -I -B -S check.py` in this directory for synthetic differential
tests against compact `json.dumps` output.

```python
from candidate import make

row = make(("misses", "cache%", "region"))
assert row.encode((3, 94, "west")) == b'[["cache%",94],["misses",3],["region","west"]]\n'
saved = row.encode_trusted((4, 92, "west"))
row.clear()
assert saved == b'[["cache%",92],["misses",4],["region","west"]]\n'
```

Use one writer per stream and one caller at a time. Labels are a plain
tuple of unique plain strings. Every row is a plain tuple of the same
length in the original label order. Valid values are plain integers in
[−10¹⁸, 10¹⁸], plain strings and `None`. Use `encode` to enforce this
contract. It validates before testing equality because, for example,
`True == 1`. Use `encode_trusted` only when the producer already ensures
valid values. It checks tuple type and length. Violating the scalar
precondition can silently produce incorrect output.

## How it works

The layout sorts labels in Unicode order, escapes them once, and records
both directions of the permutation. A whole-row conversion can gather values
in sorted order with `operator.itemgetter`. An edit can go directly from its
input index to its destination between the static labels. The first reply
fills all value fragments. Equal rows reuse the last immutable bytes.

On a changed row the writer compares two input positions, one a third of
the way through and the other at the end. If both changed, it predicts a
dense update. This choice only affects cost. The whole-row path converts
every slot. The sparse path checks every position either individually or
by comparing a whole tuple slice.

* **Dense integers.** If the first and last sorted values are integers,
  try one bytes `%d` conversion over the sorted tuple. The template is built
  lazily from the static pieces. A raw NUL can safely separate those pieces
  during construction because the JSON string encoder escapes NUL. Double
  every literal percent sign before replacing the separators with `%d`.
  For the allowed scalar types, only integers can satisfy all conversions.
  A string or null in the interior causes a fallback. Successful formatting
  drops any value fragments. A later sparse update first restores all of
  them from the complete new input.
* **Strings and mixed rows.** Uniform string rows can pass directly through
  `map` with the standard library's `json.encoder.encode_basestring_ascii`.
  If that probe encounters another valid kind, the general conversion fills
  every value slot with its quoted string, decimal integer or literal null.
  A full join produces the complete line. The helper lives in the standard
  library's encoder module and is less stable than the public `json.dumps`
  API.
* **Sparse changes.** The flat path filters destination positions with
  `itertools.compress` and elementwise inequality. For widths of at least
  128 it can skip unchanged groups of 48 consecutive input positions.
  Within a changed group it still checks each value. It invalidates the
  corresponding output pages, each holding up to 64 alternating label and
  value fragments. Pages follow sorted output order independently of the
  input groups. Only invalidated pages need fresh joins and ASCII conversion.
  Joining all page bytes gives the full response.
* **Scattered edits.** Touching more than half the input groups selects a
  flat scan for the next sparse update. A flat scan discards cached pages.
  When the number of edits falls to at most one per 48 fields on average,
  the next sparse update can use pages again.

A cached page is valid until any of its value slots changes. Dense conversion
invalidates all pages. A failed write clears transient state. Rejected types,
widths and integer bounds are detected before writing and leave the previous
document intact. `clear()` drops the input, output, fragments and pages. Only
the label layout and any label-only integer template survive.

## Costs and limits

Dense numeric inputs, all-string inputs and wide localized changes were
promising on small synthetic development probes. Narrow rows, a few edits
scattered across many groups, mixed types that repeatedly defeat a probe,
or a switch from integer formatting to sparse updates can cost extra.
The two sample positions can also stay constant during a dense change.
Thresholds are heuristics. The tests establish output behavior and carry
no elapsed-time requirement.

Sorting costs O(n log n) comparisons. Checking a new tuple and finding
edits can still require reading every field, including long equal strings.
Publishing a changed document copies its complete output. Pages can keep
another encoded representation alongside the fragments and reply. The state
is bounded by the schema and current row size, with temporary storage for
new results during a call. Benchmark both checked and trusted callers on
equivalent inputs and include construction for short streams.
