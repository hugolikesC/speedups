# Keep the last answer until one of its inputs changes

A piece of software can serve the same request many times while its inputs change. A shipping quote might use today's price, read a regional fee only for some customers and fall back to a default value when no override exists. The [interface and study plan](PLAN.md) require a complete stream of edits and a pure function that looks up every mutable input through a supplied reader.

~~~python
from controls import indexed

def quote(region, read):
    fee = read(region)
    if fee is None:
        fee = read("default")
    return read("price") + fee

changes = [
    ({}, ["Sydney", "Perth"]),
    ({"default": 9}, ["Sydney", "Perth"]),
    ({"Sydney": None}, ["Sydney", "Perth"]),
]
state = {"default": 5, "Sydney": 1, "price": 100}
assert list(indexed(quote, state, iter(changes))) == [[101, 105], [101, 109], [109, 109]]
~~~

The second step reruns only Perth. Deleting the override at the third step makes Sydney depend on the default. Reads that return a missing value count as dependencies. A branch skipped on one evaluation needs no tracking until the reads that led to that branch change.

The [six input generator hashes](inputs.json) were recorded before running the joint study. A [secondary strategy](trie/README.md) remembers past branches even after they are retired by the index. This gives the exact minimum number of evaluations in the read-only model with unlimited history. Checks and storage still have costs.

An [independent check](D/README.md) covers stale reads, type changes and dormant requests. The [timing driver](measure.py) gives every method every position twice, with equally many immediate predecessors of each other kind.

The idea of retaining records of previous computations has a long history. [Build Systems à la Carte](https://www.microsoft.com/en-us/research/wp-content/uploads/2018/03/build-systems-final.pdf) describes verifying and constructive traces, including multiple prior results for the same key. Here each request observes only the underlying editable values, and the [read-path proof](trie/README.md) asks how many calls those observations alone can justify skipping.

## The fixed methods

* **direct** evaluates every request, even a duplicate.
* **flush** reuses answers until any effective edit clears the cache.
* **validate** compares every value a request read last time with its current value. If an edit is undone before the next request, this method can reuse the old result.
* **indexed** keeps the inverse relationship from each input to all answers that used it. After an effective change, retire each affected answer and unlink all its old reads. Rebuild the links only when that answer is requested again.

For any unchanged sequence of reads, determinism forces the same first lookup, the same response, then the same next lookup or return. Induction justifies reuse even when earlier responses determine the keys read later. In indexed, every retained answer has unchanged reads because the first change to any of them would have retired it. This argument fails with hidden inputs such as the clock, partial edit logs or in-place mutation of stored objects.

The index stores one link in each direction for each distinct input that a live answer used. Each edit visits affected answers and removes the links they own. A widely shared edit can invalidate everything. One-use requests, cheap computations and long read sets can make bookkeeping more expensive than simply computing the answer. The implementation has no eviction policy. Direct, flush and validate use a None tombstone for removals, which can also retain keys.

Run `python3 -B benchmarks/changes/check.py` from the repository root. It compares all four controls to a separate evaluator with actual key removals and checks data types, branches, missing keys, input order and consumption of the frame iterator.

## Locked comparison

The [primary protocol](PLAN.md) specifies the reverse dependency index before
seeing any application stream. All eight implementations passed the [common
tests](check.py) and [separate audit](D/README.md) on [3.15](eligibility.json),
[3.13](eligibility-313.json) and [3.10](eligibility-310.json). The [manifest](sources.json)
pins the runner, all methods, checks and the seven unopened generators, including
a supplementary source test.

The [controls](controls.py) implement direct evaluation, a full cache flush,
validation against recorded values and the primary index. Secondary methods
[A](A/README.md), [B](B/README.md), [E](E/README.md) and [the history
trie](trie/README.md) face the same workloads. The [independent timing
audit](Q/README.md) checks balanced rounds and scores. A separate
[memory experiment](space/README.md) measures what the indexes retain as
requests change. Its bounded implementation is outside the timed comparison.

~~~sh
PYTHONHASHSEED=280173 python3 -B benchmarks/changes/measure.py --eligibility
python3 -B benchmarks/changes/Q/check.py
PYTHONHASHSEED=280173 python3 -B benchmarks/changes/space/check.py
~~~
