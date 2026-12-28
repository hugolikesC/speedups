# Transfer test on warehouse routing

**Verdict — the original policy loses on this application.** Learning where
keys differ recovers most of the lost reuse. This is a niche tradeoff when
whole-key discovery or frequent admissions are expensive. A full-key
dictionary with CLOCK replacement and a standard LRU both use fewer or
equal route computations on every case. I would start with either of those
for these floor plans.

## Contract and challenge

Each request supplies a fresh immutable 256-byte occupancy map for a 16×16
warehouse. The outside aisles are open. A one marks a blocked cell. Return
the complete row-major tuple of shortest four-neighbor walking distances
from cell zero, using −1 for unreachable cells. A breadth-first search is
the direct solver. Its adjacency lists are built once for all methods.
There are 256 lists of neighbors with 960 directed edges in total.

Every plan has the same length and the same first, middle and final bytes.
Thus the earlier three-byte tag always picks the same set and the same tag
inside it. Identity never hits. The trial takes precedence over a matching
protected entry and can hide it. A limited comparison budget then delays
discovery even when all plans fit in the cache.

Run `python3 -B independent.py` on Python 3.10+. Each method starts cold on
each stream. The harness checks every ordered distance tuple after dropping
the cache and inputs. It also reroutes all resident keys after each tree
request, checks the open-floor answer and enforces the comparison and depth
bounds. `Original` specializes the previous policy to this single tag and
width. A separate replay through `main(frozen)` with the unchanged original
class checked outputs, solver work, probes, comparisons, blocked checks,
admissions, promotions and total evictions against the specialization.

## Competing method and improvement

* **Full** indexes the actual bytes in a dictionary, with one lookup per
  hit. It uses a 16-entry second-chance queue. On eviction, clear and move
  marked entries to the back until an unmarked entry can leave. Mark on
  hits only. The two alternatives below use exactly this queue. A separate
  `functools.lru_cache(16)` provides another callback-count control.
* **Split** replaces the fixed tag with a binary decision tree over byte
  positions. Follow tests to a single leaf, then require exact equality.
  On a mismatch, locate the first unequal byte and split the old leaf on
  equality with its byte at that position. After insertion, reroute any
  victim and splice its sibling into the parent's place. A split separates
  both keys while preserving ancestor decisions. Removal preserves the
  route of every remaining key. Skip the next seven lookups after a failed
  full comparison, computing directly.
* **Prefix** stores a 32-byte prefix on admission. A failed
  `startswith` check can establish a difference for one eighth of a
  full comparison's length. A short failure permits a probe on the next
  request unless it is the third or later consecutive miss. A matching
  prefix still requires full equality. This trades bounded copying for
  earlier recovery. Split without the prefix isolates this effect.

Both tree methods apply to fixed-width, plain immutable byte keys and
deterministic pure computations with shareable, bounded immutable results.
A tree never answers from a partial comparison. For q contiguous requests,
at most ceil(q/8) full comparisons can fail, since each such failure forces
seven skips. Prefix adds at most 32q bytes of guard checks. Finding the
split point costs a second pass up to the first difference. At rest there
are at most 16 keys and results, 15 forks and 512 copied prefix bytes.
Insertion can temporarily add one key, one result, one fork and one prefix.
This uses established ideas from decision trees, memoization and CLOCK.

## Differential results

Counts below combine seeds 37 and 1429 with independent cold starts. The
unseeded deep case is counted once. Both full-key controls agree on solver
calls and neighbor examinations throughout.

| Workload | Requests | Original calls | Split calls | Prefix calls | Full calls | Neighbor examinations, direct / Prefix / Full |
|---|---:|---:|---:|---:|---:|---:|
| 12 recurring layouts | 768 | 755 | 178 | 31 | 24 | 600316 / 24244 / 18736 |
| Abrupt switches | 960 | 935 | 370 | 255 | 228 | 752024 / 199824 / 178732 |
| Unrelated scan | 384 | 384 | 384 | 384 | 384 | 302088 / 302088 / 302088 |
| One novel plan every eight | 400 | 242 | 386 | 57 | 50 | 315084 / 44660 / 39284 |
| Deep shared prefixes | 337 | 337 | 337 | 337 | 43 | 322176 / 322176 / 41112 |

The switch stream draws 144 plans from six layouts, scans 96 new plans,
returns to the first six for 96 requests, then draws 144 from six new ones.
The periodic stream starts with eight identical plans. Split then spends
each probe on the novel plan and skips all seven useful repeats. The prefix
test alleviates that failure when the difference is early.

**Counterexample.** Start with an empty floor, then repeatedly move a
single obstacle among 21 cells near the end, requesting each layout eight
times. The first difference always comes after the stored prefix. Every
probe after the first fails and skips the seven repeats. Both tree methods
use all 337 solver calls, plus 42 failed full checks and 9,573 byte pairs
to find split points. Prefix also copies 1,376 bytes. Maximum traversal
depth reaches 16 during eviction. The full-key controls need just 43 calls.

## Accounting and break-even

The following counts cover both switch streams. Every method delivers
960 full replies. Direct executes 960 searches. Solver visits and directed
edge checks, cache discovery and maintenance are recorded separately.

| Cost | Original | Split | Prefix | Full |
|---|---:|---:|---:|---:|
| Cells visited by solver | 198063 | 78204 | 54036 | 48331 |
| Probes | 178 | 638 | 757 | 960 |
| Input bytes sampled for routing | 534 | 2502 | 2996 | 0 |
| Successful / failed full comparisons | 25 / 113 | 590 / 46 | 705 / 0 | 732 / unknown |
| Prefix guard lengths / split search pairs | 0 / 0 | 0 / 1033 | 24160 / 1162 | 0 / 0 |
| Copied key bytes / eviction routing tests | 0 / 0 | 0 / 72 | 1664 / 95 | 0 / 0 |
| Admissions / evictions | 153 / 149 | 48 / 16 | 52 / 20 | 228 / 196 |
| CLOCK rotations | — | 12 | 12 | 12 |

Full receives 245,760 bytes of fresh keys for dictionary indexing and
performs 960 lookups, 228 insertions and 196 deletions. Reused object hashes,
internal collisions and actual native byte reads are implementation details.
Each full equality check is charged up to 256 byte pairs, even on an early
failure. Prefix has 50 short failures here. Each admission after the root
creates a fork. Each eviction removes one. Each CLOCK hit marks one line.
Original additionally performs 18 promotions and blocks 38 comparisons.
The printed LRU rows report solver work only.

Original sets up 16 slots and four debts per run. Full starts with an
empty dictionary and queue, the trees with an empty root and queue. Each
wrapper processes every request, including skipped probes. The harness
copies inputs through a bytearray for each method to avoid inherited
identity or cached hash advantages. That common setup copies two payloads
per input. Validation, instrumentation and workload generation are excluded
from algorithm counts.

On the switch streams Prefix saves 176 admissions and 176 evictions against
Full but performs 27 more searches and 21,092 more edge checks. To win, the
saved indexing and maintenance must cover those searches plus routing,
verification and prefix work. With no reuse, direct avoids all of this.
The counts do not establish any elapsed-time advantage.
