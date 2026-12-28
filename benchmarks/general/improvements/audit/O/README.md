# When a changed tariff leaves every quote unchanged

A parcel manifest can use one distance band per service. A carrier revising the per-band rate may compensate with different service fees. If the compensation matches the routes on this manifest, each row keeps its price even though all three charge settings changed.

The packed-column implementation caches weight and distance subtotals. On installing a new tariff it discards the subtotal, even when the same immutable columns will give exactly the same final prices. The following audit checks both the arithmetic of the packed method and a way to establish equality before any packing.

## An exact check on observed bands

Consider consecutive blocks sharing the same immutable columns and weight step. The completed weight steps cancel when comparing two prices. For service s and distance band b, the remaining change is

    change in base + change in fee[s] + b × change in zone

This is an affine function of b. For each observed service, retain its lowest and highest band. If the change vanishes at both endpoints, it vanishes at every observed band between them. Conversely both endpoints occur, so a difference at either endpoint changes an actual output byte. For two distinct endpoints, a nonzero change in zone immediately rules out equality. For a single endpoint, only one price comparison is needed. Unused services cannot affect any row.

The audit implements this check in `compact`. It keeps a list of blocks to evaluate and the position supplying each original reply. A repeated price vector can share the previous immutable reply. The audit runs the submitted method on the retained blocks and restores the full sequence before comparing it to a separate row calculation. A different operation, a different column tuple by identity, or a changed weight step starts a fresh run. Object identity is sufficient here because the inputs are immutable. Equal copies can miss reuse safely.

## A favorable family and its boundary

Each of 16 quotes uses the same 1,024 parcels, eight services and weight step four. Service s uses band (3s + 1) modulo 8. The base and zone vary, and the fee is 96 + s minus the base and the zone charge for that service's band. All terms are nonnegative and the full-domain bound stays below 256. Each parcel therefore costs 96 + s plus its completed weight steps.

Every tariff transition changes settings. Each tariff needs a weight table, a nonzero distance charge and a nonconstant fee table. Following the code gives the counts below. The last row moves one parcel to the next band and applies the same comparison again.

| Evaluation | Blocks passed to packing | Full input columns packed | Output conversions |
| --- | ---: | ---: | ---: |
| Submitted method on either manifest | 16 | 48 | 16 |
| With band check on original manifest | 1 | 3 | 1 |
| With band check after one route changes | 16 | 48 | 16 |

These counts exclude the fixed-size integer setup, table construction, translations, comparisons and allocations. The extra check reads 1,024 service and distance pairs once, then checks up to eight services on each of 15 transitions. It also builds and expands a position list. Every original answer still has 1,024 bytes. On the modified manifest only the final price changes on every transition. The check has to reject reuse and adds work to the original calculation.

For B tariffs on n fixed rows using A active services, the favorable case needs O(n + BA + B) work including the first column calculation and restoring order, with a bounded tariff domain. The submitted path processes O(Bn) column bytes on this family. A short run may favor packed operations over building a summary in Python. This is a comparison of work, with no elapsed performance claim.

## Independent tests

Run `python3 -B audit.py` with the original module and the improved module as the two arguments in that order. Only use trusted sources. The reference counts crossed weight and distance boundaries by binary search. For the other operations it chooses a layer per pixel, tests complete two-slot attendance per host and checks switches a bit at a time.

* All 256 byte weights occur in both directions for steps 1 through 257 and a 513-bit step. Tariffs reach 255 on the last ascending lane. Reversing the lanes must reverse the reply.
* All 1,000 ordered triples from ten blocks exercise table changes, special cases, repeated service columns, empty input and lengths 11 and 12.
* All 64 subsets of two services crossed with three bands are checked against 75 alternative tariffs each. The certificate must agree in both directions with whole-vector equality.
* Mixed streams in both orders exercise all four operations across lengths from zero to 513. The audit checks plain tuples, exact bytes, duplicates, ordering and previously saved replies.

All 1,070 payloads agreed across the reference, direct method, submitted method and expanded replies. Each produced 8,752 blocks and 252,000 output bytes in total. The modified manifest produced eight distinct replies across 16 quotes. No two neighboring replies were equal.

The same argument applies to a fixed set of sensor readings grouped by instrument model. When each model's calibration is affine, comparing the old and new formulas at observed extremes can establish that every calibrated value is unchanged. If readings are rounded, equality of the underlying affine values remains sufficient. Equality of rounded endpoints alone can miss an interior difference.
