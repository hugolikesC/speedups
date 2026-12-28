# Review of shared range reductions

**Verdict — a useful niche optimization.** The original 16-window example
survives independent checking. The batch pivot works particularly well when
requests overlap heavily but arrive out of endpoint order. On steadily moving
windows, the 16-request cap and 32-row admission threshold can cost most of
the available reuse. The method needs a fully queued workload and immutable
snapshots with pure associative reductions. Counts alone give no speed ratio.

## Test outside the original examples

A warehouse wants the net inventory change, lowest balance and highest
balance relative to zero for each reporting interval. Each row is a signed
stock movement. A summary is (net, low, high), including the starting balance.
When combining adjacent summaries, shift the second pair of extrema by the
first net before taking extrema. This is associative because it describes
concatenated walks. Reversing +5 and −5 changes the answer. An independent
oracle updates the running balance one movement at a time. Empty requests
return None.

The competitor is a two-stack sliding aggregate. With the same snapshot and
overlapping nondecreasing starts and ends, discard expired rows, add arrivals
and combine a front suffix with a back prefix. On transfer, prepend in reverse
pop order. Reset on a gap, reversal or snapshot change. No inverse, index,
forecast or preprocessing pass is used. All methods return every answer in
queue order. Direct callback counts follow exactly from the widths, one lift
per row and one fewer join per nonempty interval. The other columns count
calls to the same lift and join operations.

| Queue | Replies | Direct lifts / joins | Original lifts / joins | Original planning | Two stacks lifts / joins | Shared core lifts / joins |
|---|---:|---:|---:|---:|---:|---:|
| Width 512, step 2 | 16 | 8,192 / 8,176 | 542 / 555 | 491 | 542 / 1,066 | 542 / 555 |
| Width 4,096, step 1 | 128 | 524,288 / 524,160 | 32,888 / 32,992 | 3,928 | 4,223 / 8,443 | 5,105 / 5,216 |
| Scrambled endpoints | 128 | 524,288 / 524,160 | 33,715 / 33,819 | 4,035 | 383,005 / 526,645 | 5,932 / 6,043 |
| Width 31, step 1 | 192 | 5,952 / 5,760 | 5,952 / 5,760 | 192 | 222 / 609 | 5,952 / 5,760 |
| Width 96, step 8 | 256 | 24,576 / 24,320 | 4,600 / 4,769 | 6,091 | 2,136 / 4,437 | 4,600 / 4,769 |
| Disjoint groups of 16 | 128 | 8,192 / 8,064 | 632 / 736 | 3,928 | 632 / 1,240 | 632 / 736 |
| Alternating snapshots | 32 | 4,096 / 4,064 | 4,096 / 4,064 | 63 | 4,096 / 4,064 | 4,096 / 4,064 |
| Three-window bridge | 3 | 8,192 / 8,189 | 8,160 / 8,158 | 31 | 4,096 / 8,190 | 8,160 / 8,158 |

The two 128-window queues with 524,288 requested rows have the same total
length and union. The scrambled queue independently permutes starts and ends
over 128 offsets, using no duplicate ranges. The stack method resets 93 times
there and makes more joins than direct. Conversely, the 192 short windows
are all distinct. On that family the original adds 192 starts without saving
a callback. The stack holds at most 31 entries and needs just 831 callbacks
against 11,712. The original factor-two partition bound permits only the
original eligible groups, so neither result contradicts it.

## Improvement implemented in independent.py

Preserve the original leaf partitions. After a full leaf of 16 requests,
try to group up to 16 consecutive leaves on one snapshot while retaining a
common interval [P, F) of at least 32 rows. Keep one rejected leaf for the
next pass. A nonfull leaf ends the search because the original maximality
test already rules out appending the next request.

Fold [P, F) once. For a leaf whose local pivot is p, prepend rows P−1 down
to p, obtaining its right fold through F. Every end in this leaf is at least
F. Continue the usual ordered right sweep and left prepends. Associativity
and unchanged operand order give the same values. No monotonicity assumption
or inverse is needed. The method also handles a final singleton.
This applies common subexpression elimination across batches. The competitor
uses the familiar two-stack aggregate queue. No novelty claim is made.

For b merged leaves and c = F−P, the exact savings are **(b−1)c lifts and
(b−1)(c−1) joins**. Each leaf otherwise folds the same c rows within its
right sweep and uses the same number of stitches. The program checks both
identities. On the long and scrambled queues c is 3,969 and b is 8. Each
avoids 27,783 lifts and 27,776 joins beyond the original. A fringe outside
the shared core can still be visited once per leaf.

## Cost and limits

The original planning column uses its published unit model including
admission, sorting, shifts, slots and replay. The shared-core version still
pays that entire column. It emits one four-field descriptor per leaf, tests
whether to start a group and retains up to 16 descriptor references plus
one lookahead, one extra common summary and the original leaf scratch.
Each candidate probe performs one identity test and three bound comparisons.
Count one pending insertion and one replay per buffered header, one fold setup
per root and one summary use per attached leaf. There is no cross-call cache.
The long case has eight descriptors, eight buffered headers, seven probes,
one setup and eight uses. The disjoint groups waste seven probes and seven
buffered headers with no savings. The extra layer can plan up to 16 leaves
before the first answer, including a possible rejected candidate. Skip it on
short queues or when immediate delivery matters.

For two stacks, the log reports admission tests, resets, transfers, top reads
and peak entries. Each lift pushes one entry and each transfer pops and
pushes another. Including expiration, resets and final disposal, total pushes
and removals each equal lifts plus transfers. The short case uses 957 tests,
one reset, 217 transfers, 395 top reads and 439 pushes plus 439 removals.
The long case uses 637 tests, one reset, 4,096 transfers, 4,222 top reads
and 8,319 pushes plus 8,319 removals. Its 4,096 retained entries can rule
it out when memory is tight.

All methods emit the same number of replies. Input creation, output collection,
interpreter overhead, allocator behavior and instrumentation are excluded.
These operation types have different costs. Pay for sharing only when saved
callback work exceeds the extra planning and traffic. On the long case the
new layer performs 882 more lifts and 3,227 fewer joins than two stacks.
Expensive lifts alone could reverse the preference.

## Replay

Run `python3 -B independent.py` for the standalone reproduction. With the
reviewed directory on PYTHONPATH, run
`python3 -B -c 'import independent, experiment; independent.main(experiment)'`
to compare against the original module as well. The original was checked
for every answer and all reported leaf lift, join and planning counts.
Additional checks compare byte concatenation directly with slices for empty,
duplicate, reverse, cap-boundary and mixed-snapshot queues. Two interleaved
300-reply runs retain results through later calls and iterator destruction.
Byte concatenation is used for order checking only because copying costs vary.
