# Importing warehouse counts into a product catalog

A stocktake scanner emits a product label and an on-hand quantity.
The label has a letter-only family, a six-digit serial and a two-letter
color. Hyphens separate the three parts. The catalog uses an uppercase
product key without hyphens and expects a comma before the quantity.
For example, `Crate-000194-wh:11` becomes `CRATE000194WH,11`. The leading
zeros belong to the serial. Each scan produces its own row, including
repeat scans of the same product.

The generator starts at a seed-dependent serial and advances one place
at a time modulo one million. Even across a wrap, a run of at most 8192
serials contains no duplicates. The family and color depend on the serial.
The seed and serial determine an unsigned decimal count from 0 to 1200.
All rows use printable ASCII. Hyphens occur only between parts of a
product key, and a single colon separates the quantity.

## Batch conversion

The scalar operation removes hyphens, changes the separator and uppercases
the row. The batch operation joins rows with a newline and uses one byte
translation to apply all three changes. It builds the translation table
on that call. A newline cannot occur in the input or be produced by the
translation, so splitting restores the exact row boundaries and order.

Fewer than four rows use the scalar operation directly. If the two ends
match, a full equality count can establish that one converted row suffices.
For at least 128 rows, at most 16 distinct values among the first 32
suggest enough repeats to try indexing the rows. In that case the batch
contains each distinct input once, in dictionary insertion order. A lookup
for every original position restores all duplicates. The sample only
affects the choice of method, so a misleading prefix preserves the result.

The batch path needs temporary space proportional to the combined byte
length. Joining, splitting and table setup can outweigh the simple scalar
operations on short inputs. A repetitive prefix followed by unique scans
can waste space and work on dictionaries. A diverse prefix can also hide
repeats later in a shipment. The thresholds are heuristics.

Run `python3 -B -bb check.py` to check both implementations against a
field-by-field parser, including mixed batches and full-size inputs.
