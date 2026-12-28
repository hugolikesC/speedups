# When a requested version can share its predecessor's text

An editor that previews many versions can save memory by storing snapshots
only at requested versions and forks. The remaining question is whether a
snapshot needs a new string. The same issue occurs when a report generator
rewrites fixed fields in a large template, even for fields whose values
were just confirmed.

## Why request order matters

Consider a single chain of 64 edits to an 8192-character document. A status
field initially reads OPEN. Sixteen consecutive edits set it to OPEN, then
sixteen set it to HOLD, sixteen to WAIT and sixteen to DONE. Every version
is requested.

With increasing target IDs, each newly discovered path has one step.
The implementation compares the replacement with the existing field and
reuses the text on a match. With decreasing IDs, the first request discovers
the entire chain. All the other requests mark checkpoints on that chain.
The buffer path decodes a fresh snapshot at every checkpoint even when
every byte is unchanged. Reversing the requests leaves the same versions
and the same four distinct contents.

Another case alternates TEMP with OPEN and requests only the even
versions. Every individual edit changes the field. Each requested version
equals the original. Skipping writes that already match the field would
miss all the reuse in this example.

## A change counter for one live buffer

The demonstration in `audit.py` uses a single mutable ASCII buffer and the
last immutable snapshot. It maintains the number of positions that differ
from the snapshot. For each overwritten byte, subtract one if the old byte
differed and add one if the new byte differs. All other positions retain
their contribution. This preserves an exact count even when writes overlap
or undo earlier edits.

At a checkpoint, a zero count proves the entire string equal to the
previous snapshot. Otherwise decode the buffer once and reset the count
because the new baseline now matches it. Returning saved immutable strings
keeps earlier replies valid. The demonstration handles a single chain.
To apply it to a forest, initialize the counter independently for each
private buffer from the frozen parent and retain the same fork markers.

For a chain of width M with A edits covering P characters in total, Q
requests and C checkpoints differing from their preceding snapshot, the
demonstration takes O(A + P + Q + M(1 + C)) expected work. This includes
the initial buffer. Every write pays for extra comparisons in Python.
When each checkpoint changes, a bulk slice assignment and unconditional
decode may be preferable. A return to a much older snapshot also goes
undetected if it differs from the most recent one.

## Another limit with large integer values

A bound on the number of jobs visited can leave their arithmetic and
storage costs unbounded relative to the requested paths. In 256 jobs,
every fourth job is requested and depends directly on the zero root.
Each has release zero and duration one. The other 192 form an independent
chain with unit durations. Its first release is a 65536-bit integer and
all later releases are zero.

The ordered targets meet the quarter-coverage threshold exactly. A sweep
stores 192 distinct unrelated finish times, each still 65536 bits wide.
This adds 12582912 magnitude bits before object overhead. The reverse
order selects only the required jobs. The requested answers are all one.
Only a single input integer needs that width. Extending the unrequested
chain and growing the initial release therefore multiply the two costs.
For arbitrary precision schedules, marking the required ancestor set
before evaluation avoids computing unrelated values. This adds discovery
work on ordinary small schedules.

## Reproduction and observations

Run `audit.py` with Python 3.10 or later, supplying the original trial
module and then the proposed module as its two arguments. The independent
reference maps the origin and both unit vectors through each drawing
path, reads the newest draft write at each offset, and evaluates the
largest job bound from releases and remaining work. It checks the original
direct method and the proposed implementation against every result,
including types, order and repetitions.

The small cases cover all 24 legal forests on four nonroot IDs and all
65 ordered subsets of those IDs for each operation. Root and duplicate
requests are also exercised. Other cases include empty forests, sparse
and dense storage thresholds, long paths and the two adverse families.
The scheduling example checks the proposed sweep decision separately.

| Draft requests | Targets | Returned string objects | Objects with counter | Counter decodes |
| --- | ---: | ---: | ---: | ---: |
| Confirmations, increasing | 64 | 4 | 4 | 3 |
| Confirmations, decreasing | 64 | 64 | 4 | 3 |
| Changes canceled in pairs | 32 | 32 | 1 | 0 |
| Every field value new | 32 | 32 | 32 | 32 |

These are distinct string identities within the returned tuples in the
checked run. Identity sharing is optional. The counts exclude temporary
allocations, working buffers, traversal and bookkeeping. They establish
no runtime comparison.
