# Allocating six express van spaces

A retail depot has packed cartons for eight shops and six products. It
can move six cartons to an express van ahead of the regular delivery.
The preview gives priority to shops likely to run short. Every carton for
a given shop and product shares the same urgency. Choosing a carton does
not update stock during the preview.

A manifest entry is the integer `6 * shop + product`, with both numbers
starting at zero. Positions distinguish cartons with the same code. Each
frame applies all replacements before scoring the current manifest. Return
six zero-based positions in decreasing urgency, breaking ties by earlier
scan position. Even a fully covered manifest fills all six spaces.

## Inputs and scoring

All 110 fields are nonnegative integer counts or percentages. Each suffix
below is a decimal index without leading zeros.

| Field | Meaning |
|---|---|
| `days_s` | Days until the regular delivery at shop s |
| `factor_p` | Campaign demand percentage for product p, with 100 as normal |
| `rate_i` | Expected daily sales in units for code i |
| `stock_i` | Available units for code i |

Projected demand is days times rate times campaign percentage divided by
100, rounded up to whole units. A covered shop receives zero. Otherwise
the score is the missing share of demand rounded up to basis points.
The second stage rounds up to quarter bands. For example, with demand
100, stocks of 74 and 50 both receive band 2. Stock of 49 receives band 3.

Ordinary traffic has four dispatches with eight previews each. Small
stocktakes, sales revisions and occasional route or campaign changes
arrive between scans. Each dispatch ends with a refresh without changes.
The adverse stream brings a newly scanned manifest, new route and campaign
figures and widespread count revisions at every preview.

## Specialist and transfer

The specialist builds a reverse index from fields to the 48 possible
codes. It refreshes each affected code once after all writes. For positive
demand D and stock U below D the band equals `4 - (4 * U // D)`.
Rounding a value up to basis points before rounding up to a multiple of
2,500 gives the same band because every band boundary is already an
integer number of basis points.

The manifest fits in bytes. A translation table maps each position to its
band. Searching the resulting bytes from band 4 down to 0 and left to right
within a band preserves ties and duplicates. A change of manifest triggers
a fresh ranking.

With unchanged positions, let the previous sixth carton have band B at
position J. A changed code can be ignored for ranking if its better band
across the edit is below B, or equals B and its first occurrence is after
J. Absent codes are harmless. If every change passes this test, no previous
winner changed band and no outsider can displace one. All refreshed bands
are retained even when the six positions can be reused.

A general runtime can apply the same cutoff test to a pure calculation
by retaining the previous final score and earliest position per distinct
item. It must still refresh dependencies when an input changes which
fields are read. The byte representation needs a small domain. Comparing
long manifests, checking many tied positions or rebuilding a frequently
changing order can outweigh reuse.

Run `python3 -B check.py` to compare every result with fresh scoring and
stable full sorting. Extra cases cover duplicate cartons, band boundaries,
inactive fields becoming relevant and changes to manifest order.
