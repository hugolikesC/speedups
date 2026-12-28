# Use a required output column as the filtered index

A filtered expansion often stores one surviving source code per row just to look up other fields. Sometimes a required output byte already carries all the information those lookups need. Write that column first, then read it directly. This removes the intermediate code stream and keeps all row processing in bulk byte operations.

## Contract

`prepare(tables, drop).apply(data)` accepts a nonempty tuple of immutable 256-byte lookup tables, a byte string listing excluded input codes, and a byte string of input codes. For each table T in order, return one immutable column equal to `bytes(T[x] for x in data if x not in drop)`. The result is a tuple. Preserve order, duplicates, and empty columns. Reuse the plan only with the same tables and filter. `expand(data, tables, drop)` handles one-shot use.

Applications include expanding visible palette indices to RGB planes, producing folded text with symbol classes and radix buckets, and assigning active warehouse bins to standardized labels and routing fields. This needs byte-sized fields, a fixed predicate on the code, and consumers that want columns. Converting arbitrary records to codes or interleaving the output would cost extra.

## The collision test

On all allowed codes, select a column with maximum distinct count. Record one representative input for each of its values. Compose every other table with that map. Verify that translating the candidate values through each new table reproduces every allowed code's original field. An injective candidate passes automatically. Apply deletions only to original inputs, since a valid output can equal a forbidden input byte.

If a column determines the entire output tuple, its distinct count equals the number of distinct tuples. No column has more values than that. Thus if any column works, every maximum-count column works. Testing one suffices, even with ties. This avoids a quadratic search over columns.

Cardinality alone is unsafe. In the last-row test, 253 and 254 both map to 253 in the largest field but require 0 and 1 in the second field. One representative would silently duplicate a wrong value. Verification rejects this plan. Excluding 254 makes the same candidate valid. The check covers all allowed codes independently of the observed batch.

## Accounting and decisions

Let n count source bytes, m survivors, k columns, a allowed codes. Count the actual lengths consumed and returned at `translate` and `maketrans` boundaries. With k > 1, a nonempty filter and m > 0, the data passes give the following totals.

| Method | Source and intermediate reads | Returned payload | Total |
| --- | ---: | ---: | ---: |
| Direct, translate with deletion per column | kn | km | k(n+m) |
| Staged, filter raw codes once | n+km | (k+1)m | n+(2k+1)m |
| Verified output key | n+(k−1)m | km | n+(2k−1)m |

An empty first result stops all three paths. A known empty domain can skip input altogether. For batches with survivors the key saves (k−1)(n−m) against direct and 2m against staged. Batches with zero survivors contribute zero savings to a keyed plan. Sum those savings separately and compare each with the one-time preparation total P. To beat both in these units both sums must exceed P. Set operations, comparisons and metadata still matter.

Without a key, staging wins over direct exactly when (k−1)(n−m) > 2m. The fallback stages without sampling. Since m ≤ n, it costs at most (1+1/k) times the cheaper data path, tight when all survive. This bound excludes setup. Call direct for known dense traffic. Empty deletion lists and single fields already bypass discovery and staging.

Discovery uses at most k·a set insertions and (k−1)·a byte-pair comparisons, plus P ≤ 512k+(6k−1)a bytes of API traffic. A successful plan uses at least 512k such bytes from domain filtering, representative construction and k−1 table rewrites. Eliminating the intermediate can save at most 2n against staging, so one-shot calls with n ≤ 256k skip discovery. Preparation is O(256k + length of drop). Keep at most k−1 replacement tables of 256 bytes each plus references and the filter. No batch state persists. With bounded filter length, direct takes O(kn + 256k) work, the other paths O(n + km + 256k).

## Reproduction

Run `python3 -B experiment.py` and `python3 -B check.py` here on Python 3.10+. The demo compares complete ordered outputs against a scalar reference. Checks include all 4,096 triples of binary fields over four codes, of which 400 admit a key.

Each row below has 16,384 source bytes. P is separate from plan execution. The last three cases lack a key.

| Input | k | m | Direct | Staged | Plan | P |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sprite | 3 | 4,096 | 61,440 | 45,056 | 36,864 | 3,321 |
| Opaque sprite | 3 | 16,384 | 98,304 | 131,072 | 98,304 | 3,321 |
| Text | 3 | 4,096 | 61,440 | 45,056 | 36,864 | 2,590 |
| Bins | 4 | 6,144 | 90,112 | 71,680 | 59,392 | 2,720 |
| Sparse valid status | 3 | 1,024 | 52,224 | 23,552 | 23,552 | 2,688 |
| One invalid status | 3 | 16,383 | 98,301 | 131,065 | 131,065 | 2,688 |
| All valid status | 3 | 16,384 | 98,304 | 131,072 | 131,072 | 2,688 |

The counters include returned aliases in logical payload. `separate` counts returned bytes in objects distinct from their source. `scratch` and `scratch_separate` isolate the raw ID stream. The sprite avoids 4,096 separate scratch bytes. With one invalid status the fallback returns 16,383 separate scratch bytes. With all valid statuses the ID result aliased the source on the test interpreter. The demo records lookup table argument counts, deletion argument lengths, calls and discovery work separately. Physical memory traffic, internal translation buffers, allocator behavior and elapsed time are unmeasured.

The approach draws on dictionary encoding, late materialization, functional dependencies, lookup-table composition and Python's bulk byte translation. No novelty or runtime improvement is assumed.
