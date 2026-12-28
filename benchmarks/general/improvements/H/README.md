# Gathering byte fields through a small set of positions

Suppose a recorder keeps one packed byte field per sensor channel. A fault report requests samples at a list of times. Several panels can request the same times in different orders, with repeats, and the report needs the whole list in order for every channel. The time positions might span hours even when only a few dozen distinct samples appear. Repeated access to a small set is useful independently of how far apart the samples are.

The same projection occurs in image resizing, stable checkpoint ranking, filtering a calendar and retrieving stock attributes. The inputs here are equal-width immutable byte strings and valid nonnegative positions. The result contains one complete byte string per field. All planning and conversion happen within the call.

## Make the positions local

The original window method translates a string of local indices using a 256-byte source slice as its table. Its greedy grouping is optimal for consecutive output groups served by contiguous source windows. The competing method uses aligned pages or transposes fields into native words for scattered reads.

A translate table can also hold bytes gathered from **any** 256 source positions. For example, the order `(800, 4, 800, 6000, 4)` has the three-position basis `(800, 4, 6000)` and codes `(0, 1, 0, 2, 1)`. This small example illustrates the factorization. Short calls can go straight to scalar selection.

A dictionary assigns consecutive codes on first use. Its insertion order lists the positions in exactly the same order as their codes. For each field, a single compiled `itemgetter` selects the listed bytes, which become the translate table after padding. If code j names position p, entry j contains the byte at p. Translating every request code therefore preserves order, repeats and arbitrary byte values, including zero. Padding is unreachable. The 257th distinct position produces code 256, which cannot enter a byte string. That conversion stops and the ordinary gather remains available.

For F fields, K requests and D distinct positions, this route uses K dictionary lookups, D insertions, FD source subscripts, F tables and FK internal byte lookups. It retains the codes and up to 257 dictionary entries during discovery. A probe also examines up to 512 requests. The final output still has FK bytes. There is no general reduction in that output bound.

In one checked example 16 fields of width 4,096 serve 4,096 requests for 63 distinct positions. The first two requests jump from 9 to 642. The original method falls back to 65,536 byte subscripts. The competing transpose uses 8,192 word subscripts, stages 65,536 interleaved bytes and packs 65,536 selected bytes before separating lanes. The small table route uses 1,008 byte subscripts plus 4,096 dictionary lookups and 65,536 internal translation lookups. Those operations have different costs.

## Regular orders can omit more work

A verified arithmetic progression becomes a slice. An integral downsampling ratio gives that slice directly from the pixel centre rule. An identity projection can reuse the immutable fields. For longer irregular orders a locality probe can lead to the greedy window cover, allowing short outliers within a total group budget. For a partial final page the implementation shifts the offsets once to use a full table ending at the last source byte. This avoids padding that page in every field.

For a resize from width W to N, output i selects the floor of (2i + 1)W / (2N). Let g be the greatest common divisor of W and 256N. Increasing i by T = 256N / g adds exactly 256 times W / g to the source position. Thus the low bytes repeat after T outputs and the aligned pages repeat their offset strings after W / g pages. A partial last page takes a prefix. Solving the centre inequality gives the first output at or beyond source L as `ceil(NL / W − 1/2)`.

The competing fixed-point ramp motivates a shorter calculation. Write W / (2N) as a reduced fraction a / b and let m be the smaller of T and N. Choose a power S of 256 at least 2mb and set s to the ceiling of aS / b. The upward error in the first m odd multiples of s / S is less than 1 / b, the smallest possible distance to the next integer. All floors are exact.

Choose a power B of 256 larger than (2m − 1)s + 1, with space for the fractional bytes and one whole byte. Form a number Z with base-B digits s, then m − 1 copies of 2s, then zero. Define Q by its digits s, 3s, …, (2m − 1)s. Multiplying Q by B and subtracting Q gives the successive differences, so Z = (B − 1)Q + (2m − 1)s. The remainder is smaller than B − 1 by construction. One division gives Q, and extracting the byte just above the fractional part gives the required codes.

In the checked resize from 4,096 to 6,144, one 384-code tile serves 16 pages. The division input takes 385 three-byte digits. The competing full ramp starts with 6,144 six-byte digits. Both still return 43,008 bytes across seven fields.

## Limits and checks

The calendar retains the competing weekend mask and compression approach. The finish order uses a stable sort, with ties in original index order. A narrow permutation already fits one translate table. Little work can disappear there. Dense scattered orders can use the competing word transpose with native packing and extraction in the same byte order. When requests outnumber source rows by at least two to one, unpacking the rows once avoids repeated integer boxing. It costs another tuple. Sparse reads use scalar selection.

The probes and cutoffs are heuristics. A checked order alternates between two distant positions for 2,048 requests, then visits 2,048 distinct positions. A late rejection wastes code construction before the transpose. Small batches, high diversity, many short windows and large integer divisions can all cost more than simpler methods. The counts give no timing result.

Run `python3 -B check.py trial.py competitor.py` with the two trusted modules. The checks compare direct, compiled, windowed, competing and revised outputs with a scalar specification. They include both visible seeds, empty inputs, ties, clipped pages, strided reads, native word batches, a 257th position and positions above 65,535. All 1,840 complete replies across 368 jobs passed, including rechecking saved replies. A further 1,560 small centre maps matched integer division.
