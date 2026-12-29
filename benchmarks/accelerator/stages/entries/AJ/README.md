# Parcel handling bands and shipping charge labels

A packing station prints one label per manifest line. A line such as
`0000000001-0005 300x220x040/00625/2` identifies a parcel and gives its
three outside dimensions in millimetres, packed mass in grams and
destination zone. The manifest number has ten digits and the line number
has four. The fixed 16-byte prefix includes the hyphen and space.
Removing it leaves the complete rate request, `300x220x040/00625/2`.
Two separate parcels can have exactly the same request.

## Synthetic tariff

A box may be turned to fit the smallest handling band. Sorting the
dimensions pairs the longest edge with the longest allowed edge, and
likewise for the other two. The limits are inclusive.

| Band | Maximum dimensions in mm | Surcharge in cents |
| --- | --- | --- |
| FLAT | 350 x 250 x 25 | 0 |
| PACK | 450 x 300 x 160 | 75 |
| CARTON | 600 x 400 x 350 | 150 |
| LARGE | All remaining sizes | 350 |

Each 500 grams or 2,500,000 cubic millimetres counts as one billing unit.
Round both counts up and take the larger. For zones 1 through 4, the base
charge in cents is 250 plus 40 times the zone. Add the band surcharge
once. Each billing unit then costs 30 cents plus 5 cents times the zone.

The example fits PACK. Its 2,640,000 cubic millimetres and 625 grams
each require two units. The base charge of 330 cents, 75-cent surcharge
and two 40-cent units give the label `Z2 PACK 1.0 kg $4.85`.

## Sharing work within one manifest

The direct calculation parses, classifies and formats every request.
The batch version saves each complete request's label as it goes.
Even when every request differs, identical carton dimensions share
the band and minimum billable weight. Different cartons or scale readings
can also yield the same band, billed units and zone. Those three values
determine the entire printed label, including the surcharge. Each input
appends one answer in order.

All three dictionaries start empty and last for one call. Space grows
with the distinct requests, carton descriptions and label combinations,
plus the ordered output. Short batches or a varied mix of custom boxes
and charges may save too little work to cover dictionary operations.

## Input construction and checks

The synthetic pool combines 64 dimension triples, 32 increasing loads
for each size and four zones. An odd stride visits every combination
once modulo 8,192. The seed shifts the starting combination and affects
the packed mass. Repeating the first k combinations by line position
gives exactly k requests while the line numbers remain unique. Packed
mass never exceeds 8,646 grams, so it fits the five-digit field.
All generated records are 35 bytes with a 19-byte rate request.

The checks use hand-worked labels and an independent calculation that
tries all six box orientations, converts volume to whole grams and
applies a separate table of zone charges. They cover band boundaries,
rounding, the full pool, partial cycles, reordered records, empty
manifests, mixed manifests and repeated lines.
