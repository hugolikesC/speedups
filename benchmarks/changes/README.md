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

## The twelve application workloads

The [frozen comparison](https://github.com/hugolikesC/speedups/commit/10fabefbf606f92dfde8e37cb946a373a040a4f4)
preceded opening [shop navigation](F/README.md), [telemetry](G/README.md),
[transit](H/README.md), [production reports](J/README.md),
[documentation](O/README.md) and [resource quotes](P/README.md).
Two [editor views across 37 Git revisions](N/README.md) provide a
supplementary test using source data.

The index cut total evaluations by 56% on the twelve streams across two
seeds. Its total time increased by 35% on CPython 3.15.3. Verifying the
previous reads was the best of the three simpler controls by total time
on all three Python versions. It also won every source observation against
the other controls. Read the [summary](SUMMARY.md) and [tables](RESULTS.md).

## Later failure of E

A [four-frame check](check_dashboard.py) exposed a stale value in
[E](E/README.md). A panel has 24 tiles. Update the first one from missing
to 5 without rendering anything. Read that one tile, then change the last
21 tiles and request the panel again. E returns the original missing
value for the first tile. The single-tile lookup repopulated its cache
entry without updating the saved panel. A later shortcut treated that
slot as clean. The other seven methods return 5.

This defect is reproducible on all three Python versions. The original
outputs matched direct evaluation on the recorded inputs. The timing data
remain available for audit. **E is disqualified under the full contract.**

The [new comparison](retest/SUMMARY.md) preserves that failure and measures twelve secondary methods on twelve fresh streams. A [separate repair](retest/P/README.md) passed five reproductions. The original timings apply only to the original code.
Its speed cannot support a recommendation. The [next test](retest/PLAN.md)
specified no replacement for a failed primary method. All surviving
methods in that test are secondary comparisons.

~~~sh
python3 -B benchmarks/changes/check_dashboard.py
python3 -B benchmarks/changes/report.py
PYTHONHASHSEED=280173 python3 -B benchmarks/changes/measure.py --stage streams > run-one.json
PYTHONHASHSEED=280173 python3 -B benchmarks/changes/measure.py --stage streams --repeat > run-two.json
python3 -B benchmarks/changes/measure.py --verify run-one.json
~~~

Use `--stage source` to repeat the supplemental comparison in a repository
with the named Git history. Rebuilding the published report requires only
the checkout. It checks the original source hashes, schedule, raw samples
and agreement with the [independent score audit](Q/README.md).
