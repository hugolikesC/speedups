# Sharing work with costly keys

`candidate.run(fn, items, key=None)` returns an ordered list and the number of actual calls. Use a stable list, a pure operation with shareable answers and an optional pure, total key projection. Equal dictionary keys must guarantee interchangeable results and failures. The default key is the item itself.

Timing a few real calls helps inexpensive batches finish directly. For costlier work, the policy samples projection costs at both ends and keeps looking for delayed repeats even after a stretch of distinct keys. It checks exact built-in types before matching. Unfamiliar objects can run directly without invoking their hash or equality methods.

For ordinary records, a dictionary maps each key to its first position. Iterating its values evaluates those positions in order. Looking up the positions in the answer list restores input order. The direct prefix contributes its duplicate calls to the count. Checked repeated halves can share a shorter index. Unprojected short text uses ordered dictionary lookups with a callback on misses.

Long keys can use a short tag to locate an earlier position. Reuse requires a complete match with a validated key. A tag has room for nine distinct witnesses. Further collisions can cause extra evaluations. Tables reset after 4,096 positions. Every fallback keeps completed work, and callback exceptions propagate immediately.

## Checks

Use CPython 3.10 or newer with the standard library. Run from this directory and set `UNIVERSAL` to the public `benchmarks/universal` directory for the optional audit and timings.

~~~sh
python3 -B check.py
python3 -B check.py --universal "$UNIVERSAL"
PYTHONHASHSEED=280173 python3 -B check.py --universal "$UNIVERSAL" --measure
~~~

The 395 local checks and the public audit of 247 batches passed on CPython 3.10.22, 3.13.18, 3.14.8 and 3.15.3. Only unit tests force timing decisions.

## Measurements and limits

These are training results from one CPython 3.15.3 run on the 27 public generated workloads. Ratios divide the reference median by this policy's median and take the geometric mean. The public comparison uses seven randomized measured rounds after two warmups with fresh inputs. Timings include batch setup and output construction.

| Seed | vs direct | vs fastest of four fixed methods per case | E vs same four | F vs same four |
|---|---:|---:|---:|---:|
| 5284291 | 1.719 | 0.981 | 0.997 | 0.984 |
| 3917647 | 1.720 | 0.990 | 0.998 | 0.999 |

E and F led overall. This policy helped on large compressed pages, while checking every component of nested records cost time. A misleading pilot, costly middle projections or clustered hash collisions can still cause slowdowns.

The separate frame controls use 320 fresh 8 KiB records. A preview either reads a frame number or computes a histogram. With 93 distinct records, shifting the histogram work from repeated records to unique ones reversed the advantage. Median times below are in microseconds.

| Work | Direct | E | F | This policy |
|---|---:|---:|---:|---:|
| Expensive repeats | 969 | 940 | 1,006 | 210 |
| Cheap repeats | 346 | 389 | 411 | 471 |
| All unique | 1,248 | 2,123 | 1,341 | 1,329 |

These constructed controls isolate the cost of the calls saved. They do not enter the 27-case score.
