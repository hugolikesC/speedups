# Dimensional weight labels for shipping cartons

A packing station receives carton volumes in whole cubic millimetres. Its manifest uses four decimal digits to record dimensional weight in tenths of a kilogram. A printer turns that field into a label with one decimal place.

This example assumes five litres per kilogram, with any fraction of a tenth rounded up. Each band therefore spans 500,000 cubic millimetres. Positive volumes up to 4,999,500,000 fit in the manifest. The label describes dimensional weight alone.

A carton measuring 400 by 300 by 205 mm has a volume of 24,600,000 cubic millimetres. Its 24.6 litres correspond to 4.92 kilograms. Rounding up gives the manifest field `0050` and the label `5.0 kg`. A different carton of exactly 25 litres uses the same field.

## Shared work

`prepare` rounds the volume up to a band and writes the four-digit field. `finish` removes leading zeros from the whole kilograms and prints the last digit after the decimal point. Reusing a repeated field can save formatting work even if every volume differs.

For a job that only needs printed labels, `fast` keeps the integer band and skips writing the field. Dividing the band by ten gives the whole kilograms and the remainder gives the decimal digit. A dictionary local to the call saves one label per observed band. Each volume still contributes one result in input order. For small batches or mostly distinct bands the dictionary can add more work than it saves.

## Synthetic volumes

The generator advances by 73 modulo 9,999 for each new residue. The step is coprime to 9,999, so the first 8,192 residues have distinct bands. The distance below each upper limit advances by 173 modulo 500,000. Those numbers are also coprime, so repeated visits to a band give distinct volumes. The distance stays below one full band and cannot change the manifest field.

The checker covers both endpoints of every band, manually worked labels, nondividing group sizes, reordered batches, mixed seeds and repeated volumes.
