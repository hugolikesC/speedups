# Delay the key copy until a byte range looks reusable

A sparse view over a large packed buffer can have both a tiny recurring set
and thousands of one-off items. A full-key cache pays to prepare keys for
both groups. Here a small table of hints decides when to spend memory on an
exact key. Every reuse still requires byte equality.

## Contract and use

```python
from experiment import Tickets, layout

view = Tickets(layout)
assert view.run(b"xA\tB!", [(91, 1, 4), (91, 0, 1)]) == [(91, 9), (91, 1)]
assert view.run(b"A\tB", [(4, 0, 3), (5, 0, 3)]) == [(4, 9), (5, 9)]
```

Use one engine per fixed deterministic function and configuration. The
function accepts plain bytes and valid half-open bounds. Its signed 64-bit
integer result depends only on the bytes in that interval. It must have no
observable side effects. Calls are sequential. The caller already supplies
active ranges in order. The returned list preserves every integer token,
including duplicates. Offsets and tokens may change on every call. Creating
an active list by scanning a larger collection would cost extra.

The examples compute maximum text width with tab stops, horizontal contrast
of a grayscale scanline, and the opening stock needed to avoid a negative
balance given a series of signed movements. All three read each selected
byte once per computation. A starting column, neighboring pixel or other
outside dependency must be fixed per engine or handled separately.

## Admission, reuse and eviction

* For lengths 32 through 256, combine length and four sampled bytes into
  one integer. Probe a 16-entry LRU by that integer. On a hit candidate,
  compare the saved key with the supplied range using `startswith`. The
  lengths agree by construction, so this tests the entire range. Return
  the stored result and promote only on equality.
* Compute misses directly on the range. A weighted sum of the samples and
  length selects one of 128 signed words. Store the integer hint there.
  On seeing it again in that slot, clear the word and save a copy of the
  current key with its current result. Evict the least recently used entry if full.
  A mistaken admission can waste space. It cannot authorize reuse.
* A failed equality check removes that resident and sets its slot to −8.
  Ordinary misses count it back to zero without admission. Another failed
  check in the same slot restarts the countdown.
  After 128 consecutive probed misses the next 384 eligible requests run
  directly. Other lengths always run directly. These limits are heuristics.

The table starts empty. Every inserted result came from the exact bytes
saved beside it. The equality rule preserves this invariant through
collisions, relocation and eviction. No input ID or parent buffer needs to
survive. At most 16 keys of 256 bytes each, 16 results, 16 integer tags and
128 signed words persist, plus Python container and tuple overhead. The
demonstration also keeps cumulative counters, unnecessary for the policy.
A hit can still read the whole range. Worst-case per eligible request is
one kernel invocation plus linear comparison or copying and bounded table
work. No full-range hash is required. Integer dictionary hashing remains.

## Reproduction and work counts

Run `python3 -B experiment.py` and `python3 -B check.py` here. The first
compares every ordered output with direct evaluation. All methods see the
same 64 buffers of 4,096 rows of 128 bytes. The fixture rotates the packed
rows and assigns fresh tokens each frame. Generating each input takes two
slices totaling 524,288 bytes and a concatenation of the same size, apart
from base data and request generation. This setup is shared. The methods
take the existing buffer and never repack it.

Mixed selects eight recurring and 24 fresh rows per frame. Focus selects
12 recurring and four fresh. The recurring group changes halfway through.
FullKeys gives an ordinary full-slice LRU 24 entries. At this width its
3,072 key bytes match 16 keys plus 1,024 bytes of tickets on this host.
Python heap overhead differs.

| Workload | Direct calls | FullKeys calls | Tickets calls | FullKeys key bytes copied | Tickets key bytes copied | Tickets comparisons, byte ceiling | Tickets inserts / LRU evictions |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mixed, each application | 2,048 | 1,901 | 1,571 | 262,144 | 2,048 | 61,056 | 16 / 0 |
| Focus, text | 1,024 | 280 | 306 | 131,072 | 3,072 | 91,904 | 24 / 8 |
| Focus, contrast or stock | 1,024 | 280 | 305 | 131,072 | 3,072 | 92,032 | 24 / 8 |
| Unique scan | 2,048 | 2,048 | 2,048 | 262,144 | 0 | 0 | 0 / 0 |
| Same samples, distinct tails | 2,048 | 2,048 | 2,048 | 262,144 | 6,016 | 6,016 | 47 / 0 |
| Consecutive pairs | 2,048 | 1,024 | 2,048 | 262,144 | 32,768 | 0 | 256 / 240 |

Multiply calls by 128 for kernel visits. The last three rows use contrast.
Each FullKeys probe prepares a fresh slice for dictionary hashing. The
program charges one key length per logical hit for comparison, excluding
internal dictionary retries or reordering comparisons. Each Tickets probe
loads four bytes and performs one integer lookup. Each probed miss writes a
ticket and reads one unless it is a clash. Each hit promotes once in either
LRU. Inserts, evictions, clash removals and peak live key bytes are printed
separately. Direct does none of that cache work. Each method constructs the
same number of output pairs.

In Mixed the 477 avoided calls must pay for 2,048 gates and probes (8,192
sample loads), 477 verifications and promotions, 1,571 miss updates and 16
copies and inserts, plus setup. This can make sense when per-byte computation
costs far more than native byte comparison. For an already cheap bulk
operation, use Direct. These counts do not establish elapsed-time savings.

## Failures and related techniques

In Focus the ordinary LRU saves more calls. Pairs are worse still. Admission
on the second appearance comes too late to yield a hit. Each negative case
triggers four pauses and leaves 512 probes. The shared-sample case also
forces 47 false candidates and removals. A hot phase entirely inside a pause
can be missed. Competing hints in one slot can prevent admission indefinitely.

This combines familiar memoization, LRU eviction, second-reference admission,
compact lookup tags with full verification, and backoff. I know related
ideas from 2Q and TinyLFU. Here a ticket records just a hint or a short
countdown. It carries neither a result nor an exact history. No novelty claim.
