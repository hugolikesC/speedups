# Paired Boolean counts by cohort

Compare any two aligned Boolean columns, or stream all column pairs. Each record can be true, false or unknown in each column. Each cohort has its own membership mask, so cohorts may overlap. The result is an exact 3 × 3 table per pair and cohort.

Python 3.10 or newer suffices. From this directory run

```sh
python3 -B pairwise.py example.json
python3 -B pairwise.py --grouped example.json
python3 -B check.py
python3 -B bench.py --repeats 8
python3 -B bench.py --rows 128 --repeats 8
```

[example.json](example.json) contains nine synthetic records. Supply a JSON object with two mappings, `columns` of named strings over `1`, `0`, `?` and `cohorts` of named strings over `1`, `0`. All strings must be equally long and aligned by record. Input defaults to standard input. Output is one JSON object per line. Pair orientation follows the original column order. The grouped option can change the order of pairs, preserving orientation and cohort order.

For A against B on the full example, every cell equals one.

| Left / right | True | False | Unknown |
|---|---|---|---|
| True | tt | tf | tu |
| False | ft | ff | fu |
| Unknown | ut | uf | uu |

The left column wins on tf, loses on ft and ties on tt + ff. These four cells are the matched records. The other five cells form the unknown count. The left-only and right-only counts are tu + fu and ut + uf. Two unknown values contribute to uu, outside ties. The example therefore has one win, one loss, two ties and five records with an unknown.

## Reuse from Python

```python
from pairwise import Column, PairIndex, membership

a = Column.from_codes("111000???")
b = Column.from_values([True, False, None] * 3)
index = PairIndex([a, b], [membership("111111111"), membership("101010101")])
full, alternate = index.compare(0, 1)
assert (full.wins, full.losses, full.ties, full.unknown) == (1, 1, 2, 5)
assert alternate.matched == 2
```

Bit i is record i, starting at bit 0. The first character of a string is record 0. Packed input uses `Column(size, known, true)` where true bits must be known. A disjoint yes/no pair such as a bulk `Vote` converts with `Column(v.n, v.yes | v.no, v.yes)`. Supply integer cohort masks directly or use `membership`. Empty cohorts, repeated cohorts and comparisons with the same column are supported. The caller supplies the common record order.

`index.all_pairs()` yields `(i, j, rows)` in ascending order with i < j. Each tuple of rows retains the cohort order. Use `index.grouped_pairs()` to reuse work when many columns share a few distinct patterns of known records.

## Why the counts are exact

For one cohort let n count members, a and b count known records on the left and right, and l and r count true records. These five margins are computed once. On records known on both sides let k count all records, x and y count left and right true values, and t count both true. These four counts are integer mask intersections followed by `bit_count()`. Subtracting within the matched records and then using the margins gives the whole table.

```text
 t          x-t          l-x
 y-t        k-x-y+t      a-l-k+x
 r-y        b-r-k+y      n-a-b+k
```

The final entry follows from inclusion and exclusion on known records. Equal known masks give k = a = b, x = l and y = r, leaving only one intersection count. Containment gives k and one true count for free. Disjoint masks give zero matches. The implementation compares the masks themselves after restricting to the union of cohorts. Equal cardinalities alone would be insufficient.

For two partially overlapping coverage groups of p and q columns, the common known mask is identical for every cross-group pair. Per cohort the grouped path computes one k, p + q true projections and pq true/true intersections. This replaces 4pq population counts with 1 + p + q + pq. It keeps projections for one block at a time.

## Checks and costs

[check.py](check.py) compared both pair traversals and ordered queries to [a scalar oracle](oracle.py). The exhaustive cases use every ordered pair of ternary strings and every cohort mask at lengths 0 through 4, giving 111,151 tables. Another 5,979 tables cover boundaries, overlapping and disjoint masks, duplicate columns, reversed order and sparse high bits. All passed, along with 27 malformed-input checks.

[bench.py](bench.py) times all 66 pairs of 12 columns across 16 cohorts, giving 1,056 complete tables. All methods start from the same packed columns. Direct computes nine cell masks per pair and intersects each with the cohorts. Four uses precomputed true and false margins plus four intersections per result. Adaptive selects the formula by mask relationship. Grouped also reuses coverage blocks and includes restoring the reference order. Every output is checked against Direct.

The [recorded run](bench.tsv) used 16,384 synthetic records and eight rotations of method order. Figures are median CPU milliseconds, including setup and result materialization. Input generation, validation against the baseline, parsing and printing are outside the timer. The separate setup column in the raw file measures index construction alone. [A second run](small.tsv) uses 128 records.

| Known records | Direct | Four | Adaptive | Grouped |
|---|---:|---:|---:|---:|
| All known | 3.949 | 4.107 | 1.616 | 1.634 |
| Shared gaps | 4.790 | 4.051 | 1.598 | 1.651 |
| Two overlapping groups | 6.244 | 4.067 | 3.099 | 1.859 |
| Nested | 6.100 | 4.036 | 2.583 | 2.669 |
| Independent | 7.021 | 3.951 | 4.161 | 4.144 |

Grouping two overlapping patterns gave a 2.19× gain over Four in this run. For independent gaps Four was about 5% faster than either adaptive traversal. Timings depend on the processor, interpreter, cohort sizes and coverage structure.
