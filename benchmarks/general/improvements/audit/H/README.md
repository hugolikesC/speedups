# Reuse equal projected tables across different byte fields

Consider exporting repeated sensor readings across several machines.
Each channel has a different maintenance history. At the eight requested
sample positions, many machines have exactly the same readings. Comparing
whole channels misses this opportunity.

The reviewed projection assigns one byte code to each distinct requested
position, up to 256 positions. It gathers a short translation table from
each field and expands the codes through that table. This avoids repeated
source reads. The remaining cost is one full expansion per field, even
when the relevant bytes agree.

## A controlled distribution

The audit constructs 24 distinct fields of 2,048 bytes each. One byte
outside the request identifies each field. A list of 4,096 requests
revisits eight positions separated by 257 bytes. Every adjacent pair
jumps by at least 257, so the middle locality probe fails. All eight
positions appear in the first 512 requests. The small dictionary route
therefore applies. The fields can differ at the last selected position
to form one, three or 24 distinct tables.

The experimental `pooled` function in `audit.py` uses the unpadded table
as an exact dictionary key. On a miss it pads, translates and remembers
the resulting byte string. On a hit it appends another reference to that
immutable result. The dictionary belongs to one call with one fixed order.
Reusing a table across different orders without accounting for the codes
would give incorrect results.

Two equal tables yield the same byte at every request. Conversely each
table entry represents a position that appears in the request at least
once. A difference in any entry changes at least one output byte. Thus
table equality detects precisely the fields whose results can be shared.
Padding plays no role in the comparison.

## Work and limits

Both table methods gather 192 source bytes after discovering the codes.
The following counts cover expansion only. The logical output always
contains 24 entries of 4,096 bytes each.

| Distinct tables | Reviewed translations | Pooled translations | Reviewed bytes expanded | Pooled bytes expanded |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 24 | 1 | 98,304 | 4,096 |
| 3 | 24 | 3 | 98,304 | 12,288 |
| 24 | 24 | 24 | 98,304 | 98,304 |

With F fields, K requests, D selected positions and U distinct tables,
pooling adds F dictionary probes, hashing and comparing up to D bytes per
table under ordinary dictionary behavior. It retains U keys of D bytes.
Expansion changes from FK to UK bytes, plus F output references. The
experiment uses scalar table construction for clarity. A production
version could preserve the existing compiled gather and check its result
before padding. Short requests or predominantly unique tables can make
this a loss. With 24 distinct tables every lookup misses and the extra
storage buys no reuse. A bounded pool can cap retained keys at the cost
of missing distant repeats. Serialization still needs all FK logical
bytes if the receiving format cannot share repeated results.

The same test applies to printing a selected set of ingredients from
many distinct recipes or repeating a subset of measurements in several
report sections. It requires fixed deterministic
selection and immutable outputs whose identity has no specified meaning.
The demonstrated implementation covers one byte table per projection.

## Verification

Run `python3 -B audit.py trial.py improved.py` with the two inspected
source paths. A scalar reference checks complete replies, exact nested
types and order against both implementations. The audit retains the
replies and checks them again in reverse order after all subsequent jobs.
It also checks the experimental pool on every pick list with at most 256
distinct positions.

The tests enumerate all orders through length four over four boundary
indices, all four-place rankings over three times and every six-day
closure mask for each starting weekday. Further cases cross aligned page
boundaries, hit a late 257th position, exercise incomplete native word
batches and test resize ratios near division and clipping boundaries.
Two coordinate fields together distinguish all sampled source positions.
Changing private bytes must leave the result unchanged. Reversing both
the fields and the requests must reverse both axes of the result.

All 1,378 jobs agreed, with 434 resizes, 97 rankings, 478 calendars and
369 pick lists. The reverse pass checked 3,120 replies, including 364
from the experimental pool. For the three distributions the reviewed
method returned 24 distinct byte objects each time. The pool returned
one, three and 24 distinct objects respectively in this run. These object
counts describe storage reuse in this interpreter. They imply no timing
result or guarantee for other runtimes.
