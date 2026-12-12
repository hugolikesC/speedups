# Counting calls from request history

[`counts(batches, k)`](audit.py) consumes a stream of plain lists of plain string IDs once. Each method starts cold. A stable evaluator can reuse any earlier answer for the same ID. String equality determines identity, including when two requests use separately allocated strings. The capacity `k` is a positive plain integer.

Run in this directory with Python 3.10 or later and the standard library.

```sh
python3 -B check.py
```

```python
from audit import counts

rows = [["a", "b", "a"], ["b"], ["c"], ["a"], ["a"]]
assert counts(iter(rows), 1) == {
    "direct": 7, "lru": 6, "larger": 4,
    "unlimited": 3, "chain": 5, "peak": 2,
}
```

## How the counts work

The oracle marks each ID's latest position with a set bit. Reading those positions from newest to oldest gives exact recency order. At a repeat, the number of marks above the old position counts distinct newer IDs. An ordinary LRU misses when this number reaches its capacity. A histogram of these ranks gives misses at both `k` and the final `peak`, adding one compulsory call per distinct ID.

A second mask freezes the marks at batch entry. Chain starts with the most recent `k` distinct IDs and delays eviction until the batch ends. Each distinct ID outside that incoming set adds one call. On later occurrences in the same batch the latest position is beyond every entry mark, so there is no second charge. Each batch's maximum occupancy is the incoming size plus those calls. The largest such occupancy defines `peak`, with a minimum of one even for an empty stream.

## Why the bounds hold

```text
unlimited <= larger <= chain <= lru <= direct
```

During a batch, the IDs touched so far come first in global recency order, followed by untouched incoming IDs. Together these form a prefix of the global order. This prefix contains every ordinary `k`-entry LRU resident and fits inside the LRU of capacity `peak`. Every hit in a smaller resident set is therefore a hit in each containing set. Unlimited storage misses only on first encounters, and direct evaluation calls on every request. The example above makes every inequality strict.

The [checks](check.py) compare against a literal recency list and the standard library LRU. They include all batch splits of short words, reused input lists and probes on both sides of each eviction. The masks grow with stream length and can require quadratic bit work. These counts describe evaluator calls and reusable entries. They cannot predict elapsed time or memory in bytes.
