# Adaptive reuse within a batch

Use `run(fn, items, key=None)` on a list of inputs to a pure, deterministic operation. It returns the ordered list of answers and an exact count of calls to `fn`. Answers must be immutable and safe to share. Supply stable dictionary keys, either as the items themselves or through a pure, total projection. Equal keys must guarantee interchangeable answers.

~~~python
from candidate import run

rows = [["16", "north"], ["23", "south"], ["16", "west"]]
answers, calls = run(lambda row: int(row[0]), rows, key=lambda row: row[0])
assert answers == [16, 23, 16]
~~~

Small batches run directly. Larger batches time real calls and may use their results to start a dictionary. If repeats look scarce, a longer sample gives periodic inputs another chance. The decision can change with timing. The answer order and call count accounting hold on every path.

For unprojected inputs, `operator.itemgetter` performs several dictionary lookups in order. A missing key evaluates the original item. With a projection, a `defaultdict` factory evaluates the current record on a miss. The dictionary also stores `None`. Each new entry after setup costs one call. Repeated direct evaluations in the sample and any direct tail count separately. Equal hashes alone never authorize reuse.

## Local calibration

Run `python3 -B check.py` with Python 3.10+ and the standard library. It checks first occurrences, original objects, counts, collisions and exception cutoffs. Each timed method gets a fresh 2,048-item list. These are measured median microseconds per batch over seven rounds in randomized order. Timings include decisions, dictionary setup and result creation. Input generation and validation are outside the timer.

| Generated operation | Direct | Always cache | Adaptive |
|---|---:|---:|---:|
| Short string lengths | 22.71 | 140.17 | 27.38 |
| Median of nine values | 473.71 | 146.96 | 113.12 |
| Parse 32 repeating JSON arrays | 1452.79 | 110.38 | 88.25 |
| Parse unique JSON arrays | 1455.96 | 1616.38 | 1680.58 |
| Parse mixed records by key | 1559.38 | 916.83 | 950.75 |
| Sum with a costly sorting key | 76.25 | 354.96 | 80.17 |

Repeated parsing was 16.46× faster than direct and 1.25× faster than always caching. Unique parsing took 15% longer than direct. A misleading prefix or a noisy timer can select the slower path. The dictionary can grow to one entry per distinct key. Sampling recent hashes catches some costly collisions, but pathological keys can still cause quadratic work. Nothing is retained between batches.
