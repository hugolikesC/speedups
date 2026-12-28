# Cancel locally before building an index

A global sweep finds exactly which independent additive terms can
affect the batch. It also has to prepare every endpoint and
track which answers are active. This alternative spends a few extra
measurements to avoid that coordination when most cancellation occurs
inside one request.

For booklets and trails, reverse the sign of a range by swapping its
endpoints. Sort starts and ends separately for each answer and pair by
rank. For any additive prefix P, the answer still contains the same sum
of `P(end) - P(start)` because neither multiset changed. At a cut, the
starts to its left form an initial segment of the pairs, as do the ends.
The difference in their counts is exactly the signed coverage. Only one
direction crosses there, so the pairs visit each position as many times
as the absolute net coefficient. Booklets batch disjoint pieces by sign
for escape counting. Trails keep the original orientation for connectors.

The choice of terms matters. Split the stretch `(0, 5)` into `(0, 2)`
and `(3, 5)`. The global implementation measures edge 2 to 3 and the
new straight connector separately. They are the same edge. Treating
adjacent connectors as ranges lets the whole change cancel before
reading a single coordinate. This works in reverse too.

For filters let B be a window's energy. Replace weighted windows with
successive differences weighted by cumulative taps, plus the final window
weighted by the tap sum. A difference needs only the strip between the
starts minus the strip between the stops. This identity also works when
the two strips overlap. Zero total weight removes the final window.

Matching sorts two lists of r integers for an answer with r ranges.
Filter planning is linear in the tap count. The competitor budgets one
source pass. Filters compare the individual
window and strip costs first. If the estimated batch exceeds that budget,
a dense prefix replaces local work. Booklets and trails switch when paired
lengths exceed the budget. This includes recomputing the current answer.
A dense prefix stores one integer per boundary, even in unused gaps.

## Work and failure case

Each cell below gives global positions against local measurements after
fallback. Counts exclude the 24 trail connectors common to both methods.

| Input | Seed 1 | Seed 2 |
|---|---|---|
| Transient sample squares | 436 vs 450 | 513 vs 530 |
| Paragraph appearances | 117 vs 164 | 118 vs 160 |
| Trail edges | 52 vs 58 | 49 vs 56 |
| Smoothing sample squares | 3,884 vs 4,096 | 3,872 vs 4,096 |

Run `python3 -B check.py path/to/trial.py`. The check expands signed
coverage independently. Its per-answer column counts nonzero positions
for filters and absolute multiplicity for unit ranges. The transient
windows share an interior and have zero tap sum, so their strip counts
match that column. The smoothing filters have mixed signs but no
cancellation. The signed sweep still sorts 640 events. The alternative
uses a dense prefix because the 6,871 and 6,958 per-answer positions
exceed the budget. Booklet batches count five characters in each of
12 joined strings per seed, even though some paragraphs recur.

The strongest reason local cancellation can lose is repeated support
across answers. On 64 samples take 20 filters starting at 3 with width
40, stride 1 and taps `(-j, j)` for j from 1 through 20. All answers
depend on the same two samples. The local method squares 40 samples
counting repeats, while the global sweep squares two. Transfer needs
pure additive terms, exact arithmetic and enough independence across
requests. Position counts alone cannot establish elapsed speed.
