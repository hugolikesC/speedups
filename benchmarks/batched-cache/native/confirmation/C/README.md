# Museum stocktake and gallery labels

Run `python3 -B check.py` here with Python 3.10 or later. The check covers both
seeds, compares every answer with an independent calculation and repeats the
queries in reverse. It uses fixed-width decimal text for the accession numbers
and a standard XML writer for the labels.

| Seed | Stream | Lists | Requests | Distinct IDs |
| --- | --- | ---: | ---: | ---: |
| 325741 | c-accession-order | 38 | 1014 | 1014 |
| 325741 | c-gallery-proofs | 36 | 835 | 231 |
| 918353 | c-accession-order | 38 | 996 | 996 |
| 918353 | c-gallery-proofs | 36 | 791 | 218 |

**Stocktake.** Staff scan each component once, drawer by drawer. The callback
turns a mark such as `1996.12.3` into the integer `19960123` so that sorting
uses the numeric year, lot and component. This cheap operation assumes valid
marks with at most three lot digits and one component digit. Lots stay
together even though the drawers mix acquisition years.

**Gallery proofs.** Each of six rooms needs an overview, four display photo
sheets and a final print run. Three-dimensional objects have a second photo.
The print run starts with one highlight per display for the guide, then
covers the wall pieces before the plinths. Each request uses a fresh string.
An approved object yields an XML label with escaped text, a year or year
range and dimensions in centimetres. Pending objects yield `None`.

Untimed setup uses local seeded generators to invent records and materialise
all lists. The gallery catalogue stays fixed and read-only. These streams
cover clean identifiers and short labels in memory. They omit database
access, edits, printing and image processing.
