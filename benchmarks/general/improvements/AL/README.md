# Search candidate bands in order and retire finished queries

A masked byte search, a minimum-rating filter and a footprint test all ask which positions pass several conditions. A bitmap makes one intersection cheap. Building a bitmap for every position still visits the far end of the input even when the first few positions settle the answer.

## Method

Divide the candidate positions into bands. For first-match requests, evaluate all unresolved queries against the first band, record each hit in its original answer slot and carry only misses forward. Keep one predicate bitmap per distinct test reached in that band. Release those maps before building the next band. Stop as soon as no query remains. For placement counts every start matters, so add local counts over disjoint bands.

The nominal band holds 4,096 candidate bits. Floors use whole rows, at least one. A test can read past the last start in its band. Group longer patterns and taller shapes by rounding their required extent up to a power of two above the base size. Give each group its own band width and append only the extra input needed by its longest member. Thus one tall shape cannot force every short shape to use a tall band. These sizes are heuristics. Small jobs take the single-band path.

Suppose a band owns starts from 0 through 4,095 and the longest pattern is three bytes. Reading through byte 4,097 includes every test for a start at 4,095. A hit at that start is final. A miss rules out the entire owned range. Even a shorter pattern whose first complete hit lies in the extra bytes can retire immediately, since every earlier start also had enough input. Induction over bands proves that the first reported hit is globally first. End-of-input truncation only excludes positions where the pattern would run off the source.

## Specializations

* **Log.** The high bit represents position zero. After testing offset d, each surviving bit represents the position of that byte. Moving from the previous offset to d shifts survivors right by the difference. Intersecting with the new symbol plane keeps exactly the matches at those positions. The highest survivor gives the earliest matching byte position. Subtract d and check that trailing wildcards fit. A failure of that final length check eliminates every later start. Literal searches use byte search directly. On long sources a single fixed span with wildcard margins uses bounded byte search, and at most eight possible starts can be checked directly.
* **Catalog.** No overlap is needed. Inclusive threshold planes use the high bit for the first row. Minimum zero always passes. Pairs first try up to sixteen rows directly. Other queries get one scalar attempt at row zero on first bands of at least 1,024 rows. Duplicate fields remain separate constraints.
* **Floor.** Bit zero is the first cell, with no padding. Let R contain a one at every row origin and let w be the width. For a horizontal offset x less than w, `(R << (w - x)) - R` repeats a run of w minus x legal start columns. This follows by distributing the subtraction over row origins. The runs cannot overlap. Mask the shifted free cells once per x, then shift that result by y whole rows for each requested vertical offset. This prevents wrapping even if the two coordinate minima come from different points. The initial candidate mask contains only owned start rows, so no overlap is counted twice. An empty intersection skips the remaining offsets. Uniform boards use zero or the product of legal horizontal and vertical start counts.

## Costs and limits

This combines the shifted predicate masks of the original method with the rival's priority-ordered bit vectors, scalar pair probe and unpadded grid. The additional techniques are blocked processing, overlapping input regions, grouping by reach, retiring completed queries and sharing horizontal projections. The same approach could find the first production sample meeting several sensor tolerances at specified time lags. It requires stable ordered positions and a known bound on how far any test can read.

For a group of band width B and overlap H, a band reads at most B + H positions, with H smaller than B. With P distinct predicates reached, their bitmaps take at most P times that many bits plus object overhead. For floor bands multiply the position count by the row width and include the horizontal projections. The active lists and answers need linear space in the request count. Within a band the ordered searches translate one input byte per predicate position, plus a 256-byte translation table per built predicate. Intersections scale with the integer digit count. Pattern scans, dispatch, slices, grouping, direct probes and list construction also cost work.

Horizontal sharing can also save work on a small floor. Consider a 64 by 64 board with one blocked corner and a solid footprint eight cells wide and ten high. At least one placement survives every test. The rival constructs a legal-column mask for each of 80 offsets. Here zero horizontal displacement reuses the original plane, seven other displacements need clipping, and the nine further rows use 72 whole-row shifts. Both methods still have to intersect the footprint tests.

For a fixed group with early winners, bitmap construction can be independent of total source length. The following counts are derived from the checked examples with 16,393 positions. Each counts source bytes passed through predicate translation, excluding all other operations.

| Example | Full priority vectors | Candidate bands |
| --- | ---: | ---: |
| Three catalog minima first satisfied at row 37 | 49,179 | 12,288 |
| Two fixed symbols in `a?c`, hit at zero | 32,786 | 8,196 |
| Same pattern absent in all `a` bytes | 32,786 | 32,802 |
| Same two symbols separated by 4,094 wildcards, absent | 32,786 | 57,356 |

The short miss visits five bands, rebuilding both planes and rereading two bytes at each of four seams. The wide miss visits four bands but reads 4,095 extra bytes at each of three seams. The rarest-byte anchor from the strong control can also dismiss both misses by seeing that there are no occurrences of the final symbol.

A long series of misses, many reach groups, or selective predicates that fail late can favor the full index. Floor counting cannot retire early and may repeat setup across every band. Long offsets can still require source-sized vectors. All four original workloads on seeds 1 and 2 fit within the single-band path, so blocking itself saves no work on them. These work counts do not establish a runtime advantage.
