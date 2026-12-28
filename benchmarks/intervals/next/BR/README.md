# Sharing interval endpoints at binary cuts

For a fixed array, many different requests can be made from a small set
of starts and ends. An exact cache alone would need an entry for every
pair. This evaluator also stores the two pieces that meet at a shared
boundary. Each new pairing of known pieces costs one ordered join.

## Rules

Use `make(base, items, scan, join, identity, width=128, states=1)` with the
trusted interval interface. The implementation owns its storage and does
not instantiate `base`. It assumes valid inputs, immutable data, pure
callbacks and sequential calls. Scanning a concatenation must equal
scanning its two parts with their absolute offsets, passing the state
forward and joining contributions left to right. The join must be
associative with a two-sided identity. Empty ranges and zero counts
preserve the incoming state. No data or contribution is used as a key.
Validation, reentry checks and cache statistics are outside this version.

## Admission and reuse

Construction retains the input tuple and allocates empty caches. There
is no preliminary scan. For proper ranges the first lookup is an exact
cache of up to 4,096 answers, cleared as a group on overflow. Misses
shorter than 16 items and queries with multiple possible states use one
direct scan. Other misses use this rule.

1. Compare the binary positions of the first and last included elements.
   At their highest differing bit the first has a zero and the last a
   one. Clearing all lower bits of the last position gives a cut strictly
   inside the interval.
2. The first request across that cut scans directly. For ranges shorter
   than twice the block width, wait until a start or end recurs across
   that cut. Longer ranges can share interior blocks even when their
   endpoints differ.
3. Cache the suffix ending at the cut and the prefix starting there.
   Index them by first and last included position respectively. These
   keys lie on opposite sides. Only one state is possible on this path,
   so either piece is valid for any partner at the same cut.

Each side grows outward in whole blocks on demand. New blocks on the
left are prepended, those on the right appended. Each endpoint needs
at most one additional partial scan after the blocks are available.
For u distinct starts and v distinct ends less than one block from a
single active cut, at most u + v scans supply up to u times v pairs
before invalidation or eviction. Every join preserves original order.

## Work including startup

Run `python3 -B check.py path/to/interval.py` with the trusted reference
and Python 3.10 or later. Each method starts fresh. A minimum over 256
items uses width 128. The first 63 requests pair 32 starts with one end
and one of those starts with the other 31 ends. Then 961 previously
unseen pairs complete the grid. The last phase replays the grid.

| Phase | Queries | Reference scans / items / joins | Candidate scans / items / joins |
| --- | ---: | ---: | ---: |
| First row and column | 63 | 63 / 4,032 / 0 | 65 / 2,112 / 62 |
| Remaining new pairs | 961 | 961 / 61,504 / 0 | 0 / 0 / 961 |
| Exact replay | 1,024 | 1,024 / 65,536 / 0 | 0 / 0 / 0 |

These counts cover callback invocations and input lengths. Both paths
also pay for Python dispatch, slicing, storage and result handling. The
candidate pays for integer and tuple keys, dictionaries and admission
sets. Distinct endpoints may leave just this overhead. In a separate
32-query case an early shared start triggers admission, then endpoints
diverge. Both methods scan 2,049 items. The candidate makes 63 scans and
31 joins against 32 scans and no joins. A cheap scan or expensive join
can erase the benefit of reusing input.

## Edits, repetitions and limits

The first actual replacement copies the backing tuple to a list. Edits
commit in order, dropping partial-range caches and powers of changed
positions. A whole-array one-state query first scans directly. A later
changed snapshot can build a flat reduction tree with O(B) entries for
B blocks. Sparse edits invalidate paths to its root. Batches with at
least B/2 edits discard the tree and its admission history, even when
edits cluster. Arrays under three blocks use direct whole scans.

Repeated visits use a separate table per item. Entry k for a state
covers two copies of entry k−1, with the second looked up under the
first exit state. Only missing powers are built. A cold count c uses
at most S single-item scans and O(S log(c+1)) entries for S states.
Already available powers require O(log(c+1)) work.

The cut cache and power cache each reset independently at a budget of
max(8192, 4B, 63S) charged entries before the next use. One call can
add O(B+1) cut entries or up to 63S powers. Deleted powers still count
toward the budget until reset. Clearing and eviction pay for releasing
old entries. Contribution sizes and callback costs are additional.
The checks cover ordered opaque values, edits, offsets, saved answers,
cache turnover and counts through the largest supported 63-bit count.
