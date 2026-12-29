# Parcel dispatch labels

A packing station prints a sorting label for every parcel in a manifest. The consignment reference identifies the parcel on a separate tracking slip. Several parcels can therefore need identical sorting labels.

Each row starts with six digits. The first is the dispatch zone from 1 to 8, the second identifies the packaging, and the last four give the packed weight from 0400 to 9999 grams. A space separates those digits from the consignment reference. The station accepts only rows in this format.

`prepare` extracts the six digits as a numeric sort key. Sorting by that key would group parcels by zone, then packaging, then exact weight. `finish` rounds the weight up to the next half kilogram, keeping exact multiples unchanged. It also applies the minimum band for the packaging.

| Code | Packaging | Minimum band |
| --- | --- | --- |
| 0 | Flat mailer | 0.5 kg |
| 1 | Book box | 1.0 kg |
| 2 | Standard box | 2.5 kg |
| 3 | Large box | 4.5 kg |

For example, `220400 P0000000001-0005` has key 220400. The 400-gram reading rounds up to 0.5 kg, but the standard box raises the label to `Zone 2 / Standard box / 2.5 kg band`.

## Sharing the formatting work

Equal keys always need the same text. Even different readings such as 4501 and 4999 grams share a band when the zone and packaging agree. The handwritten batch path exploits both cases.

The four weight digits reserve 10000 consecutive numbers for each zone and packaging pair. This is exactly twenty 500-gram intervals. Subtracting one from the whole key before dividing by 500 keeps 4500 grams in the lower interval and starts the next one at 4501. The quotient identifies the pair and the rounded reading. Its remainder modulo twenty plus one gives the number of half kilograms before applying the packaging minimum.

`fast` builds a fresh dictionary of at most 640 such entries, formats a label on the first occurrence of each interval and appends one result per row in order. It still parses every row. With few shared intervals the dictionary can add overhead. If labels included exact grams or consignment references, this grouping would be invalid.

## Synthetic manifests

Reference suffixes distinguish individual rows. The generator selects a profile using the seed and the zero-based row index modulo the requested number of distinct keys. Its stride of 10007 is coprime to the 307200 combinations of zone, packaging and reading. Distinct residues therefore select distinct profiles throughout the supported range.
