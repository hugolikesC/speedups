# A fixed invalidation table versus exact tracking

**Verdict — a niche result.** Two table reads per active write are real.
That is a useful fixed-space design for a few hot results with well-separated
address fingerprints. The number of computations retired by those reads
depends on address layout. A single dictionary lookup can also determine
the exact affected set if per-dependency space is available.

## Transfer to room scheduling

Each query returns the complete chronological tuple of maximal free
intervals of at least three ticks in a 192-tick room calendar. One header
lookup selects the room and address stride. All 192 point reads matter,
including missing reservations. A caller supplies a repeating delivery
tag. Each round writes once and rotates the four queries. Results and tags
are compared in order against recomputation after destroying each cache.
Mutations supply their keys directly. Starting from independent snapshots
would require charging for difference discovery or discarding all state.

These are fresh tests with 48 rounds, 192 replies and 48 binding changes
per case. They include the first requests and every admission attempt.
Room IDs occupy the high 32 bits of an address.

- **Far** inserts reservations in a fifth calendar, in a different time range.
- **Parallel** inserts reservations in the same time range of that fifth
  calendar. The changed addresses have the same low 18 bits as watched
  addresses. No requested room actually changes.
- **Stride** keeps the far writes but interleaves time slots 2,048 addresses
  apart. It defeats the proposed packed representation.
- **Edit** inserts and deletes an actual reservation, redirects a header
  to another room, then restores it. Repeat with rotating rooms.

A smaller independent counterexample needs no high-bit alias. Read
addresses 0 and 513, then write 1. The first byte for 1 matches 513 and
the second matches 0. The intersection retires the result. The extra
miss is conservative and preserves the answer.

## Alternatives

**Reverse** inverts the dependency relation. A dictionary maps every
observed address to a four-bit owner set. One list per slot contains its
distinct addresses. A write removes the owners from the live set. On
replacement the slot unlinks its old edges before recording new ones.
This costs one dictionary probe per active write, one list append per
new edge and a later traversal of retired edges. Its space grows with
the four traces, including retired entries awaiting replacement.

**Pages** uses locality to bound that index. Divide an address by 128.
The quotient keys a dictionary containing at most 14 pages. Each value
is a 512-bit integer whose 128 nibbles are owner sets, one per offset.
One dictionary lookup and a bounded shift select the exact owners on
a write. Before reusing a slot, remove its live bit and AND every word
with the mask of surviving owners replicated across all nibbles. Delete
empty words. If a fifteenth page is needed during a fill, make only the
incoming slot invalid and stop recording its reads. Its partial bits
cannot become valid again because the next fill clears them first.

For either index every read of a valid result has its owner bit set at
that exact key. Every notified write to that key therefore kills the
result. A hit has the same read trace by determinism. This requires
sequential, pure computations with immutable values, no hidden reads and
a notification for every potentially changed binding. Invalidating a
key does not modify any returned tuple.

The optional comparison loads just the reviewed implementation, using
its Memo controller for all three indexes. This holds routing, second
touch admission and deferral constant. The standalone run instead uses
the independent Eager controller, which fills on a first miss. A first
touch can be especially wasteful on cold roots or rejected traces.

## Measured work

All full replies matched. Direct evaluation uses 37,056 store reads in
each case. Here are the matched-policy results. A hit skips 193 reads
and one calendar scan. Probes count writes while any result is live.

| Family | Index | Reads | Hits | Fills | Read notifications | Active probes | Cleanup |
|---|---|---:|---:|---:|---:|---:|---|
| Far | Original | 1,544 | 184 | 4 | 772 | 46 | 0 sweeps |
| Far | Reverse | 1,544 | 184 | 4 | 772 | 46 | 0 edges |
| Far | Pages | 1,544 | 184 | 4 | 772 | 46 | 15 pages |
| Parallel | Original | 37,056 | 0 | 28 | 5,404 | 7 | 3 sweeps |
| Parallel | Reverse | 1,544 | 184 | 4 | 772 | 46 | 0 edges |
| Parallel | Pages | 1,544 | 184 | 4 | 772 | 46 | 15 pages |
| Stride | Original | 1,544 | 184 | 4 | 772 | 46 | 0 sweeps |
| Stride | Reverse | 1,544 | 184 | 4 | 772 | 46 | 0 edges |
| Stride | Pages | 37,056 | 0 | 28 | 5,404 | 0 | 378 pages |
| Edit | Original | 37,056 | 0 | 28 | 5,404 | 7 | 3 sweeps |
| Edit | Reverse | 10,422 | 138 | 27 | 5,211 | 46 | 4,439 edges |
| Edit | Pages | 10,422 | 138 | 27 | 5,211 | 46 | 222 pages |

The standalone first-touch controller uses 772 reads on Far and Parallel
with either exact index, and 9,843 on Edit. On Stride the packed version
rejects 192 fills and does all 37,056 direct reads. The uncapped version
still needs only 772 reads. Admission matters even with identical indexes.

### Setup and maintenance

- Each run builds 147 initial bindings. Cached variants check 192 slots
  and receive 48 change notifications. Matched runs make 184 validity
  tests. The candidate is examined on each miss except deferrals. All
  zero-hit matched cases defer 136 misses. The script prints these counts
  separately, along with actual index lookups during recording (build),
  stores, rejected fills and peak dictionary cardinality.
- The original starts with 1,024 zero bytes. Each read notification
  performs two byte updates and each active probe reads two bytes. One
  sweep visits four owners, builds a 256-byte translation map and
  translates 1,024 bytes. A low probe count can mean all results died.
- Reverse starts with an empty dictionary and four lists. It holds up
  to 772 keys and 772 list edges here. Each trace lookup can add one
  mapping update and list append. Unlinking visits each old edge once,
  with a lookup and update or deletion. Remaining entries die at teardown.
- Pages starts with an empty dictionary. Each fill constructs a 512-bit
  keep mask and snapshots at most 14 page IDs. Each cleanup visit masks
  one word and updates or deletes the mapping. Active notes each cost
  a dictionary read and, when accepted, one word update. On Stride the
  28 rejected fills make 420 such reads and 392 updates. Later notes
  still test slot validity. Other families peak at nine pages. Fourteen
  packed words and fourteen 64-bit page IDs have 1,008 bytes of logical
  payload. Python integers, the dictionary, temporary IDs and masks add
  overhead, so the Python implementation uses more than 1 KiB.
  All caches also hold up to four results and controller state.

On Parallel the packed index avoids 35,512 reads and 184 scans versus
direct. That must pay for admission, 772 trace lookups and updates,
15 page visits, 46 active probes and delivery of every change notification.
Count scan work apart from reads. On Stride it cannot break even on
avoided reads. If the application knows a required range spans more than
14 pages, skip recording that query or use a different index. Without
such knowledge, the capacity check declines admission as soon as it can
prove overflow. No wall-time or universal advantage follows.

## Replay

Run `python3 -B independent.py` for the standalone demonstration.
Pass the directory containing the reviewed `experiment.py` as the sole
argument for the matched comparison. The checks also cover repeated
reads, shared owners, absent keys, slot reuse, overflow and replies kept
after cache destruction. The results cover these deterministic families
with complete write notifications. The packed layout adapts familiar
inverted indexes, bitmap containers and dependency invalidation.
