# One quiet sample can disable reuse across a pulse sweep

Appending a zero to a nonnegative signal cannot add a pulse. A trigger is
nonnegative and firing requires a strictly higher sample. Rearming at the
last sample also leaves the reply unchanged. This gives a way to test an
index size limit without changing a single requested answer.

The submitted pulse detector indexes signals up to 2,896 samples. Above
that size, the square of the sample count exceeds its budget of 2²³ bits.
The fallback sorts distinct levels and remembers only the previous pair
of threshold ranks. Whenever either rank changes it scans the entire
signal and constructs a fresh tuple. This can discard a useful index even
when very few distinct sample values occur.

## Two tests at the limit

The first signal has four peaks. Each rises from 16 to 31 and falls back
to 16. A quiet region cycling through the levels 0 to 15 separates each
pair of peaks. Try every reset from 0 to 15 with every trigger from 15 to
30. All 256 pairs of ranks are distinct. Every reset rearms the detector
between peaks, leaving 16 different replies of four indices each. A cache
keyed only by the pair of ranks cannot hit on this sweep.

The second signal alternates 0 and 2 for 1,447 pairs, then ends in 1 and
0. Alternate requests (0, 1) and (1, 1) sixteen times. The two reset
levels put the detector in different states just after the 1, but the next
0 leaves it armed either way. Every request emits the same 1,447 indices.

| Signal | Samples | Fallback sample visits | Distinct reply tuples retained | Index slots in those tuples | Slots with grouped levels |
| --- | ---: | ---: | ---: | ---: | ---: |
| Four peaks | 2,896 | 0 | 16 | 64 | 64 |
| Four peaks plus zero | 2,897 | 741,632 | 256 | 1,024 | 64 |
| Alternating | 2,896 | 0 | 1 | 1,447 | 1,447 |
| Alternating plus zero | 2,897 | 92,704 | 32 | 46,304 | 1,447 |

The sample visits follow from the fallback loop, multiplying the signal
length by the number of consecutive runs of rank pairs. Zero in this
column still requires index construction, searches, integer operations
and decoding. The retained counts use tuple identity while the complete
stream is live. Each slot holds one reference. The counts exclude the
outer tuple, integer objects, dictionary storage and allocation overhead.
No timing or total memory ratio follows from this table.

## Build one mask per distinct level

For a threshold comparison, equal samples must all qualify together or
all fail together. No binary search for the last qualifying value can
return a rank inside a tied group. The submitted index stores every
intermediate mask as individual positions join the set. Most of these
masks are unreachable on quantized signals.

The grouped demonstration in `audit.py` sets one bit per original position
in a byte array for that sample value. Visit the distinct values in
ascending order, OR each array into the cumulative mask and keep the
result. After visiting a value, the mask marks exactly the positions
whose values are at most that large. Right binary search on distinct
levels now yields the same mask as the original search on all positions.
The demonstration retains the submitted pulse state calculation and
decoding policy so the index change can be checked in isolation.

With n samples and d levels, the raw mask budget can use d times the
rounded-up byte width of n bits. For the longer four-peak trace that is
32 × 363 = 11,616 bytes. The three-level trace needs 1,089 bytes by the
same rule. Building the grouped index takes one pass over the samples,
sorting d values and processing d bit vectors. Account separately for
the temporary arrays, cumulative integers, conversions and object headers.
The prototype stops if its raw byte budget would be exceeded. A general
implementation should retain a scalar fallback and can cache a few recent
rank pairs there for alternating presets.

The same grouping applies to fixed prices or capacity requirements drawn
from a small menu. Intersecting the resulting masks can find the eligible
positions under several limits. The pulse state formula is specific to
the detector. When nearly every value differs, grouping still requires
quadratic bit storage. A single request may favor a scan. Dense, changing
outputs also retain the cost of converting many set bits to indices.

## Audit coverage

Run `audit.py` with the reviewed original and improved Python modules as
its two arguments. The independent pulse reference alternates forward
searches for a strict crossing and a later reset. Separate references
consume the remaining budgets for jobs and fill pages by subtracting word
widths. Checks compare complete nested types and values in order with
both implementations and revisit saved replies after subsequent calls.

The small enumerations cover every signal of length zero through five
over four levels, every job list of length zero through three over six
cost pairs, and word lists of length zero through four over three widths
and two line heights. Each gets a 25-setting sweep including equality and
overlap. Further checks cover empty requests, the 256-bit request limit,
larger data values, zero costs, forced placement, cache turnover, indexed
admission and both appended-zero tests. All 1,879 streams and 48,029
ordered replies agreed. This is bounded evidence of correctness.
