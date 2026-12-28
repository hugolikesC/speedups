# Evaluating a batch of conjunctions along either axis

Suppose two saved searches require the phrase `line` and the pair
`line`, `stop`. On the reports `line`, `stop`, `line stop`, the phrase
columns are (1, 0, 1) and (0, 1, 1). Intersecting them gives (0, 0, 1)
for the second search. Transposing the two search columns gives the
ordered replies (1, 0), (0, 0), (1, 1).

This implementation moves the inner loop over independent records or
rules into operations on whole byte columns. Shared short-circuit
evaluation packs one flag per rule and advances a single record through
the checks. The fixed groups method partitions rules by their first
requirement, and uses a flat loop for inventory. Here phrase searches and
inventory pack one flag **per record**. For calendars the inverse question
is particularly useful. Which rules would one appointment block?

These are applications of bitmap intersections, columnar processing and
an interval sweep. The choice of how to construct a column is specific to
the predicate. For example, a parts catalog could translate columns of
categorical attributes into allowed-product sets, then intersect them
for many saved component specifications. This requires a complete batch,
pure checks and answers that expose only the final conjunctions.

## Contract and argument

`improved(payload)` accepts the same kind, checks, rules and records as
the direct evaluator. It returns a tuple of byte strings, one per record.
Each byte is 1 for a passing rule and 0 otherwise. Repeated checks,
duplicate rules, empty rules and the input order are preserved. All
tables belong to one call.

For a batch of N records, the bit at position 8i represents record i.
Start with all N low bits set in their respective bytes. Intersecting
each required column retains exactly those records that passed every
check so far. A zero intersection can never recover. An empty conjunction
keeps all records. Little-endian conversion yields N bytes per rule.
Taking every Nth byte from each starting offset transposes those columns
into the requested rows.

### Byte phrases

Concatenate the reports without separators. For each demanded nonempty
phrase, find the next occurrence and identify the report containing its
first byte. Accept the match only if its end lies within that report.
On either outcome jump to the end of that report. If a match crosses a
boundary, a later start in the same report would end even farther past
it. A valid match in a subsequent report is still searchable, even if
it overlaps that rejected match. An empty phrase always passes.

Up to 256 reports, an extra byte per input byte records its owner.
Larger batches use binary search over cumulative ends. Equal ends from
empty reports are skipped by upper bound search. Build each phrase column
on demand. When just one record survives and a column is missing, test
that report directly. Its index follows from the position of the single
set bit. This local answer never enters the full-column cache.

### Inventory

For rectangular inventory with byte counts and at most four input
columns per used check, pack the rows once. A strided slice gathers the
stock of one part. A 256-byte translation table for its threshold returns
0 below the threshold and 1 at or above it. Extreme integer thresholds
give constant columns. Wider values, ragged rows, sparse use or other
numeric thresholds allow ordinary comparisons instead. If every used
check passes everywhere, all rows share one affirmative reply.

### Calendars

Assign each rule an integer counter in a separate lane of a large integer.
The lane has a high guard bit and enough lower bits for the longest rule,
rounded up to whole bytes. For each half-open window, add the vector of
its rule multiplicities at the start and subtract it at the end. Accumulate
the combined changes in increasing endpoint order. At any time the vector
then counts exactly the covering windows, including repeats. Overlapping
windows in one rule cannot cancel each other prematurely.

OR the vectors for all appointments on a schedule. A lane is zero exactly
when no appointment hit any required window. Its guard bit is still clear,
even when OR combines many different counts. Subtract the packed result
from a word with just the guard bits set. No lane borrows from its neighbor.
A guard stays set exactly for a zero lane. Shift, mask and extract the low
byte of each lane to emit the passing rules.

Integer spans up to both four times the number of appointments and 64
times the number of endpoints get a direct table of vector references.
Other spans use upper bound search. On schedules extending beyond the
table, binary searches clip the sorted appointments to its extent.
When the average number of appointments exceeds four times the number
of used checks, the implementation instead binary-searches each sorted
schedule for each used window and unions the failed rule masks. These
allocation and plan choices are heuristics.

## Work and limits

Let R be the number of rules, E their total entries, C the number of used
checks and W the number of machine words in an N-byte integer. Once the
columns are built, there are at most E intersections costing O(E W) work.
The transpose copies O(R N) bytes. Columns and temporary output occupy
O((C + R) N) bytes plus Python container overhead. A scan of long joined
reports for every demanded phrase can be costly. For joined length T, it
requires O(T + N) extra space, one unsuccessful find per materialized
nonempty phrase and at most one successful find per phrase per nonempty
report. Each success needs an owner lookup. Singleton tests are additional.
Inventory still processes up to C N threshold cells plus input packing.

For P appointments and U distinct endpoints, the sweep sorts U endpoints
and performs O(E + C + U + P) packed operations on rule counters. Each
such operation can touch all the machine words of R counters. The sweep
stores O(C + U) packed vectors and, when dense, O(min(P, U)) extra
references under the stated allocation caps. Sparse lookup adds up to
O(P log(U + 1)) comparisons. A very long rule widens every counter.

The following counts combine the two checked seeds. They describe
different operations with different costs. The fixed plan counts include
the tests of leading conditions.

| Application | Fixed plan | Packed method |
| --- | --- | --- |
| Phrase search | 1935 containment tests | 6509 joined bytes, 526 finds, 472 owner lookups, 1 singleton test |
| Inventory | 5376 comparisons | 5376 packed input bytes and 5376 translated cells |
| Calendar | 2346 window tests | 181 distinct endpoints summed across jobs, 4790 table entries, 2018 point lookups and 6 clipping searches |
| Nearly full inventory | 5376 comparisons | 5376 packed input bytes and 5376 translated cells |

The eight jobs also contain 2074 rule entries and require 26112 output
bytes. The table excludes such costs as building translation tables,
intersecting columns and rearranging output. Nearly full inventory may
favor the fixed loop, which can reuse an affirmative row whenever that
individual record passes.

A sharper loss arises with 20 reports and 26 rules sharing one leading
phrase. If just two reports pass that lead and every report contains
every trailing phrase, the fixed groups use 72 containment tests. The
column method issues 549 finds and 522 owner lookups because each
trailing column spans all reports. With no passing lead, the same method
needs only one find after setup. These counts establish no elapsed-time
ordering.

## Verification

Run `python3 -B check.py` with the original and rival Python files as
the two arguments, in that order. Use only reviewed modules because the
check imports them. It compares every row, binary value and container
type with direct evaluation for both seeds and additional inputs.
They include boundary-crossing matches, empty reports, sparse and dense
calendar spans, counter-width changes, repeated windows, large inventory
values and selective shared requirements.
