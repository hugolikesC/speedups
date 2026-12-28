# Review of delayed admission for packed byte ranges

**Verdict — a useful niche optimization.** Tickets recovers recurring
work buried among one-off requests. Its advantage depends on the cost of
the range function, the reuse distance, the four sampled positions and
the ticket mapping. Even a working set of two distinct ranges can defeat
it. I found no wrong result under the stated contract.

## Independent transfer

I tested mean-square level for unsigned 8-bit PCM blocks. The answer is
the integer part of the average squared distance from 128, or zero for an
empty block. The same interface fits exact run counts for compression
planning and per-record histogram statistics. It requires ordered requests
already available, immutable plain bytes, valid bounds, and a fixed pure
signed 64-bit reduction whose value depends only on the selected contents.
For example, carrying a previous audio filter state across blocks would
invalidate this cache key.

`python3 -B independent.py` runs the standalone demonstration. Pass the
reviewed directory containing `experiment.py` as the only argument to
add the original Tickets and FullKeys engines. Every answer list is
compared with a direct loop in request order, including repeated and
negative tokens. Saved lists are checked again after dropping the engines.
The standalone plain policy also matches every original Tickets counter
after every batch in the combined replay. Lengths outside 32 through 256
bypass caching. Boundary tests include overlaps, empty ranges and a
second signed, position-weighted reduction.

Each of six fresh traces uses 64 buffers and 32 requests per buffer.
A request selects 128 bytes from one of 256 positions. The positions
rotate. Even duplicate blocks occupy separate positions. Per buffer the
common fixture zeroes 32,768 bytes, places 4,096 active bytes, freezes
32,768 bytes and constructs 32 requests. The same inputs reach all engines.
Block generation and answer verification are test harness work. Each
engine constructs 2,048 output pairs per trace. Discovering active ranges
by scanning the whole buffer, if required, would be an additional cost.

## Calls on identical complete outputs

Direct uses 2,048 calls and 262,144 kernel byte visits in each row.
Full is the reviewed 24-key slice LRU. My competing Now baseline retains
16 sampled keys, admitting on the first miss and replacing an unequal
candidate. It copies only on misses. All sampled engines require exact
equal-length verification before returning a cached result.

| Trace | Full | Now | Tickets | Fold | Spill |
|---|---:|---:|---:|---:|---:|
| Mixed | 2,048 | 2,048 | 1,570 | 1,571 | 1,568 |
| Levels | 2,048 | 2,048 | 2,048 | 1,674 | 1,669 |
| Pairs | 1,024 | 1,024 | 2,048 | 2,048 | 2,048 |
| Cold | 2,048 | 2,048 | 2,048 | 2,048 | 2,048 |
| Reverse | 2 | 2 | 4 | 2,048 | 4 |
| Clash | 2 | 2,048 | 2,048 | 2,048 | 2,048 |

Mixed interleaves eight recurring blocks with 24 fresh ones, changing
the recurring set halfway through. Reuse comes after 31 intervening
requests. Tickets avoids 478 calls and copies 2,048 key bytes. Both
eager methods copy 262,144 bytes. In Pairs each fresh block occurs twice.
Now copies 131,072 bytes and catches the second use. Tickets spends 32,768
key bytes on 256 admissions and evicts 240 of them without a hit.

Clash alternates two blocks differing only at byte zero. The four
samples are identical, but the mean squares differ. Tickets performs
47 failed comparisons and removals. Full needs only two calls. This is
a failure of the tag to separate contents, independent of ticket slots.

## One improvement — a second choice for pending tickets

The ticket weight is length plus the four samples weighted by 1, 3, 5
and 7. For a constant 128-byte range of level x this is 128 + 16x.
Taking the low seven bits uses only eight slots. Levels alternates two
groups of eight recurring levels from 120 through 135 amid 24 fresh
blocks per buffer. Each level continually displaces another pending
ticket. Tickets pauses four times and admits nothing.

Fold uses the low seven bits of `weight ^ (weight >> 7)`. Enumerating
all 32,640 distinct unordered pairs of constant levels finds 3,968
original slot collisions and 128 folded collisions, with no overlap.
These are slot calculations, not end-to-end hit counts. Replacing the
mapping outright creates a new failure. Reverse alternates weights
2,048 and 2,177, which map to different original slots but folded slot 16.

Spill keeps the primary mapping. On a nonnegative primary mismatch it
also checks the folded slot if different. It consumes an existing matching
ticket there, even if the primary was cleared. Otherwise it uses an empty
secondary slot when the primary is occupied, falling back to the original
policy elsewhere. It adds no ticket words. Tickets only affect admission.
A result still requires full equality with a key copied alongside that
result. An extra collision can change work or eviction order only.

This also has a counterexample. Request constant levels 128, 120, 121,
120, 120 in order. The pending 120 spills to 121's primary slot and is
displaced. Spill takes five calls against four for Tickets. For ordinary
mixed data it saves just two calls at the cost of 1,552 extra word reads.

## Accounting and decision

Each sampled probe reads four bytes and looks up one integer tag. A hit
adds an exact comparison and LRU promotion. Each probed delayed miss
writes one word and reads one unless removing a clash. Add the printed
extra reads for Spill. Spill placements are part of the writes, and
secondary ticket matches still compute the kernel. Full slices and
hashes 128 bytes per probe. Comparison counts are byte ceilings per
logical candidate, excluding dictionary implementation retries.

On Levels, Spill avoids 379 calls (48,512 kernel visits) against Tickets.
It also performs 1,664 probes versus 512, verifies up to 48,512 bytes,
promotes 379 times, reads 2,564 ticket words including 1,279 secondary
reads, writes 1,285 words and inserts 16 keys totaling 2,048 bytes.
Tickets reads and writes 512 words each. All delayed engines initialize
128 signed words. At this width their resident payload cap is 2,048 key
bytes plus 1,024 ticket bytes with eight-byte words. Full holds up to
3,072 key bytes and Now 2,048. These exclude results, tags, container
overhead and transient references, including keys awaiting release.

The avoided reductions must pay for those probes, equality tests, extra
arithmetic and maintenance. Byte verification alone can read as much as
the avoided kernel. No wall-time gain follows from these counts. Prefer
direct evaluation for cheap reductions or cold streams. Use immediate
admission for known pairs. A short miss streak can gate probes on cold
data, but a subsequent burst can fall entirely inside that pause. The
second choice is most plausible for expensive reductions with recurring
structured slot conflicts. It borrows familiar ideas from LRU admission
and multi-choice placement. No novelty claim.
