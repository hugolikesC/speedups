# Conveyor bin packing

A packing station displays eight candidate parcels for the next pick.
Each destination has a primary bin and a reserve bin. A parcel can use
the reserve when it cannot go into the primary bin. The display favours
large parcels that can leave the belt immediately. It evaluates each
candidate against the current window's capacities. A pick can change
the next window. The eight suggestions do not reserve capacity together.

## Data and scoring

Destinations are numbered 0 through 7. For example, `p3_cc`, `p3_g` and
`p3_cm` specify remaining cubic centimetres, remaining grams and the
longest dimension accepted by destination three's primary bin. Replace
`p` with `r` for the reserve. The 48 fields are present from the start.
All replacements take effect before ranking, including in the first
window. Zero capacity is allowed.

The scanner sends one integer per parcel. Bit numbers start at zero.

| Measurement | Bits | Parcel range |
| --- | --- | --- |
| Destination | 0–2 | 0–7 |
| Longest dimension in centimetres | 3–9 | 1–127 |
| Mass in grams | 11–25 | 1–32,767 |
| Volume in cubic centimetres | 27–46 | 1–1,048,575 |

All other bits are zero. Each bin limit can range from zero through the
corresponding maximum. A parcel fits when all three measurements are
within their inclusive limits. The model assumes that usable volume and
the opening limit have already been estimated by the station.

A primary placement earns the parcel's volume. A reserve placement loses
1,500 cubic centimetres of credit for extra handling, with a floor of
zero. An unplaceable parcel earns zero. The second stage rounds credit
up to whole litres. For example, a parcel of 8,100 cubic centimetres
ranks in band nine in the primary bin and band seven in reserve. A primary fit
avoids reading the reserve fields. Failure on volume avoids reading mass
and dimension for that bin.

Return the eight zero-based positions with highest bands, breaking ties
by earlier position. Equal scanner records at different positions count
separately. Zero-credit positions fill any vacancies in input order.

## Competing implementation

`special` packs each bin's limits into the scanner layout, with the
destination bits set to seven and bits 10, 26 and 47 set as guards. An
update replaces just the affected measurement. Subtracting a parcel
tests all three limits. The destination cannot borrow. For each higher
field with a guard of value G in its own units, subtraction produces
G + limit − measurement, always between 1 and 2G − 1. No borrow reaches
the next field. All three guards remain set exactly when the parcel fits.

The heap keeps positive winners ordered by band and negative position.
Before it fills, zero is the cutoff. Once full, its worst band c cannot
decrease. A later parcel of volume at most 1,000c can at best tie an
earlier winner. Testing this bound against the high bits skips even the
first bin lookup. If primary placement fails, reserve needs volume above
1,000c + 1,500 to compete. Every parcel that passes both its applicable
bound and fit test strictly beats the cutoff. When fewer than eight
positive positions exist, the first eight positions contain enough
unchosen zeros to complete the result.

With n positions and h heap admissions, the scan uses O(n + h log k)
work plus O(k log k) to order the winners. Setup covers all 48 fields.
Each replacement takes constant work. Storage beyond the input and
returned tuples consists of 16 packed bin limits, a small field layout
and O(k) candidates. No per-parcel history survives a frame.

## Workloads and checks

Both synthetic streams have 32 windows of 150 to 220 parcels. Ordinary
windows draw 60 percent of positions in expectation from a fixed catalog
of 24 entries. The rest are individually measured parcels. After the
first window, zero to three bins receive new balances or are exchanged.
The adverse stream represents a busy dispatch period with partly filled
bins, heavier one-off parcels, only eight percent catalog draws and
updates to eight to fourteen bins. Large parcels often fail the fit
test, keeping the cutoff low.

Run `python3 -B check.py` for full fresh scoring, stable sorting, exact
reply comparisons, field and value checks, a hand-worked sequence and
measurement boundary tests. The checker derives the pruning counts from
the exact top eight of each preceding prefix. Skips count positions that
need no bin lookup. First occurrences are the subset where the parcel
record has never appeared earlier in the stream.

| Seed | Stream | Positions | Items occurring once | Skips | First occurrences skipped | Reserve tests |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Ordinary | 5,959 | 2,410 | 5,038 | 2,060 | 44 |
| 2 | Ordinary | 5,952 | 2,366 | 4,974 | 1,957 | 107 |
| 1 | Adverse | 5,907 | 5,450 | 1,220 | 1,017 | 3,927 |
| 2 | Adverse | 5,732 | 5,275 | 917 | 787 | 4,179 |

A general ranking runtime could accept a cheap upper bound on the
**final** score. In position order, it can test this bound against a full
heap before validating dependencies or computing a missing value. This
can skip even an item never seen before. The bound must hold across all
permitted field values. A previous observed score alone gives no such
guarantee. A skipped item has no newly established score and must remain
eligible in later windows. Loose bounds, expensive guards or processing
positions out of order reduce the benefit. Out-of-order ties also need
an explicit position comparison.
