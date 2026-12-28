# Evaluate integer programs with an optional native loop

Use `speedups.fastprogram` for a stream of complete integer batches that share two pure Python functions. The first scores each item. It may consult named fields that change between calls. The second transforms that score into the final value. Ask for every result or just the positions of the highest values.

The optional C extension handles validation, reuse, dependency checks and ranking. Python still runs your functions on misses. A cheap calculation over mostly distinct inputs may be faster as a comprehension.

The shared [integer interface](integers.md) offers the same calculation in Python and C. The lower-level factory below forces bounded caching at positive capacity unless passed `adaptive=True`. The adaptive setting can bypass admission for up to three requests after heavy misses. It can also be chosen through `Accelerator(strategy="auto")` with an explicit native program path.

## Try a complete example

Use regular GIL-enabled CPython 3.10 or later on macOS or Linux, with a C11 compiler and the headers for that interpreter. Building is explicit and uses bundled source. No build runs on import. This example creates one temporary binary and installs nothing.

```python
from tempfile import TemporaryDirectory
from speedups.fastprogram import build, load

def units(code, read):
    extra = read("rush") if code % 2 else 0
    return code // 2 + read("base") + extra

def cents(value):
    return max(0, value) * 25

with TemporaryDirectory() as directory:
    make = load(build(directory))
    estimate = make(units, cents, {"base": 2, "rush": 4}, None, 16)
    items = (4, 5, 5, 8)
    assert estimate.apply(items, {}) == (100, 200, 200, 150)
    assert estimate.apply(items, {"rush": 2}) == (100, 150, 150, 150)
    assert estimate.stats == (4, 1, 0, "reuse")
    assert estimate.apply(items, {}) == (100, 150, 150, 150)
    assert estimate.stats.strategy == "replay"

    leaders = make(units, cents, {"base": 2, "rush": 2}, 2, 16)
    assert leaders.apply(items, {}) == (1, 2)
```

Only code 5 reads the rush charge in this frame. Its new score is 6, already seen for code 8. The update needs one score call and no further call to `cents`. Equal values at three positions compete separately, with earlier positions first.

To keep a local build, run `python3 -B -m speedups.fastprogram new-directory`. Pass the printed path to `load(path)` using the same interpreter and platform. The directory must be new or empty. Load only binaries you trust. Loading native code executes it.

## Contract

`load(path)` returns a factory `make(score, post, initial, k, capacity)`. Each instance handles one stream and one caller at a time. Use `program.apply(items, changes)` for every complete frame.

- `items` is a plain tuple of plain Python integers, in any order, including duplicates. Negative and arbitrary-width integers are valid. The same exact integer requirement applies to field values and both callback results. Booleans and subclasses are rejected.
- With `initial=None`, supply an empty dict for changes. The value at item x is `post(score(x))`.
- A plain initial dict enables `post(score(x, read))`, even if that dict is empty. The factory copies its fixed field set. All names must be nonempty plain strings. Use a plain dict for changes, with absolute replacements on existing names. All replacements take effect together before scoring. The callback may call `read(name)` or `read(field_name=name)` repeatedly, or choose later reads based on earlier ones. Use this handle only inside its own callback, on the calling thread.
- With `k=None`, the result is a plain tuple of final integers in input order. An empty batch may update fields. Otherwise k must be a positive plain integer at most the length of every batch. The reply contains the k best zero-based **positions** in decreasing final value, then increasing position. Earlier answers remain valid.
- A capacity of zero runs both functions for every position. A positive plain integer bounds each cache independently. Even an oversized batch can temporarily share work between duplicate keys. Only bounded state survives the call.

The callbacks must be pure, total and deterministic functions of their arguments and the observed field values. Avoid side effects, dependency on identity, mutation, changing external configuration or retaining the reader. A reused result can skip both callbacks entirely. Use a new program for different functions or a different field set.

## Reuse and ranking

A source entry contains the final integer and the actual field values read during its score calculation. If all those values still agree, the next deterministic execution must make the same first read, see the same answer and continue down the same branch. No unused field can affect that computation. Recalculation replaces the dependencies, including when the branch changes. The separate post cache can also share results across different source keys. Keys use exact integer equality.

Admissions use bounded FIFO queues. Refreshes normally keep their original position. A batch with at least a full cache of distinct misses replaces that cache with its last admissions. The engine can retain one nonempty ordered frame and reply when its length fits the capacity and its source keys are known to remain resident. Identical inputs and no actual field changes can replay that frame. Otherwise ranked evaluation keeps a heap of k winners, with the worst selected position at the root. A later tie cannot displace it. Heap sorting the survivors produces the exact requested order.

The two persistent caches each hold at most `capacity` keys. Watched entries also retain their observed field values. All of these integers can be wide. Temporary storage includes the edit log, new entries, dependency records and either all mapped values or k selected values. Ranking takes at most order n log(k + 1) integer comparisons for n positions, in addition to evaluating or looking up all results. Rechecking many dependencies, collisions, large integers and callback costs can dominate.

## Counters and failure behavior

`program.stats` is an immutable snapshot of the last successful frame. Its fields are `inputs`, `evaluations` (score calls), `downstream` (post calls) and `strategy`. The strategy is `direct`, `reuse` or `replay`. Before the first frame and after `clear()` the counts are zero and the strategy is `empty`. Clearing keeps the current field values.

Invalid types raise `TypeError`. Empty names, invalid limits and undersized ranked batches raise `ValueError`. An unknown field raises `KeyError`, including any validly named change in plain mode. Reentry, expired reads and suppressing an invalid field lookup inside a score raise `RuntimeError`. Passing the wrong number of arguments raises `TypeError` before a lookup starts. Callback exceptions propagate, with `StopIteration` converted to `RuntimeError` so iteration cannot silently stop.

The engine validates every item and every computed result, including positions outside the top k. Failed calls roll back field edits and leave the last successful counters in place. Admissions are staged until all callbacks and the output succeed. A memory failure while publishing admissions can drop the caches. No partial answer is returned.

## Check a local build

From the repository root run the compiler-free checks or enable the temporary build and longer deterministic checks.

```sh
python3 -B -m unittest discover -s tests -p test_fastprogram.py
PYTHONMALLOC=debug SPEEDUPS_BUILD_FASTPROGRAM=1 SPEEDUPS_STRESS_FASTPROGRAM=1 \
  python3 -B -S -bb -m unittest discover -s tests -p test_fastprogram.py
```
