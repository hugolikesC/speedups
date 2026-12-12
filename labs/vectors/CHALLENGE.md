# Exact overlap search by column

For **8,192 records with 2,048 possible tags**, building the lazy index and answering 12 fresh top-ten queries took **3.83 ms**. A direct search on the supplied integer masks took **8.40 ms**, so the first batch was **2.19× faster**. Which method wins changes with table size, query density and reuse.

Run `python3 -B challenge.py` here with Python 3.10+ and the local `binary` package. No compiler is needed. Use nonnegative masks with coordinate j in bit j.

~~~python
from challenge import Columns

idx = Columns([1, 15, 3], 4)
assert idx.search(3, 2) == [(1, 2), (2, 2)]
~~~

## What the timings include

Each record has a category and 4–20 other tags. Each query has a category and 1–5 other tags. Data are generated with seed 91487. Times are median elapsed times over five rounds with randomized method order on a shared arm64 CPU running Python 3.15.0. Inputs are already integer masks. Setup includes packing or building lists. Timings exclude imports, data generation, verification and teardown. The first batch includes setup. The next 12 queries are new. Warm timing repeats all 24 twice. No answers are cached.

| Method | Setup ms | Setup + 12 ms | Next 12 µs/query | Warm µs/query |
|---|---:|---:|---:|---:|
| Direct stable sort of hits and early zeros | 0.001 | 8.402 | 764.61 | 734.92 |
| Packed [BinaryIndex](binary/README.md) heap | 1.466 | 10.316 | 745.59 | 729.75 |
| Posting intersections | 21.621 | 21.791 | 15.14 | 11.93 |
| All columns up front | 13.818 | 13.918 | 6.97 | 6.13 |
| Columns on demand | 2.859 | 3.830 | 83.62 | 6.20 |

With a warm index, eager columns were **1.95× faster** than posting intersections and 119× faster than the packed scan. The extra build time over packed pays back around query 18. Lazy construction wins the first batch here, but new columns still cost time. For short queries the posting baseline intersects pairs of ID sets for multiple matches. Single matches need only the first k IDs per list, since later IDs already have k predecessors with at least their score.

## When the packed scan wins

Warm µs per query at k=10 on other generated inputs. Codes select one of 64 prototypes and flip each bit with probability ¼. Uniform bits are independent.

| Input, rows × bits | Packed | Eager | Lazy |
|---|---:|---:|---:|
| Codes, 4,096 × 128 | 208.25 | 36.20 | 37.60 |
| Codes, 128 × 128 | 10.96 | 15.81 | 16.04 |
| Uniform, 4,096 × 128 | 201.12 | 39.46 | 38.53 |
| Uniform, 4,096 × 1,024 | 283.30 | 290.59 | 294.64 |
| Uniform, 128 × 1,024 | 13.47 | 103.37 | 116.83 |

With just six tags per row and two per query among 8,192 tags, postings won warm at 3.11 µs against 3.61 µs for eager columns on 4,096 rows. Prefer scans for small tables or dense, wide queries. Measure first on your own data.

## Why the order is exact

A column holds one row bitmap with row zero in the highest used bit. For each selected coordinate, its bits contribute one to the matching rows. Three equal-weight bitmaps reduce to a parity bitmap and a majority bitmap of twice the weight. Repeating this forms the binary digits of all overlap counts. Split rows by each digit from high to low, visiting ones first. Within a score, extract high row bits first for ascending IDs.

Eager mode (`lazy=False`) transposes eight columns at a time and drops the packed rows. Lazy mode keeps those rows and extracts individual columns or whole tiles. On the tag input it held 2 MiB of packed rows and 97 columns after 24 queries, another 97 KiB of logical bits before Python overhead. It can eventually hold both layouts. Huge feature IDs and large k can be expensive.

Only binary dot products are covered. The script checks 1,225 rankings against coordinate sums and every timed batch against an independent full sort, including scores and ties.
