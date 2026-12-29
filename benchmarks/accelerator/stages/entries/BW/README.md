# Grid references for canvas markers

A drawing editor exports markers as two five-digit ASCII pixel coordinates,
x first and y second, separated by a comma. The canvas spans 100,000 pixels
on each axis and has 100 by 100 pixel cells. Coordinates, rows and columns
start at zero. The editor indexes cells in row-major order and prints a
three-digit row and column on each marker label.

For example, the record `01458,20347` puts a marker in column 14 and row
203. Its cell number is 203014 and its printed reference is `203-014`.

## Two ways to produce the labels

Each coordinate's last two digits give the offset inside its cell. The
remaining three digits give the column or row. Since there are 1,000
columns, parsing the row digits followed by the column digits gives the
cell number. Dividing that number by 1,000 recovers both parts for printing.
Distinct pixels in one cell share the same number, so a table could reuse
the formatted label even if no coordinate pair repeats.

For a request that only needs labels, the batch path selects both slices in
row and column order and joins them with a hyphen. The fixed-width input
already supplies every leading zero. The selector is built once per call
and the result keeps every input position, including duplicates. Creating
the selector can cost more than it saves for a short request. This path
still constructs a label for each marker and relies on the exact field
widths and cell size.

## Synthetic inputs

The generator advances 7,919 cells modulo 1,000,000 for each new slot
and 137 pixels modulo 10,000 for each return to that slot. Both steps are
coprime to their respective moduli. Thus the first 8,192 slots have distinct
cell numbers, and even 8,192 visits to one cell have distinct pixel offsets.
The seed fixes the starting cell and offset. Only the slot determines the
cell for a given seed, regardless of the requested batch length.
