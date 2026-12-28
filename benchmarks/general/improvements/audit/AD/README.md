# Recovering regular record spacing after a missing match

A multiplexed recorder can lose a reading while keeping its time slot. That single change can disable strided processing for an entire window. The same issue arises when a scanner selects every eighth label on a conveyor and one label is unreadable.

## A one-byte change

Use 4,096 records and call a record live if it survives pixel clearing, is copied as an order, or contributes to a cycle. Place one live record at the start of each period. Change only the decision byte of the last live record so it becomes inactive. Every earlier period is still intact.

The submitted method checks the first four periods and then compares all complete periods at once. The missing hit rejects the full comparison. A second attempt waits until the window ends. A cycle consumer now handles each singleton separately. The pixel and order consumers count transitions before deciding how to copy. The periods here put the transition count just below their bulk thresholds after the deletion, so both copy individual spans.

## Recovering the intact prefix

The demonstration in `audit.py` uses the first two hits to infer a period d. The first hit is a singleton, so the unit consists of one live flag and d − 1 inactive flags. Verify four copies, then check only the remaining complete periods. If that tail fails, binary search for the first broken period. Each comparison starts at the end of the already confirmed prefix. A successful comparison advances that boundary. A failed one lowers the upper bound on the number of perfect periods.

Every confirmed period ends in an inactive record. Thus each hit is exactly one maximal cycle, including the last hit before the damaged region. Strided views also preserve order and pixel position. Resume at the first unverified byte and search normally, so a partial period or a new run crossing the window edge is still visible.

Full-tail attempts cover disjoint spans. During a retry inside such a span, verification grows by at most the number of periods already proved. The lengths of the bisection comparisons decrease geometrically. Repeated failures to establish four periods double the distance to the next attempt up to 4,096 records. This limits repeated work on irregular inputs, though it may skip a newly regular section. It never skips ordinary record processing.

## Observed work

After checking the public functions on ordinary bytes, a separate replay forwards flag operations through a counter. The table covers the damaged windows. It includes the search for a second hit in the number of `find` calls. Pattern bytes are the lengths offered to `startswith`. A mismatch may stop the comparison early.

| Consumer | Period | Surviving hits | Submitted finds | Recovery finds | Prefix tests before and after | Pattern bytes before and after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pixels | 32 | 127 | 256 | 4 | 2 and 9 | 4,224 and 8,032 |
| Orders | 8 | 511 | 1,024 | 4 | 2 and 11 | 4,128 and 8,152 |
| Cycles | 2 | 2,047 | 4,096 | 4 | 2 and 13 | 4,104 and 8,182 |

On all three intact windows both methods issued four finds and two prefix tests each. On the damaged pixel and order windows the submitted copy path also counted edges across 4,096 bytes. Recovery still needs to generate all 2,047 cycle triples in the last row. These counts exclude flag construction, allocation, data movement and output construction. They give no elapsed speed comparison.

The tradeoff reverses on 4,095 cycle decisions with alternating gaps of one and two inactive records. The submitted method issued 3,278 finds and one prefix test. Recovery issued 3,289 finds and 12 prefix tests with no strided group. The demonstration isolates the prefix rule. A production version could keep the submitted dense pixel and order paths and apply bisection only after a four-period match followed by a rejected tail. Its usefulness depends on how often sizable regular prefixes survive.

## Correctness checks

Run `audit.py` with the original module followed by the improved module as arguments. An independent record loop checked all 3,696 jobs against the original direct implementation, the submitted improvement and the prefix demonstration. All 11,088 full replies matched in values, order and exact nested types. The audit rechecked 144 retained replies after subsequent calls.

Tests include every binary decision string through length nine for all three operations, each possible single flip of a 101-record pattern, every decision byte, duplicate order lines, empty input, full-domain selection and maximum-energy sums across reduction boundaries. Repeated damage tests span two windows. Another 270 comparisons recomposed split replies near the window boundary. Cycle joins shift right-hand indices and merge touching intervals by adding their energies. No mismatch appeared in these bounded tests. The demonstration assumes native unsigned word sizes of four and eight bytes, as in the original implementations.
