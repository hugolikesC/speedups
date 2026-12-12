# The same twelve calendars can favor either cache

A community arts center publishes four weeks of classes in three passes. One
pass lists each week's 256 sessions in roster order. Another pins the last
session to the top. The final pass replaces that session with a new evening
class at the top. **Swapping the first two passes reversed which validator
won**, with identical input documents and identical final edits.

The event LRU evicts the least recently used body. Hybrid first checks the
previous calendar by position, then keeps valid bodies in insertion order
(FIFO). Adjacent weeks have disjoint IDs, so no position matches here. Both
caches hold the same 1,024 bodies after two passes. LRU remembers the second
order and FIFO the first.

When the pinned order determines eviction, the first new class displaces a
retired one. The rest of the pass needs only three more new bodies. With
roster order, the first insertion instead evicts the next class needed.
Each miss causes another. The final pass costs **4 versus 1,024 event
decodes**. With the roster first, LRU gets the four. With the pinned view
first, hybrid does.

## Whole histories

Median process CPU milliseconds over eight trials on CPython 3.15.3,
macOS arm64. Each save is a distinct document within its history.

History | Saves | Invalid | Direct | Event LRU | Rolling | Hybrid
---|---:|---:|---:|---:|---:|---:
desk | 20 | 0 | 19.319 | 2.872 | 1.379 | 1.478
repairs | 28 | 8 | 25.120 | 9.343 | 7.359 | 7.421
dense | 20 | 0 | 19.317 | 23.431 | 23.245 | 24.866
month-1008 | 20 | 0 | 19.337 | 6.122 | 23.326 | 6.880
month-1024 | 20 | 0 | 19.670 | 6.210 | 23.668 | 16.140
month-1025 | 20 | 0 | 19.770 | 23.848 | 24.099 | 25.240
roster-first | 12 | 0 | 11.790 | 5.471 | 14.197 | 10.552
pinned-first | 12 | 0 | 12.062 | 10.133 | 14.479 | 6.048
tour-1024 | 14 | 0 | 7.015 | 2.760 | 9.018 | 1.820
tour-1025 | 14 | 0 | 6.840 | 2.518 | 8.348 | 8.235

**Edit density.** After the first 252-session save, the desk sells one seat
in the same class on every revision. Rolling compares groups of 16 and
individual entries at matching positions. It skips 4,769 of 5,040 event
decodes and takes 1/14 of direct CPU time. Dense updates every class.
Despite exactly the same total bytes as desk, direct decoding wins.

**Corrections.** Repairs inserts eight bad drafts immediately before their
corrections in the desk history. They include an escaped duplicate key and
a fee of `250.000000000000001` above the limit of 250. All three reuse
methods retry the full decoder eight times. Rejections preserve the last
accepted position reference. Five bad drafts contain a valid sale before
the error, letting hybrid reuse it on correction. Event counters exclude
full retries, whose time is included.

**Capacity.** Five passes over four weeks update one ticket per returning
week. With 1,008 sessions plus 16 revisions, every version fits. At 1,024
sessions, LRU decodes 1,040 bodies and hybrid 3,080. One more evening
class in week four makes every revisit miss in both caches. Direct wins.

**Encoding.** A bilingual gallery schedule rotates by a day per save while
one ticket count changes. Escaping the slash in each title as `\/` leaves
the decoded calendar identical but grows each body from 1,024 to 1,025
bytes. Hybrid goes from 1,079 hits to bypassing all 1,176 bodies. LRU
decodes just 97 either way. Test actual exports in their actual order.

## Reproduce

Run beside [transfer.py](transfer.py) and [hybrid.py](hybrid.py) with
Python 3.10+ and the standard library.

```sh
python3 -B next.py --check
python3 -B next.py --report next.json
python3 -B next.py --report next.json --metric cold_cpu
python3 -B next.py --json > rerun.json
python3 -B next.py --report rerun.json --metric all_wall
```

Each timed history starts with a fresh validator, collects every Boolean
and drops the validator. Input generation, fresh byte copies and checking
are outside the timers. Setup through the first save is also timed separately
within that total. Direct was fastest cold in every history. Its first desk
save took 0.974 ms against 1.161 ms for rolling.

Each method occupies each timing position twice and immediately precedes
each other method twice within rounds. All 5,760 timed answers matched the
generated labels. An untimed replay checks all 180 decisions per method
and tests the cache counts independently of speed. [next.json](next.json)
contains raw CPU and wall nanoseconds, method orders, digests and counters.
These synthetic histories probe specific boundaries of the strict calendar
schema and default cache settings. Small timing gaps can vary by run.
