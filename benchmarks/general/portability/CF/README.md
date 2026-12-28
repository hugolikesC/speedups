# First parcel scan in a delivery import

A dispatch desk receives parcel inquiries while handhelds upload batches from a single day's routes. For each requested parcel, return the zero-based index of the first matching row in import order, or −1 for no match. Preserve inquiry order and duplicates. A late upload may carry an earlier event time.

## Record format

Each row is a seven-integer tuple in this order.

| Field | Meaning |
| --- | --- |
| Device | Nonnegative device number |
| Base | First piece number in the device export, either 0 or 1 |
| Consignment | Seven-digit number unique to one shipment in this manifest |
| Piece | Piece number reported by the device, from base through base + count − 1 |
| Count | Parcels in the consignment, from 1 through 99 |
| Event | 0 loaded, 1 delivered, 2 delivery attempted |
| Minute | Local event minute of the day, from 0 through 1439 |

The printed parcel label appends a two-digit, one-based piece number to the consignment. For consignment 1234567, piece 0 on a zero-based loader and piece 1 on a one-based driver handset both project to 123456701. The base travels with each record. Any integer inquiry that has no matching label returns −1.

## Inputs and baseline

`cases(seed)` creates nine route manifests of 28 to 34 consignments each. Four fifths of shipments are single parcels in expectation. The rest have two or three parcels. Eight routes have uploaded loading and field events. The eighth loading device syncs after the field reports. The ninth route has yet to upload either batch.

Both cases use the same import. Ordinary traffic samples five inquiries per reporting route, one from the pending route and one reopened inquiry. The adverse batch requests a parcel from each consignment on the final two routes. These records arrive late or are still absent.

`project(row)` returns the printed label as an integer. `special(rows, requests)` builds a fresh dictionary, keeping the first index for each consignment and zero-based piece offset. It subtracts one from each wanted label to use that representation. For n rows and q inquiries it takes expected O(n + q) work and one entry per distinct parcel, plus the output. It assumes valid device settings and a single manifest namespace. It does not reconcile conflicting labels or update an index across imports.

Run `python3 -B check.py` in this directory with Python 3.10 or newer. Checks include both seeds, a separate linear search, reversed upload order, label boundaries and missing inquiries.
