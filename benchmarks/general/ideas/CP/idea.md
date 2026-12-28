# Index rows on their second visit

Repeated equality filters often start at the same end of a table. Even two
*different* searches can reuse work if their scans overlap. Two integers
suffice to identify the overlap, including for searches that stop early.

## Drop-in rule

Replace `direct(rows, key)` with `Adaptive(rows, key)` once per snapshot.
Keep the resulting callable across requests. No sample, horizon, tuning
threshold or application statistics are required.

```python
from experiment import Adaptive

find = Adaptive((("ink", 8), ("pen", 2), ("ink", 3)), lambda row: row[0])
assert find("ink", 1) == (("ink", 8),)
assert find("pen") == (("pen", 2),)
assert find("ink") == (("ink", 8), ("ink", 3))
```

Use an immutable tuple of N stable rows. The optional projection defaults
to identity and must be pure, deterministic and total. Use ordinary integer
or string labels and search values. Calls are sequential without reentry.
`find(value, limit)` returns a tuple of the first `limit` matching row
references in input order, preserving duplicates. The limit is a nonnegative
integer or `None` for all. Rebuild if the snapshot or key semantics change.
Skipping observable callback effects or arbitrary predicates is out of scope.

## How it works

Maintain lengths B and H, initially zero. Positions before B have already
been scanned twice and are grouped by label in order. Positions from B to
H have been scanned once. Later positions remain untouched.

1. Start with the requested group in the indexed prefix. Stop if the quota
   is met or B covers the table. A zero limit requires no work on the rows.
2. Search the part from B to H, adding **every** visited row to its group.
   Advance B only through rows actually examined.
3. If needed, search beyond H directly, advancing H. Do no indexing here.

These pieces concatenate in input order. Copying results into tuples keeps
prior answers stable as groups grow. One deep outlier alone cannot cause
a full build. No per-row counters, query-key history or extra passes are
needed.

## Exact work bound

Let d be the number of rows the direct filter would inspect for a request.
It is zero for a zero limit, the one-based position of the last required
match if found, and N otherwise. Given the old B, the online filter reads
exactly max(0, d − B) rows. With a complete answer in the prefix it can stop.
Otherwise it starts at B and stops at exactly the direct endpoint.

Consequently a row is scanned on the first two direct scans that reach it,
grouped on the second, and skipped thereafter. After **every** request H and
B are the two largest direct depths so far, counting ties and padding with
zeros. For total direct depth D the exact online projection count is
**H + B ≤ min(D, 2N)**. Each scanned row also incurs one label comparison.

For Q requests and W emitted references, the other costs are as follows.

- Setup retains the snapshot and projection, two lengths and an empty
  dictionary in O(1). Control work is O(1) per request outside the loops.
- P requests with a nonzero limit and a nonempty indexed prefix each use one
  dictionary probe. B group subscriptions and B list appends create G
  distinct dictionary entries and lists. Extra retained space is O(B + G)
  for bounded labels. No misses are stored as separate keys.
- Output takes O(Q + W) work with at most one temporary list per request.
  The full index baseline groups N rows at setup and probes once per nonzero
  request. Direct filtering creates no groups.
- With bounded unit-cost labels, ordinary expected hash costs and bounded
  projection cost, expected total work is O(Q + H + B + W). Hash collisions,
  long keys and allocation costs can change the tradeoff.

The saved D − H − B visits must pay for P probes, B subscriptions and
appends, G new groups and any extra loop or copying costs. In a simplified
model charging one unit per visit and one extra per grouped row, an offline
fixed prefix of length x costs 2x + Σ max(0, d − x). The minimum is H + B
because the number of visits per position decreases weakly with position,
and grouping costs two. Choosing x = B attains that minimum. Online cost
H + 2B is at most 1.5 times this minimum **in that model**, excluding probes,
control and output. There is no elapsed-time guarantee.

## Reproduction and limits

Run `python3 -B experiment.py` and `python3 -B check.py` here with Python
3.10+. The demonstration compares complete ordered answers with direct and
eager filtering. All examples have 2,048 rows. The first three count columns
after Q are actual projection calls. Probe, posts and keys give P, B and G.

| Example | Q | Direct | Eager | Online | Probe | Posts | Keys | Output |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| First configuration override | 129 | 6208 | 2048 | 2112 | 127 | 64 | 64 | 128 |
| Invoice line join | 96 | 196608 | 2048 | 4096 | 94 | 2048 | 128 | 1536 |
| First three text citations | 128 | 41024 | 2048 | 767 | 126 | 383 | 128 | 384 |
| One miss | 1 | 2048 | 2048 | 2048 | 0 | 0 | 0 | 0 |
| Two misses | 2 | 4096 | 2048 | 4096 | 0 | 2048 | 2048 | 0 |
| First row | 128 | 128 | 2048 | 2 | 126 | 1 | 1 | 128 |
| Dense output | 32 | 65536 | 2048 | 4096 | 30 | 2048 | 1 | 65536 |

Two misses followed by termination pay for a complete unused index. Keep
direct filtering when at most two calls are known in advance or a full
index would exceed memory. Eager grouping is attractive for known repeated
full scans. A cheap first-row test may beat hashing. Dense matches still
require every output reference.

The approach draws on ordered hash grouping, adaptive indexing, cache
admission on reuse and the online ski-rental tradeoff. The two prefix lengths
exploit nested scan ranges. No novelty claim is made.
