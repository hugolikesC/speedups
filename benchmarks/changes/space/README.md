# What survives a stream of edits?

Five synthetic dispatch queues test the four [controls](../controls.py).
Direct evaluation used the least space for unique requests over fixed data.
Indexed won when jobs came and went individually. The bounded variant is a
supplement outside the main speed comparison.

```sh
PYTHONHASHSEED=280173 python3 -B check.py
PYTHONHASHSEED=280173 python3 -B bench.py > rerun.csv
```

Run here with CPython 3.10+. Both commands accept `--size` in multiples of four
starting at 32 and `--controls PATH`. An independent replay checks frame order,
reads, exact output types and values, input stability and eviction. It counts
evaluations separately from memory tracing.

## Peak traced bytes

Each stream has 8,192 records. Tests used CPython 3.15.3 on macOS arm64.
Two replays produced identical [raw results](results.csv).

| Stream | direct | flush | validate | indexed | bounded |
| --- | ---: | ---: | ---: | ---: | ---: |
| once | 736 | 312,248 | 2,699,112 | 5,146,768 | 91,136 |
| churn | 312,024 | 312,400 | 313,152 | 2,928 | 8,976 |
| retired | 312,024 | 312,368 | 2,447,792 | 2,496 | 8,824 |
| drain | 208,162 | 209,008 | 209,186 | 210,042 | 262,786 |
| hot | 733 | 1,576 | 11,736 | 22,000 | 21,008 |

* **once** checks a shared switch and a missing hold key for every new job.
  All policies make 8,192 calls. Indexed grows from 1,287,656 bytes at one
  quarter to 5,146,088 at full size. Bounded holds 83,920 at all three samples.
* **churn** checks one slot before and after each job leaves. At most three
  keys are live. Direct, flush and validate map deleted keys to `None`.
  Indexed removes them.
* **retired** looks up each job once before silently deleting it. Validation
  retains old observations until the request returns or the iterator ends.
* **drain** begins with all jobs present and removes them one by one.
  Bounded has the highest peak while copying its state. After the last
  removal it holds 3,730 bytes versus 209,722 for indexed.
* **hot** cycles through 32 desks as an unrelated clock changes. Direct
  and flush make 8,192 calls each. The other three make 32 each. The test
  measures memory and calls, with no timing claims.

## What the measurements include

After a separate 32-record warm-up, `tracemalloc` starts with inputs and
iterator already built. Answers are Boolean singletons. The caller immediately
discards each list. Peak includes setup, temporary lists of at most one item
and iterator exhaustion. The figures cover traced Python allocations only.

A separate pass samples live bytes after empty frames and full garbage
collection at one quarter, halfway and full size. Two silent edits delete
the switch and change the clock. Indexed on **once** drops to 1,148,936
and then 624,432 bytes. Loop variables and dictionary capacity can survive
invalidation. All traces reached zero after iterator release and collection.

The trace misses references to prebuilt payloads. A CPython check found
validate held an extra reference to a 1 MiB byte string after deletion and
the first refresh. The next hit released it.

## Bounded index

[bounded.py](bounded.py) exports `run(evaluate, initial, frames)`. It evicts
the least recently used answers to meet three limits. Defaults are 128 answers,
1,024 request-to-key links and 524,288 logical units. Each request, distinct
read key and text result costs four units per character. Byte strings cost
their length, integers one plus the byte length of their magnitude, and
Booleans or `None` one unit. The budget excludes live state, containers,
callback work, one in-progress trace and output lists.

Changed keys evict all dependents. Each reverse list fills a gap with its
last member and repairs that member's slot number. Retained observations
are unchanged, so determinism forces the same reads and result. Eviction
only causes recomputation. Oversized traces stop recording and finish
without caching. Deleted keys leave the state. Once removals reach 64 and
exceed three times the live count, a copy allows compaction and resets the
removal count.
