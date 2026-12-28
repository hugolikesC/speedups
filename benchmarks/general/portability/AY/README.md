# Parcel quotes at the packing bench

Each record is a snapshot of one booking. A scale or address correction
adds a new record immediately after the original. Keep both quotes in
stream order. All prices and handling rules are synthetic.

The ten integer fields, in order, are parcel number, revision, service,
zone, mass in grams, three sides in whole centimetres from longest to
shortest, remote delivery flag and signature flag. Parcel numbers start
at one. Revision zero is the booking and one is the correction. Zones
range from one to five. Mass and sides are positive. The two flags are
zero or one and both are zero for lockers.

## Rating rules

Each reply contains status, billable half-kilograms and charge in cents.
Apply the first matching rule.

1. Refer to manual pricing with status 2 if mass exceeds 30,000 grams,
   the longest side exceeds 120 cm, or length plus twice the sum of the
   other two sides exceeds 300 cm.
2. Require a different delivery service with status 1 if a locker parcel
   exceeds 10,000 grams or any sorted side exceeds its matching limit
   of 60, 40 and 35 cm.
3. Otherwise return status 0 and a quote. Round mass up to whole units
   of 500 grams. For doorstep delivery also round volume up to units of
   2,500 cubic centimetres and use the greater unit count.

Statuses 1 and 2 have zero units and zero charge. With z denoting zone,
the tariff includes the first billable unit.

| Service | First unit | Each additional unit |
|---|---:|---:|
| 0 locker | 240 + 25z | 15 |
| 1 standard doorstep | 350 + 55z | 14 + z |
| 2 express doorstep | 575 + 80z | 23 + 2z |

Add 260 cents for remote delivery and 120 for a signature. A standard
zone 2 parcel measuring 25 by 20 by 15 cm with no extras costs 492 cents
at 900 grams. A correction to 1,600 grams raises the quote to 508 cents.

## Streams and baseline

`cases(seed)` returns ordinary and adverse streams with empty request
tuples. Each begins with 300 to 380 bookings. In the ordinary stream,
batches of 12 to 34 parcels share a carton, declared mass and delivery
profile, with occasional signature changes. The last batch may be
shorter. The adverse stream mixes independent bookings. In both streams
each booking has a one in fourteen chance of a corrected zone or weight.

`compute(row)` rates one snapshot. The baseline `special(rows, requests)`
compares all eight tariff fields with the preceding record and reuses
the last reply on an exact match. It forms a tuple key per record and
holds only the previous key and quote across iterations. Changes to
fields that leave the price unchanged can still trigger a fresh quote.
The stream takes linear work and one answer per input record.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The checks use seeds 1 and 2, a separate tariff formula, an indexing
guard and cases on either side of the weight and dimension limits.
