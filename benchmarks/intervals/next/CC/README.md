# Pay for interval summaries from observed reuse

`candidate.make` accepts the supplied interval factory arguments and returns
an independent evaluator for trusted inputs. The factory argument is unused.
Callbacks must be pure, obey the split law at the original absolute offsets
and combine immutable contributions associatively with a two-sided identity.
The evaluator does not inspect items or contributions. Only identical item
references skip writes, so equal values in distinct objects can cost extra
invalidation. Validation, reentry checks and diagnostics are outside this
implementation.

## Short and overlapping queries

Empty ranges return the entering state and identity. Partial ranges of up
to eight items go straight to the scanner. Larger ranges can reuse one of
256 exact replies keyed by both endpoints and entering state. A full cache
clears on the next insertion. Multiple-state ranges use these paths without
building summaries for unvisited states.

For a single state, split the array into tiles of one quarter the requested
width, rounded down with a minimum of one. A partial range spanning at
least four tile lengths can reuse a disjoint sparse table. The highest
differing bit of its first and last complete tile indices identifies the
boundary between two adjacent halves. Store suffixes ending there and
prefixes starting there. Joining the two selected summaries covers every
interior tile exactly once. Scan the two partial edges at their absolute
offsets and join in left-to-right order. A warm lookup needs at most two
scans of less than a tile and three joins.

A cold boundary gets one ordinary scan. Each such scan deposits one credit
per complete tile. Extending either side costs two credits per new summary.
If credit or space falls short, scan directly. Thus cumulative extensions
cannot exceed half the complete tiles already scanned on these misses.
This bounds construction volume even when small and large queries alternate.
It does not price the callbacks. With B complete tiles there are at most B
boundary records and max(4096, B) stored extensions. No global table is built.

## Changes and repeated steps

The first nonempty edit copies the tuple into a list. Changes clear exact
reply caches. At each dyadic scale a changed tile can spoil only one side
of one boundary. Truncate that side from its first affected summary outward.
Dense changes discard the directory. Releasing entries costs work too.

Single-state whole-array queries retain a separate answer. After a sparse
change between full queries, build a balanced reduction over blocks of the
requested width. Subsequent edits mark leaves for the next full query.
Rebuild affected parents once per level, carrying an unmatched child up
unchanged. A single dirty block needs one scan and logarithmically many
joins after setup. Changing at least half the blocks returns to direct
scanning. Stateful whole queries use the ordinary range path.

A repeated item always keeps its original index. Short runs use cached
binary powers. For S states and at least max(16, S) visits, follow the
deterministic transition graph to an existing path or a cycle. Store an
ordered route from each reached state to one cycle anchor. Then concatenate
the route, powers of a complete lap and a prefix of the lap. Every route to
the anchor fits in S steps. This costs O(S + log count) callback operations
on a cold long run and O(log count) on a known route, even for ordered
noncommutative joins. Short runs have the usual O(S log(count + 1)) bound.
The run cache holds 512 exact replies and at most max(8192, 63S) auxiliary
entries between calls. Editing an item drops its powers and routes.
`clear()` discards all summaries while preserving the current data.

## Checks and limits

Run `python3 -B check.py /path/to/interval.py`. The test counts callback
work on synthetic sequences, alongside differential and retained-answer
checks. The table gives totals for the supplied base and this evaluator.

| Stream | Quantity | Base | Candidate |
|---|---|---:|---:|
| 512 queries cycling over 64 intervals of length 24 | Scanned items | 12,288 | 1,536 |
| 192 distinct overlapping intervals | Scanned items | 32,885 | 25,781 |
| Same 192 intervals | Joins | 1,266 | 676 |
| 32 disjoint intervals of length 128 | Scanned items | 4,096 | 4,096 |
| One trillion visits on a 31-state ring | One-step scans | 31 | 31 |
| Same ring | Joins | 1,120 | 109 |

Cold misses still pay for bookkeeping. On another 128 ranges crossing a
shared boundary, scans rose from 263 to 283 and joins from 387 to 403
despite fewer scanned items. Cheap scans, costly joins, discarded caches,
large contributions or changing incoming states can favor direct replay.
The bounds count entries and operations, excluding contribution size.
