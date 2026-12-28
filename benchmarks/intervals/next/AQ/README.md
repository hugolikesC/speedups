# Sharing work across shifting intervals and repeated transitions

`candidate.make` implements the trusted-input subset of the interval
API. The base argument is unused. Operations require pure scans on
nonempty tuples, correct absolute offsets, finite integer states and
an associative ordered join with a two-sided identity. A split scan
must give exactly the same result as scanning the whole interval.
Items and contributions need no comparison, hashing or inverse.

## Locality and admission

The evaluator retains a bounded recent history and keeps longer summaries
where calls have shared work. Exact range answers, repeated positions
and each position's exact repeat answers use two generations of up to
128 keys each. A hit in the older generation promotes the entry.
Replacing a position removes its repetition history. Any effective
edit retires exact range answers. Clearing retains the current data.

**Ranges.** An ordered segment tree caches block results by incoming
state. Left results supply the state of the right child. Partial edges
are scanned at their actual positions. A cold whole-array request with
one possible state starts with at most four aligned pieces. A later
edit can expand one damaged piece into finer nodes while keeping the
other pieces. Edits touching at least half the blocks discard the array
index and let the next whole-array reduction scan directly.

**Frequent crossings.** With one state, a range of complete blocks
crosses a unique midpoint in the smallest aligned tree node containing
both endpoints. At that midpoint two lists can grow outward. One holds
ordered suffixes on the left and the other holds prefixes on the right.
A covered interior needs two lookups and one join. No overlap is counted
twice. This is a lazy form of a disjoint sparse table.

For distances a and b in blocks from the midpoint, ordinary binary
decomposition uses popcount(a) pieces on the left and popcount(b) on
the right. On an uncovered request the midpoint earns their sum minus
two credits, capped at the node width. Each missing entry costs one
credit. Until both extensions are affordable the tree answers instead.
Thus the total number of entries built, including replacements, is
bounded by the credits earned. A sudden shift to a distant endpoint
cannot by itself demand a large expansion at a cold midpoint. Sparse
edits trim only the part of each list crossing the edited block.
A previously cold leaf can still require a scan. Credits count potential
joins and do not price scans, callbacks or allocation.

**Repetitions.** Each item position defines a deterministic state graph.
One unfinished walk records ordered prefixes so nearby counts can share
work. On closure, choose the first repeated state as the cycle origin.
For each reached state store the distance and contribution to that
origin. Build those contributions backward by prepending each edge.
A path meeting a known route inherits its origin. For a long count,
consume the path to the origin, repeat complete turns and append the
residual prefix. All phases share one doubling table per cycle. Cache
the last multiple of 64 turns used as a prefix, leaving at most six
low bits to compose on a match. A count ending before the origin uses
the walk itself. Every one-step scan keeps the item's original offset.

## Costs and limits

For B blocks and S states, the tree stores at most O(B S) pairs.
A hot tree cover uses O(log(B+1)) nodes. Single-state midpoint lists
can retain O(B log(B+1)) entries. An edit batch pays for each write
in order and up to one tree path per affected block, plus releasing
discarded summaries. The first nonempty batch copies the input.
Only identical item objects skip writes.

A cold repeated walk needs at most S one-step scans and O(S + log(n+1))
work for count n, assuming bounded callbacks. Each retained position
can store O(S) edges and routes plus up to 63 powers per cycle. A
new entry phase before the origin can still require a long walk.
The bounds count entries. A contribution that grows with the represented
sequence can make prefix storage expensive. Rapid changes in locality,
cheap scans and short sessions can leave little benefit after setup.

## Checks

Run `python3 -B check.py /path/to/interval.py` with Python 3.10 or
newer. The checks include opaque inputs, ordered contributions, mixed
edits, retained replies, cache turnover and counts through 2**63 minus
one. The table reports logical callback counts from deterministic
examples. Each pair lists the reference first and the candidate second.

| Stream | Requests | Scanned positions | Joins |
|---|---:|---:|---:|
| Ranges alternating between two regions in groups | 768 | 1264 / 1008 | 4718 / 1081 |
| Growing prefixes from three starts | 285 | 97 / 97 | 796 / 282 |
| Long runs with changing entry phase | 98 | 195 / 195 | 12130 / 1145 |
| Whole array with 47 point edits | 48 | 2416 / 2144 | 449 / 410 |
| Clear before every whole-array request | 8 | 8192 / 8192 | 0 / 24 |

The last stream pays for 32 scan calls versus eight with the reference.
These counts exclude dictionary work, slicing, retained memory and
eviction. They do not establish an elapsed-time improvement.
