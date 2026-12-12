# What the TrackedMap limits retain

In a stream of 8,192 unique requests, lowering either cache limit to 32 cut
retained allocations from 4,453,824 to 19,392 bytes. All settings evaluated
all 8,192 requests. This is a memory saving. The same limits allow a single
cached result or field name of arbitrary size.

## Reproduce

Run from this directory with CPython 3.10 or newer and the standard library.

```sh
PYTHONHASHSEED=280173 python3 -B check.py
PYTHONHASHSEED=280173 python3 -B audit.py > rerun.csv
```

The scripts load [tracked.py](../../../../speedups/tracked.py) directly.
Use `--tracked PATH` to audit another copy. The [recorded results](results.csv)
cover 19 synthetic cases on CPython 3.15.3, macOS arm64. Two runs produced
identical CSV files. The checker compares answers with direct recomputation,
checks public counters, and independently measures reference counts and
container sizes. No timing is involved.

## Entry and link limits under churn

Each new rack ID checks one absent hold field and returns a Boolean. Each
answer costs one entry and one link. The table shows live traced bytes after
collection at two points in the same run.

| max_entries | max_edges | After 512 | After 8,192 | Evictions |
| ---: | ---: | ---: | ---: | ---: |
| 32 | 32 | 19,328 | 19,392 | 8,160 |
| 32 | 8,192 | 19,328 | 19,392 | 8,160 |
| 8,192 | 32 | 19,328 | 19,392 | 8,160 |
| 8,192 | 8,192 | 278,400 | 4,453,824 | 0 |

Each cached request holds a result and a dictionary of observed fields.
Each field also has a reverse list of users. With E live links across D
distinct fields the request dictionaries hold E field references, the
reverse lists hold E request references, and the reverse dictionary
holds D field references. Equal names can still be separate objects.

## What counts miss

* **Large answers.** Four independent 64-byte answers retained 1,420 bytes.
  Four 512 KiB answers retained 2,098,316. Both used zero links. The fifth
  large answer raised peak allocation to 2,623,873 bytes because computation
  precedes eviction. Setting `max_entries=0` left zero traced bytes after
  each stage. Setting `max_edges=0` still permits results with no reads.
* **Missing fields.** A callback made 1,024 reads using fresh 8,192-character
  names. One repeated name cost one link and 8,905 bytes. Cycling through
  32 names cost 32 links and 268,152 bytes. With a limit of 32, both 33 and
  1,024 distinct names peaked at 273,702 bytes on the first call and retained
  zero. Recording stops at the first excess field. Evaluation still finishes.
* **Equal names.** Two requests read separate equal 512 KiB names. Retiring
  just the first left one entry, one link and 1,049,450 traced bytes. The
  reverse dictionary kept the first name while the surviving request kept
  the second. Extra references to the two objects went from (2, 1) to
  (1, 1) to (0, 0) after `clear()`. Reusing one immutable name avoids this
  duplicate payload.
* **State.** Inserting and deleting one field at a time left 120 traced bytes
  after 8,192 pairs. Filling first and then deleting all 8,192 left 207,552,
  exactly the extra capacity of a plain dictionary with this history.
  A 512 KiB payload shared by state and cache had two extra references.
  `clear()` left one. Deleting the field released the last one.
* **Index capacity.** Invalidating 4,096 answers sharing one field left
  zero entries and links but 273,304 traced bytes. Clearing the cache
  reduced that to 184. Independent empty-container tests account for the
  difference with 169,328 bytes in the ordered cache and 103,792 in the
  reverse dictionary.
* **Suspended streams.** Even with both limits zero, yielding a Boolean for
  a 512 KiB request ID retained 524,993 bytes across a cache clear. The
  suspended frame still held its input. Advancing to a short ID reduced
  this to 664 bytes. The difference of 524,329 bytes matches the size of
  the long string. The one-entry cache showed the same drop on eviction.
  Closing the iterator released its request reference.

## Reading the CSV

Each case starts tracing after constructing an empty map and the test
driver. A separate replay supplies the counters. Each stage resets the peak
without forgetting prior live allocations. `peak_B` includes temporary inputs,
callback work and output lists, which the caller discards immediately.
`retained_B` measures current traced allocations after full garbage collection.
`after_drop_B` repeats the final reading after releasing the map and driver.
It was zero in every case. These are Python allocation measurements. Process
resident memory, pre-existing objects and allocator arenas can differ.
