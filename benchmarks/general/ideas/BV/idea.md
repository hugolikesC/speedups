# Run a byte pipeline on its alphabet

A catalog importer can normalize case, punctuation and separators in successive built-in passes. With thousands of short fields this constructs thousands of intermediate arrays. Run the same operations on **one 256-byte table** and share it across the batch. Keep records separate so no concatenation, offsets or splitting are needed.

## Contract and correctness

`remap(blocks, tables)` takes a list or tuple of nonempty plain bytearrays (the batch may be empty) and a list or tuple of at least one 256-byte bytearray. Borrow both unchanged for the call. Each stage maps one byte to one byte independently, in table order. Return a list of fresh, independently mutable bytearrays in record order, even for repeated input objects. Only final values are observable.

If table A represents the prefix, `A.translate(T)[x] == T[A[x]]`. Induction gives the full pipeline via `reduce(bytearray.translate, tables)`. This preserves many-to-one maps, noncommuting stages and intermediate rounding. Deletion, expansion, cross-byte rules and observable intermediate stages need other methods. For example, replacing repeated spaces with one space cannot be represented this way.

## When to build the table

Let B be record count, N total bytes and k stage count. Both paths start with the same packed inputs and k supplied tables (256k bytes). The direct comparison uses the same built-in translation and a native reduction per record.

| Schedule | Bytes in intermediate results | Final bytes | Translate calls / new bytearrays |
|---|---:|---:|---:|
| Direct | (k−1)N | N | kB |
| Fused | 256(k−1) | N | B+k−1 |

For k > 1 fusion saves (k−1)(N−256) result bytes and (k−1)(B−1) calls. Choose the smaller byte volume, breaking ties by fewer calls. An empty batch or a single stage takes the direct path. A solitary record needs more than 256 bytes. With multiple records, 256 bytes suffice.

At B ≥ 256 no length probes are needed. Otherwise the first length plus B−1 is a lower bound. If inconclusive, sum remaining lengths with `sum(map(len, rest))` without slicing. At worst 255 probes are necessary for this exact choice given only individual lengths. On 255 one-byte records any unchecked record could have length two and change the decision.

Direct work is O(kN), fused work O(256k + N), plus dispatch and probes. Both store B output references and N output bytes. Direct reduction can have two record-sized temporaries alive. Fusion needs at most two 256-byte intermediate tables simultaneously, then one during output. No cross-call cache or invalidation. Packing other input types or building tables from callbacks would be extra work.

## Observed full-output checks

`experiment.py` records the actual lengths of newly returned bytearrays, including table construction. Each result byte corresponds to one logical source visit and one indexed mapping. These counts exclude allocator internals, hardware traffic, fixture creation and test instrumentation.

| Application | B × bytes, k | Length probes | Direct bytes → setup + output bytes | Calls before → after |
|---|---:|---:|---:|---:|
| Grayscale adjustment and quantization | 1 × 65,536, 4 | 1 | 262,144 → 768 + 65,536 | 4 → 4 |
| Fixed-width catalog normalization | 1,024 × 8, 3 | 0 | 24,576 → 512 + 8,192 | 3,072 → 1,026 |
| Machine event codes to staffing categories | 64 × 64, 3 | 64 | 12,288 → 512 + 4,096 | 192 → 66 |

One byte through 64 stages costs 64 direct bytes versus 16,129 forced fused bytes with equal call counts. The gate declines fusion. Conversely, for 255 one-byte records and two stages it chooses 510 bytes and 510 calls over 511 bytes and 256 calls. This conservative choice can miss a win.

If a fixed call costs the equivalent of c processed bytes, the simplified crossover is N + c(B−1) > 256 for k > 1, before gate and loop overhead. Even the extra length probes can hurt near the boundary. The byte threshold is exact for returned volume. Wall-time crossover remains unmeasured.

Lookup-table composition, image tone curves and loop fusion are established techniques. The experiment combines them with a bounded batch decision and explicit accounting for setup. Run `python3 -B experiment.py` and `python3 -B check.py` from this directory. The second script checks an independent scalar implementation and both cost formulas.
