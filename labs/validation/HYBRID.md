# A calendar validator that handles edits and shifts

**Post-hoc experiment.** After the [calendar transfer study](TRANSFER.md)
exposed a weakness on shifted rows, we added an exact event cache to the
rolling comparison. This follows up on those same inputs. It gives no
independent estimate of performance on an unseen application.

The hybrid kept most of the speed of grouped comparisons on local edits
and recovered the performance of an event cache during insertions and
withdrawals. It spent **2.939 ms on resizing**, versus 16.549 ms for
rolling alone and 3.144 ms for the event cache alone. The small advantage
over the event cache occurred in four of six trials. Plain decoding still
won on a single program and on completely fresh programs.

## What changed

[hybrid.py](hybrid.py) imports the original [transfer.py](transfer.py).
For one stream of immutable byte strings, use the same instance across updates.

```python
from hybrid import Hybrid
from transfer import event, frame

check = Hybrid()
print(check.board(frame([event(1), event(2)])))  # True
print(check.board(frame([event(2), event(1)])))  # True
print(check.info()["hits"])                      # 2
check.reset()
```

The rolling code compares a group of 16 framed events at the same position,
then individual frames in any changed group. Only when that comparison
misses does Hybrid look up the complete event body by exact bytes. A hit
saves a parse even if the event moved from the end to the middle of the
program. The parser still checks the current separator and end of input.
On a miss it checks the event independently and caches successes only.
Ambiguous splits or failures still invoke the full decoder.

This works because every child has the same validity rules and the schema
has no cross-event dependencies. An individually valid event seen before
an error elsewhere can safely be reused. Invalid programs never replace
the rolling reference. A rule such as unique event IDs would require
additional checking across the program.

A FIFO holds at most 1,024 keys, each at most 1,024 bytes. Larger bodies
take the ordinary child check. The rolling reference holds at most two
copies of one 1 MiB program, one in frames and one in groups. Thus stored
payload is bounded by 3 MiB with default settings. This excludes Python
object overhead, transient allocations and caller-owned inputs. The
original event LRU only bounds the number of keys. Memory budgets differ.

Calling `reset()` swaps a generation token in constant control work. Both
the reference and event hits require identity with the current token.
Stale data stays within the same storage bounds until overwritten or
released. Reset does not erase bytes or reset statistics. This example
assumes single-threaded use, a fixed schema and no concurrent reset.

## Measured complete-run CPU milliseconds

Case | Rows | Invalid | Plain | Whole LRU | Published | Event LRU | Rolling | Hybrid
---|---:|---:|---:|---:|---:|---:|---:|---:
cold | 1 | 0 | 0.868 | 0.887 | 1.087 | 1.049 | 1.029 | 1.095
small | 24 | 0 | 0.321 | 0.331 | 0.430 | 0.126 | 0.119 | 0.134
fixed | 24 | 0 | 22.279 | 21.695 | 4.036 | 3.280 | 1.601 | 1.802
moving | 24 | 0 | 21.639 | 21.583 | 4.356 | 3.144 | 1.897 | 1.788
cumulative | 24 | 0 | 21.845 | 21.145 | 21.056 | 3.274 | 1.575 | 1.706
resize | 24 | 0 | 22.966 | 22.946 | 31.439 | 3.144 | 16.549 | 2.939
new | 24 | 0 | 22.093 | 22.315 | 27.497 | 26.255 | 25.814 | 27.491
mixed-format | 24 | 0 | 21.931 | 22.011 | 27.296 | 16.943 | 16.475 | 15.988
damaged | 24 | 11 | 17.282 | 17.421 | 15.517 | 8.518 | 7.291 | 7.207
replay | 24 | 0 | 21.398 | 3.885 | 3.247 | 2.870 | 1.708 | 1.472

Each value is the median of six rotated runs on Python 3.15.3, arm64 macOS.
Each method starts with fresh bytes and an empty instance. The timer covers
construction, every decision and all learning. Generating and copying the
inputs, choosing the whole-cache capacity, verifying results and collecting
counters are outside the timer. Published uses the default validator. This
run replaces the original study's extra reuse-disabled control with Hybrid.
All controls were timed again. The ten byte-sequence digests, expected
decisions and shared method counters matched the first study. [Raw data](hybrid.json)
includes trial order, CPU and wall times, first-decision costs and source hashes.

- **Insertion and withdrawal.** Same-position matches saved 1,890 checks.
  Of 2,730 remaining bodies, the cache recognized 2,515, leaving 215 to
  parse. That explains the 5.63× speedup over rolling alone.
- **Local edits.** Fixed and cumulative edits retired 4,370 events by
  position and got zero body-cache hits. Rolling won every paired trial on
  both cases. Reverting earlier moving edits gave Hybrid 44 additional hits.
- **Invalid edits.** All 11 malformed or schema-invalid programs were
  rejected and their repairs accepted. Hybrid retried the full decoder 11
  times. With mixed formatting it retried 16 times. The timing differences
  against rolling in both cases were small.
- **Complete turnover.** Hybrid parsed all 4,608 events, evicted 3,584
  entries and took 24% longer than Plain. A body cache helps only if its
  hits pay for the additional storage and checks.

## Reproduce

Run alongside `transfer.py` in the validation lab, with Python 3.10+ and
the standard library. From a separate folder, supply `--lab` pointing to
the published validation package for checking and timing.

```sh
python3 -B hybrid.py --check
python3 -B hybrid.py --report hybrid.json
python3 -B hybrid.py --json > local-hybrid.json
python3 -B hybrid.py --report local-hybrid.json --metric all_wall
```

All six methods passed the original 125 probes, including 66 rejections.
The new checks rotate 192 distinct events, invalidate both caches twice
and require all 192 bodies to be rechecked. They also test a bad parent
after a valid child, repeated rejection and repair, and oversized bodies.
A separate seeded 400-edit test compares Hybrid to the full decoder while
limiting the FIFO to three entries of 210 bytes each. It exercised 133
invalid edits, 1,797 evictions and 1,373 bypasses. These checks concern
this synthetic event schema and its strict JSON profile only.
