# Count demand before building a frequency table

For an immutable byte string `data`, call `Online(data, prices).apply(keys)`
on successive batches of byte-valued queries, keeping the same engine. Each
answer is a tuple equal to `tuple(map(data.count, keys))`. Both inputs
are ordinary `bytes`. Repeated keys, absent keys, empty batches and empty
data are valid. Queries retain their order. The entire current batch is
available and no future batch is visible. Changing data requires a new engine.

Examples include checking field separators in raw text, counting palette
indices in a raster, and checking reporting frequency by station in a stream
of one-byte station IDs. Each occurrence contributes one. Quoted CSV fields,
multibyte symbols and stateful parsing would need different semantics.

## Choosing what to count

Use one unit per byte supplied to a native single-byte count. Prices are
four integers `(premium, extra, fixed, rate)` in those units. Only premium
may be negative and extra + premium must be nonnegative, ensuring R ≥ G.
These are assumptions to vary for a deployment, never measured here.

* H is a table lookup. A direct query costs H + G where G = n − premium
  for n data bytes. The premium models extra lookup cost relative to the
  fixed cost of calling count. A lazy miss adds R = n + extra to H, including
  Python dispatch, counting and insertion.
* The dense build costs B = fixed + rate × n. Include the temporary histogram,
  initializing 256 keys, updating the table and disposing of temporary state.
  Price the triggering miss and reread in the build allowance when relevant.
* Q is the number of requested keys and U the number of distinct ones.
  The eager index beats direct scanning in this model exactly when QG > B.
  With G positive set K = floor(B/G). For large n the crossover in queries
  approaches the ratio of build work per byte to native scan work per byte,
  subject to integer rounding.

If G ≤ 0, always scan. If R > 2G, avoid Python miss callbacks. Subtract each
incoming batch size from K and build **before** the first batch that would
overdraw it. A direct batch uses one native map over a bound count method.

Otherwise charge only distinct keys. A dict miss counts once, including for
absent values. Miss K+1 fills the same dict with all 256 answers before
returning, so a map already in progress sees the change. No further misses
are possible. On the first nonempty batch only, if K < 256 and its length
exceeds K, test up to 2(K+1) leading keys for more than K distinct values.
That certificate skips even the initial scans. Failure to find it just
enables the normal lazy path. The test never changes the answer.

## Bound and overhead

Subtract QH from costs and treat planner overhead separately. The batch
path spends at most 2 min(QG, B). Before promotion it spends QG ≤ B. At
promotion the direct batches so far cost at most B and QG > B.

The distinct path spends at most (1 + R/G) min(QG, UR, B), at most three
times that minimum. With no build, U ≤ K so each alternative costs at least
UG and the path spends UR. Promotion proves U > K, so the minimum is B
and at most KR + B is spent. Charging against G instead of R prevents the
higher miss cost itself from triggering an early build. UR models a lazy
dict with the same miss costs, not a specific library cache implementation.

Add constant setup arithmetic, one policy test per batch, a length check
and possible decrement per metered nonempty batch, and at most one prefix
slice and set construction over 512 bytes. Include the per-batch map setup
and Q output positions for every method. These charges can dominate tiny
requests. Space beyond input and output is bounded by 256 table entries,
a temporary histogram of at most 256 entries and the bounded prefix test.
No Python loop walks the source or dispatches individual hits.

## Reproduction and negative cases

Run `python3 -B experiment.py` and `python3 -B check.py` here with CPython
3.10+. Full replies are compared with direct counting, eager indexing and
`functools.cache(data.count)`. A second trace counts actual scan calls and
histogram passes. The table uses illustrative prices (32, 256, 2048, 32).
Direct and memo-only supply Qn and Un bytes to count respectively. The last
three columns give online work. A histogram input byte entails a counter
update, so these columns cannot be added to infer elapsed time.

| Input | n | Q | U | Count bytes | Histogram bytes | Table reads / miss callbacks / writes |
|---|---:|---:|---:|---:|---:|---:|
| Text | 16384 | 192 | 3 | 49152 | 0 | 192 / 3 / 3 |
| Palette | 4096 | 256 | 256 | 0 | 4096 | 256 / 0 / 512 |
| Stations | 8192 | 128 | 128 | 262144 | 8192 | 129 / 33 / 320 |
| Packet | 16 | 64 | 2 | 1024 | 0 | 0 / 0 / 0 |
| One repeated key | 128 | 65 | 1 | 8192 | 128 | 1 / 0 / 384 |
| Threshold edge | 4096 | 33 | 33 | 131072 | 4096 | 34 / 33 / 544 |
| Single query | 4096 | 1 | 1 | 4096 | 0 | 1 / 1 / 1 |

Writes include 256 initializations and one assignment per distinct source
value at build, plus lazy inserts. Only the palette case probes a prefix
(66 keys). At 4096 bytes with 256 separate distinct queries, changing the
build rate to 8, 32, 128 or 256 gives 8, 32, 129 or 256 scans respectively.
The last never builds. For the 128-byte repeated key, pure memoization scans
once while batch metering scans 64 times and then builds. At the threshold
edge the same input volume as direct is processed with extra bookkeeping.
A cold singleton pays a miss and saves nothing. These are work counts and
conditional crossovers. A time crossover needs platform-specific prices.

This combines familiar ski-rental analysis, adaptive indexing, memoization
and bounded lookahead in an available batch. No novelty claim is intended.
