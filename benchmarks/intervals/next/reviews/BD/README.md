# Checking ordered interval results across edits and repetitions

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY`
with Python 3.10 or newer and trusted local source files. The script
loads the two supplied modules by path. It compares each engine with an
independent oracle after each call, then checks saved replies again after
dropping both engines. A discrepancy stops the run with a nonzero exit.
The case name and zero-based operation number identify the replay point.

## Ordinary editing

A text preview wraps words in 15 or 16 columns. A zero width forces a
line break. Hidden placeholders emit nothing. Each visible token records
its absolute source position, width, incoming column and Boolean break
decision. The oracle walks those positions directly, including repeated
visits to one offset. The scanner joins traces by ordered concatenation.
A blank contribution is `None`, including on nonempty hidden spans.

## Structural challenges

- An unwrapped preview edits both sides of several block boundaries.
  Partial reads can repopulate a leaf before the next whole-range read.
  Its ancestors still need repair. Duplicate writes, the clipped final
  block and multiple batches before a full read exercise these paths.
- Reading all 276 nonempty intervals of 23 tokens exceeds the exact
  range cache. A later edit turns a hidden token into a visible word.
- Counters with 64 and 65 states exercise both transition representations.
  Each step increments the state, returning to the item's restart mark
  after the last state. The result tracks length, total cost and the sum
  of costs weighted by one-based visit number. The last component depends
  on order. The oracle sums an initial run, arithmetic offsets for whole
  cycles and a final remainder directly, even for 2^63 minus one visits.
  Tests enter known paths before their chosen cycle cut, replace a
  recurring item, exceed cache capacities and clear the engines.

Items and nonempty summaries reject hashing, comparisons and truth tests.
Checks distinguish integers from Booleans and verify mutation replies.

The suite contains 1,089 API calls per engine. It covers selected histories
and cannot prove correctness for every callback. One limitation is visible
in the growing repeat requests. At a fresh position, counts 2 through 59
stop before the first cycle. The candidate can reuse individual transitions
but joins each prefix again, requiring 1,711 joins for those 58 requests
by inspection of the loop. This counts joins only.
