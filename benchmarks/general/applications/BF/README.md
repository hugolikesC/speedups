# Shelf availability and refill counts

A shop sends a complete inventory image at each poll. Each product has a
stable two-byte slot. The first byte is its shelf count, with 255 reserved
for an inactive listing. The second byte is a stockroom quantity from
0 through 255. Inactive products can still have stock in storage.

The dashboard counts active listings, empty shelves that can be refilled
from storage, and active listings with no stock in either place. The last
two counts are disjoint subsets of the first. Each complete record counts
once. An unmatched byte at the end waits for a partner.

## Snapshots

The generator uses 6,144 to 8,192 slots and 32 to 44 images. About four
fifths of the products start active. Every fifth update lists or retires
a small group. Eight promoted items receive three quarters of visits in
expectation. Other visits select regular active products. A visit removes
one shelf unit if available or moves up to twelve units from storage onto
an empty shelf. All quantities and identifiers are synthetic. The client
receives only the images.

## Exact summaries

`scan(data)` returns `(length, first, last, even, odd)`. The edge markers
are 1 for a zero byte, 2 for 255, and 0 for other positive quantities.
Both markers are `None` on empty input. Each count triple uses the order
`(active, refill, sold_out)`. The even triple is the dashboard result.
The odd triple counts complete pairs starting at offsets 1, 3, 5 and so
on, for pieces that may begin in the middle of a record.

For example, the bytes 8, 3, 0, 9, 0, 0, 255, 6, 2 yield the even triple
(3, 1, 1). The final 2 is pending. The odd triple is (4, 1, 0).

`merge(a, b)` swaps the right triples if the left length is odd. Between
two nonempty pieces exactly one adjacent pair crosses the cut. Its start
has the parity of the left length minus one. Adding this pair to the
proper triple counts every adjacent pair at its true start position.
The outer markers survive and lengths add. This gives the same summary
as concatenation for every cut, so either grouping of three pieces works.

## Implementation and costs

Byte translation encodes each category in two bits of a byte. The scanner
packs alternating markers into two little-endian integers. Intersecting
their zero flags counts pairs with neither shelf nor stockroom units.
Shifting the even flags by one byte aligns the odd-start pairs. The tally
also excludes any unmatched shelf byte.

`special().apply(data)` translates every new image. If all categories
match the previous image, every count and edge marker is unchanged.
Otherwise it recomputes both triples. It retains the previous category
bytes and a mask sized for that image. Work and temporary space are
linear in image length, including the cost of the integer operations.
Each merge combines two fixed-size summaries. The dashboard does not
report exact unit totals or identify individual products.

Run `python3 -B check.py` here with Python 3.10 or newer.
