# Printing shelf labels for ribbon cartons

A stock intake list identifies every carton. The shelf label describes the product, so two cartons can have different serial numbers and need the same label. Each result is 80 printable ASCII bytes. The printer wraps at 40 columns, with no embedded line breaks.

The last six decimal digits of a scan are its serial. `prepare` removes them and restores the product number to nine ASCII digits, including leading zeros. The digits encode fabric, colour, width in millimetres, length per roll in metres and roll count in fields of 1, 1, 2, 3 and 2 digits. Width, length and count are positive. Each of the ten fabric and ten colour codes has a fixed name.

For example, scan `31902506000042` has serial `000042` and product code `031902506`. Its two rows are

```text
Blue satin ribbon              031902506
19 mm ~ 3/4 in          6 x 25 m = 150 m
```

`finish` rounds the width to the nearest sixteenth of an inch and reduces the fraction. One millimetre equals 80/127 sixteenths, so adding 63 before integer division by 127 gives the nearest integer. A half tie is impossible with this odd denominator. The metric width stays on the label.

## Sharing work on the first request

`fast` looks up the complete label by the integer product number. For a new product it separates the number into style, width and bundle fields and looks up each independently. Each saved field includes its zero-padded digits. Concatenating those digits in order reconstructs the exact product code. Even a job with distinct product codes can reuse a reduced fraction, a heading or a bundle calculation.

All tables start inside the call. Two small lists cover the two-digit style and width fields. Dictionaries grow with distinct bundles and products. The extra lookups, storage and initial formatting can cost more than direct conversion for short jobs or unfamiliar combinations.

## Synthetic inputs and checks

The catalogue has 100 styles, 16 widths, eight lengths and eight roll counts. The generator advances by 7,919 positions modulo 102,400 for each residue of the item index modulo k. The step shares no factor with the catalogue size, so distinct residues select distinct products. The seed sets the starting offset and serial base. Consecutive serials keep all scans unique and fit in six digits.

Run `python3 -B -bb check.py` for hand-worked labels, independent rational checks of all supported widths, repeat patterns, mixed seeds and shuffled inputs, including the 8,192-product case.
