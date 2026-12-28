# Reusing calculations across queued edits

**This is a useful niche optimization.** The reviewed mask algorithm correctly
shares work on a new image-processing workload. Its default guard can discard
all reuse after inspecting four atypical requests. A small cache spanning block
boundaries can use fewer calls, but high turnover reverses that result. These
are counts of work on synthetic inputs. There is no elapsed-time conclusion.

## A controlled order effect

Each patch selects one 8×8 image tile and updates a sequence number. Every
complete state differs. Each view reads the selector and 64 pixels, then
returns 36 integer means over 3×3 neighborhoods in row order. That is 65
state reads and 324 pixel contributions per execution. No dependency list or
specialized tile key is supplied to any reuse method.

Each 64-request block in **front** and **back** has exactly the same tile
frequencies. Four common tiles occur 15 times each and four rare tiles occur
once each. Only the placement of the rare group changes. Put it first and
the four-call guard gives up, even though 60 positions remain. Put it last
and the common calls have already filled 56 other slots. The unguarded claim
of one call per distinct read sequence per block survives both orders.

| 256 replies each | Writes | Direct | Adjacent | Guarded | Unguarded | Scan 8 | Tree 8 | Tree 64 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Eight rotating tiles | 512 | 256 | 256 | 32 | 32 | 8 | 8 | 8 |
| Rare tiles first | 512 | 256 | 256 | 256 | 32 | 8 | 8 | 8 |
| Rare tiles last | 512 | 256 | 256 | 32 | 32 | 8 | 8 | 8 |
| Five writes per patch | 1,280 | 256 | 256 | 256 | 32 | 8 | 8 | 8 |
| Nine rotating tiles | 512 | 256 | 256 | 36 | 36 | 256 | 256 | 9 |
| One pixel edit every 13 requests | 532 | 256 | 256 | 48 | 48 | 160 | 160 | 27 |
| Unique final field after 32 reads | 512 | 256 | 256 | 256 | 256 | 256 | 256 | 256 |

The entries after writes are actual view calls. The last row uses a tuple of
33 fields instead of a tile. Calls alone omit substantial bookkeeping.

## Independent baseline and change

The initial dictionary has fixed integer keys. Patches only assign existing
keys and the whole queue is replayable. Views must be deterministic, depend
only on successful indexed reads, and return immutable values. Results and
the final state are observed by value. Every patch still runs in order.

The scan baseline first finds every key ever assigned a value different from
its initial value. On a miss it records the first occurrence of each such key
read by the view and its value. It tests these records in insertion order,
stopping each comparison at the first mismatch. An empty record is valid.

The improvement indexes these same records as a decision tree. A node stores
the next varying key to read. The current value selects an edge. A missing
edge triggers a fresh execution and insertion. Leaves hold answers including
`None`. Fixed reads always agree and repeated reads see the same snapshot.
Inductively, equal paths force the same next varying read or return. The
tree and scan thus make identical calls at equal capacity. Both clear the
cache on a miss when full and keep it across 64-request boundaries. Capacities
8 and 64 count answers, without assuming a known working set.

## What the counters include

All methods copy the initial state (581 fields for tiles, 33 for the last
row), apply all writes, save 256 answers and return the final dictionary.
Guarded grouping also slices four blocks and examines 256 patch lengths.
For rare-first it indexes 512 writes across eight block-key entries, builds
256 spans and 32 masks, does 16 probes and intersections, then bypasses
240 positions. It processes 82,944 pixel contributions versus 10,368 unguarded.
Grouping scatters one extra answer per avoided call.

On that same input, both independent caches perform 512 initial-value checks,
452 set insertion attempts and retain two varying keys. Eight misses use 520
state reads and as many membership tests, eight recorded values and 2,592
pixel contributions. Scan uses 1,592 validation reads. Tree uses 255 validation
reads, each with one edge lookup, then eight insertion steps with an edge
lookup and new edge each. Adjacent reuse checks 510 edits and records 16,640
reads. The reduction in calls versus grouping comes from
retaining records across blocks. The tree reduces validation versus scanning.

Discovery costs one pass over the queue and its writes. Each recorded read
assigns a path entry. A tree lookup visits at most the number of varying keys
on a path, while scan can test that many per resident record. Each tree
insertion walks the entire recorded path again. The script counts tree edges
or scan entries created, retired at resets and live at peak. Each tree has a
root and one child per edge. Each node holds a dictionary, and each miss
also uses a temporary read path. Each reset drops a full cache of replies.
Teardown releases remaining records. Cache space is bounded by the varying
set plus capacity times maximum distinct varying reads, apart from results.

## Where sharing loses

Nine rotating tiles overflow the eight-entry cache every cycle. It makes
31 resets, creates 256 edges and retires 248 before teardown. Grouping wins
on calls. With the unique final field, tree 8 adds 7,887 validation reads
and 8,448 insertion steps to 8,448 view reads, saving zero executions.
Guarded grouping still indexes 512 writes and constructs 636 spans. Prefer
direct replay for cheap or consistently unique calculations. The tree is
attractive when expensive views recur across blocks with short varying paths
and few distinct records. Its whole-queue varying set can exceed the storage
of a single block. This uses familiar memoization, dynamic read tracking and
trie lookup.

## Reproduction

Run `python3 -B independent.py` with Python 3.10+ for the standalone comparison.
To include the reviewed implementation, import its `experiment` module and
call `independent.main(experiment)`. The checks compare every ordered answer
and final dictionary to plain replay, recheck saved results after other runs,
and test 1,296 short branching queues plus lengths around block boundaries.
