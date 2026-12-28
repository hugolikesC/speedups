# Reusing unchanged byte ranges in sorted JSON snapshots

The public encoder caches name and payload text. On its fragment path a changed version vector still triggers a full text join followed by conversion to ASCII bytes. Even fresh IDs that serialize to exactly the same JSON can cause both full passes. The prototype in `audit.py` tests two ways to reduce this work while returning complete immutable bytes.

## Exact reproduction

From the directory containing this audit, set `REPOSITORY_ROOT` to the repository directory containing `speedups/snapshots.py`. Use Python 3.10 or later with the standard library.

```sh
python3 -B audit.py "$REPOSITORY_ROOT"
```

The script loads that module directly. It independently builds sorted lists of name and payload pairs, serializes them with compact ASCII JSON and adds one LF. It compares exact bytes and types for both encoders, checks inputs and retained replies, and verifies the prototype's byte offsets and live version counts.

Both implementations matched all 8,802 checked replies per encoder. Cases include all 4,096 ordered pairs of layouts over three names with absence or three possible IDs, all 512 change masks on nine slots in a continuous history, mixed edits, renames, aliases, escaping, ordered dictionaries and large IDs. Three failure checks cover missing new data, an unsupported object and a cycle, followed by ID reuse after reset. The latter two inputs deliberately exercise error handling outside the valid JSON domain.

## Prototype

Cache ASCII fragments for the current sorted names and payloads. Acquire incoming versions before releasing outgoing ones so swaps can reuse both encodings. Compare changed payloads by their exact serialized bytes. Ordinary equality can hide dictionary member order and the difference between true and 1. If every replacement has the same bytes, update the version state and return the previous reply.

For actual byte changes, combine consecutive changed rows into runs. Borrow each intervening unchanged region as a memory view of the old reply. Join the views and the changed rows' header and payload fragments into a fresh byte string. This copies each byte of the final reply once during assembly. Keeping all boundaries in the old coordinate system until the views are selected handles both expansion and shrinkage.

A Fenwick tree stores byte lengths. Node i ends at row boundary i and covers the preceding lowbit(i) rows. For a run of rows [l, r), update nodes ending at l + 1 through r, then the ancestors of r. Any intersecting node ending beyond r must include row r − 1, so these ancestors cover every remaining change. A prefix sum of signed length differences gives each node's adjustment. Opposite changes can cancel at the end and still shift interior boundaries. For D changed rows in K runs, offset work is O(D + K log N) on an N-row sparse update.

## Deterministic counts

Each stream starts with 128 names and has 16 updates. In each of the first three streams eight IDs change per update. The fourth swaps an adjacent pair each time. All counts include the initial snapshot. The flat byte control joins every fragment when the prototype requires a new output, isolating the effect of grouping ranges.

| Stream | Public join inputs | Flat byte inputs | Grouped inputs | Public output bytes assembled | Prototype output bytes assembled |
| --- | ---: | ---: | ---: | ---: | ---: |
| Adjacent edits | 4,369 | 4,369 | 544 | 224,162 | 224,162 |
| Scattered edits | 4,369 | 4,369 | 656 | 224,162 | 224,162 |
| Fresh IDs, identical payloads | 4,369 | 257 | 257 | 221,986 | 13,058 |
| Adjacent swaps | 4,369 | 4,369 | 352 | 221,986 | 221,986 |

The public counts use actual fragment list lengths and reply sizes, with checks that every frame used the fragment path and changed IDs. Its joined text has one character per output byte. The prototype instead converted 24,575 fragment bytes in each of the first two streams. It made 256 payload encodings in each, the same count implied by the public branches. For swaps it made 128 against 160. For identical payloads it still encoded 256 values but assembled just the initial reply.

Each index build costs 255 node assignments here. Adjacent edits added 65 prefix reads and 160 node updates. Scattered edits added 897 reads and 576 updates. These counts omit costs such as dictionary operations, allocation and view construction. They do not establish a runtime advantage.

## Limits

The contract requires a single caller, stable nonnegative integer versions, plain dictionaries and acyclic JSON data with string keys and no floats. Clear the encoder before reassigning IDs. Both implementations still gather all N IDs from a complete table. A newly changed reply requires space for all its bytes. The prototype also keeps an index and live reference counts. It rebuilds on a name change and uses a flat join when at least half the rows change bytes. Small records, frequent renames and fragmented edits can favor simpler assembly. A practical next test would isolate the byte-equality check and flat byte join before paying for the offset tree.
