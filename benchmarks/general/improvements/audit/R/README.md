# Reuse a byte snapshot when only unused codes change

An editor can change a lookup table hundreds of times while displaying the
same image. A cache keyed by the entire table treats changes to unused codes
as distinct results. This can make rendering and retaining the snapshots
expensive even when the script itself is cheap to update.

## Test case

Consider a palette editor for indexed images, using the byte swap rules.
One 2,048-pixel image consists of alternating codes 0 and 1. The first
rule swaps 0 with 1. The second swaps 2 with another code, starting at 3.
Cycle that second code twice through a set of 64 or 65 choices. Count the
initial script as the first version. Finally replace the first rule with
a swap of 0 and 2.

During both cycles every image is identical. The final edit makes the
current second rule observable. With 65 choices, input 0 must now become
67. Discarding a seemingly irrelevant edit could give the wrong image.

The tested implementation uses a 64-entry least recently used cache of
full output tables for long sources. All edits address the two cursor sites,
so every changed command issues a render request without a tree switch.
At period 64, the second cycle fits. At 65, each reuse comes after 64
other distinct tables and therefore misses. A dense control image repeats
all 256 codes eight times.

## Alternative final cache key

The `projected` function in `audit.py` uses the same 64-entry capacity.
It lists distinct source bytes in first occurrence order and runs the
unchanged evaluator on that short sequence. Each resulting byte string
is an exact key for the displayed result. On a miss it constructs a
translation table from the short input and output and applies it once to
the entire source. The immutable answer can then be shared across edits.

Every rule acts on one byte independently. If two composed maps agree
on all codes in the source, their full results agree at each position.
Conversely, each listed code occurs somewhere, so any disagreement in
the key changes at least one position. This equivalence holds for the
final image. Internal products still need their full semantics since an
earlier rule may later send a pixel to a previously unused code.

| Source codes | Period | Versions | Distinct images | Full table misses | Projected misses |
| --- | --- | --- | --- | --- | --- |
| 2 | 64 | 129 | 2 | 65 | 2 |
| 2 | 65 | 131 | 2 | 131 | 2 |
| 256 | 65 | 131 | 66 | 131 | 131 |

The audit independently replays full tables from scalar rules through
an ordered dictionary and reads the alternative cache's miss counter.
For the two-code period-65 job this accounts for 268,288 source bytes
passed to final translation with full keys and 4,096 with projected
keys. Both methods still produce 131 ordered references. The audit also
counted 131 distinct retained byte objects for the original full keys
and two for projected keys on this job. Sharing is an observation about
storage and is never required for equality.

## Costs and scope

For an input of length m with s distinct bytes, building the short input
takes one additional pass over m bytes. For v versions the wrapper can
retain v short results of length s, hashes keys and builds a 256-entry
table on each miss. In the two-code example it reads 2,048 bytes during
discovery and produces 262 bytes of short results before expansion.
Script maintenance, object allocation and comparisons are additional
costs. These counts give no elapsed-time estimate.

The dense control saves no full passes and pays for discovery and
expansion. For production use, a renderer could use an existing palette
inventory and project the final table at the cache boundary, avoiding
the intermediate tuple of short results. It could keep the existing
cache for known dense sources. The same idea applies to a label editor
that remaps class IDs in a fixed segmentation mask. A changing source
requires invalidation. Rules involving neighboring pixels break the proof.

## Verification

Run `python3 -B audit.py trial.py improved.py` with the two reviewed files.
A scalar evaluator reapplies the full script to each byte after every
edit. Checks compare it with direct execution, the submitted improvement
and the wrapper. They require exact tuple and bytes types, order and
duplicates and recheck earlier results after later calls.

All 2,395 jobs agreed on 8,882 snapshots per evaluator. All 7,185 saved
reply tuples still matched after the last job. These checks cover the
cases described here and leave longer arbitrary edit histories unproved.

The small cases exhaust all two-command scripts and two successive
replacements over three swap choices, four signed deltas and four bit
rules respectively. Other tests cover empty inputs, every allowed delta,
all 64 test and toggle pairs, reversed and identical swaps and hidden
changes behind stock clipping. A 37-rule case jumps between endpoints
and the middle, visits all positions in scrambled order and then reverses
that order. Sources of 256 and 257 bytes exercise both rendering paths.
