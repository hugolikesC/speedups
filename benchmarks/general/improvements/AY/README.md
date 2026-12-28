# Share immutable prefixes across equivalent sources

Several readers can ask for different lengths of the same sequence. Even
different source IDs can denote the same work. For example, two inventory
plans can have identical starting stock, capacity and weekly changes.
Requests for days 50, 100 and 200 from both plans need one simulation
through day 200. They can also share the actual tuples for days 50 and 100.

## The reusable part

The original prefix sharing method takes one maximum per source and
deduplicates request pairs. The dense source indexing rival also shares
text layouts and uses a length table for large batches. Here a **single
representative owns the maximum and its shorter results**. This extends
the sharing across numeric source IDs and across shorter slices of matching
text layouts.

1. Discover active IDs and maximum lengths. Use an array when the catalogue
   has at most four entries per request and a dictionary otherwise.
2. For inventory and lines, group equal immutable source tuples and take
   the greatest horizon in each group. For text, translate only the requested
   prefix into ordinary characters and tabs. Equal translated layouts,
   including their lengths, form a group. The actual printable characters
   cannot affect a column. Dictionary lookups use full key equality.
3. Materialize the longest result per group. If each request already asks
   for its full row, gather the rows directly. Otherwise allow direct slices
   when request count times maximum length is at most 4096. This bounds
   repeated copying even when a larger horizon subsumes several smaller ones.
4. For larger batches, point equivalent IDs at the same table of prefixes.
   Use dense slots only when their total count fits within eight per request
   and the source index is dense. Otherwise deduplicate pairs of representative
   and length in a dictionary. Gather answers in the original request order.

The limits control space and copying. Correctness is independent of them.
For any length n, later characters cannot alter previous tab stops, later
days cannot alter previous stock, and clipping a viewport keeps the same
line equation. Thus every requested answer equals the first n entries of
its representative's row. The rows and their elements are immutable, so
sharing leaves saved answers valid. Rescaling a line to its requested width
would violate this argument.

The same arrangement could serve a batch of previews of recurring calendar
dates when equivalent schedules have identical start dates, recurrence
rules and calendar versions. Each preview must be a prefix of the same
sequence. A rule that spreads a fixed number of appointments across the
chosen horizon would fail that test.

For Q requests, expected source and gather indexing takes O(Q) work and
space under ordinary hash costs for bounded numeric records. Text also pays
for translating and hashing the sum of per-source maximum lengths. The
longest rows require their combined lengths in tuple positions. Larger
batches copy each distinct shorter prefix per group once. With R equal
numeric sources requesting the same lengths, the stored prefix positions
can fall from R copies of each sequence to one. The Q outer references and
the cost of emitting distinct tuples remain.

## Application-specific construction

* **Columns.** A tab fills cells through the next multiple of eight.
  Expand a normalized layout with a separate marker for ordinary characters.
  Select every ordinary cell and every eighth cell. A tab covers exactly
  one multiple of eight, its last cell. The selected one-based positions
  are therefore precisely the answers, even for typed spaces and consecutive
  tabs. Short or tab-heavy layouts use the scalar step. Uniform layouts use
  ranges. In the expansion path at most one quarter of characters are tabs,
  so at most 2.75 cells per input byte are visited on average.
* **Inventory.** Retain the rival's fixed-week replay. For a long horizon,
  first simulate one week. Let p be the seven cumulative changes and d the
  last of them. A week starting at s avoids clipping exactly when
  `-min(p) <= s <= capacity - max(p)`. Its successor starts at s + d.
  For d nonzero the number of consecutive admissible starts is one plus
  the distance to the boundary in the direction of travel divided by
  abs(d), rounded down. Cap this by the weeks remaining. For a long enough
  span, fill each weekday by a strided range starting at s plus its offset.
  Resume ordinary clipped steps at the exact resulting stock. The 700-day
  drift check uses seven warm-up updates and seven ranges of 99 positions.
  The rival performs 700 daily updates. Both must produce all 700 integers.
* **Lines.** For byte-sized heights and n times width at most 65536, pack
  the sample indices and a vector of ones into separate integers with
  32-bit lanes. Reuse these two ramps across the batch. At scale S = 65536
  round both the exact intercept including the rounding bias and the slope
  upwards to multiples of 1/S. At index x the excess is strictly less than
  (1 + x)/S, hence less than 1/width. The original argument of the floor
  is a multiple of 1/width. This upward error cannot change its floor, even
  at a negative slope or an exact tie. Add 256 to the intercept so each
  requested scaled result is nonnegative and fits in 32 bits. Multiplying
  the two ramps by the scaled coefficients and adding gives these lanes by
  distributivity. Masking off unused high lanes also handles negative
  extrapolations beyond a shorter request. Extract bits 16 through 23 as
  signed or unsigned bytes to discard the bias. Since n is at most width
  plus one, the product bound implies n is at most 256. Other lines use
  integer strides or the rival's numerator range and floor division.

## Evidence and limits

Run `python3 -B check.py trial.py competitor.py` with the two reviewed
modules. Checks compare full values, exact tuple and integer types and
retained replies across five implementations. The following counts are
shorter tuple positions copied by the dense rival and this method. They
exclude kernel work, full-row storage, indexing and final gathering.

| Workload | Seed 1 rival | Seed 1 here | Seed 2 rival | Seed 2 here |
| --- | ---: | ---: | ---: | ---: |
| Caret columns | 2344 | 1512 | 3606 | 2397 |
| Inventory | 2048 | 1439 | 2040 | 1561 |
| Lines | 3083 | 2011 | 3915 | 2536 |
| Short labels | 0 | 0 | 0 | 0 |

The original prefix method also avoids repeated per-ID shorter slices
on these inputs. The visible numeric cases have no cross-ID savings.
The line cases pack 277 and 359 samples. The column cases inspect 384
and 516 expanded cells for 226 and 312 maximum positions respectively.
Both layout-sharing methods construct 607 and 527 positions for short
labels. No improvement in that count is claimed.

In each additional 24-source sharing check the horizons are 50, 100,
150 and 200. Equivalent numeric sources reduce longest-row construction
from 4800 positions to 200. The rival already shares the longest text row.
Across all three checks the shorter copies fall from 7200 to 300 per job.
This is a deliberately favorable example.

There are costs in the other direction. In the sparse inventory check,
sharing a longer simulation increases shorter copies from 81 to 411
because some original maximum lengths become slices. In the adversarial
text check all 24 tab-heavy layouts differ and have only one requested
length. Both methods construct 7680 positions. The extra discovery and
tab counting can lose there. Small lines can also make ramp setup and
integer packing expensive, and strided assignment still allocates and
writes every result. These are work counts and bounds, with no runtime
comparison.
