# Fractional inch labels for sign blanks

A sign shop receives a metric cut list and prints a size label for each
piece. Each ASCII row starts with two positive, four-digit millimetre
dimensions in width-by-height order. The unit is always `mm`. A comma
separates the size from the job and piece numbers.

For the byte record `0300x0450 mm,JOB1-P0001`, `prepare` extracts the text
`0300x0450 mm`. The second stage, `finish`, produces the label
`11 13/16 x 17 11/16 in`. The printed dimensions are rounded for display.
The cut list keeps its original metric values.

## Rounding

An inch is exactly 25.4 mm, so each millimetre equals 80/127 of a
sixteenth of an inch. Divide 80 times the length by 127 and round up
when the remainder is at least 64. There are no exact halfway cases.
Adding 63 before integer division implements that rule. The formatter
then separates whole inches and reduces any remaining fraction.

## Sharing work within a batch

Different pieces can have the same size. The batch implementation keys
labels by the first nine bytes, which contain both dimensions in order.
The unit is fixed and the identifiers have no effect on the label.

Even if every size differs, a width on one piece can be a height on
another. A second dictionary formats each distinct four-digit length
once across both axes. Parsing those ASCII bytes as decimal integers
gives the same lengths as parsing the prepared text. Both dictionaries
start empty on every call.

The generated sizes use 256 choices per axis, from 100 to 1,375 mm in
5 mm steps. Each residue advances by 1,009 cells on a grid of 65,536
cells from a seed-dependent starting point. The odd step visits each
cell once before repeating. The piece number distinguishes every row.
The converter accepts other positive four-digit dimensions too.

The dictionaries take space proportional to the number of different
sizes and side lengths. In short batches or when few lengths recur,
slicing and lookups can cost more than the conversions they save.

Run `python3 -B -bb check.py` to check hand examples, independent rational
rounding, repeated sizes, arbitrary order and mixed jobs.
