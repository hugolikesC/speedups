# Roll length labels in two unit systems

A shop sells remnants by the whole centimetre. Its stock records store
integer micrometres, while the inventory feed exports each saleable
length as decimal text in centimetres. A shelf label prints that field
and gives the equivalent length in feet and inches, rounded down to the
nearest eighth of an inch. Both readings describe the quantity on offer.

For example, 1,009,999 micrometres gives the field `100` and the label
`100 cm / 3 ft 3 1/4 in`. One eighth of an inch is 3,175 micrometres.
The offered metre contains 314 complete eighths. Three feet account for
288 of them, leaving 26 eighths, or three and a quarter inches. Converting
the original record directly would include part of the unsold remainder.

## Converting a batch

`prepare` drops the sub-centimetre remainder and produces the text field.
`finish` prints it unchanged and converts it to an integer for the second
reading. Each centimetre equals 400/127 eighths of an inch. Integer
division gives the number of complete eighths without floating point
rounding. The label reduces fractions and omits zero fractions.

`fast` uses the whole centimetre count as a dictionary key. Its decimal
representation is unique, so equal keys always give the same field and
label. This also avoids parsing that field back into a number. Each new
length needs a feet count and an inch suffix. Even when every length is
different, the remainder within one foot has only 96 possible values.
The function formats each suffix on demand and shares it across lengths,
appending the full label in input order.

Both lookups start empty on every call. The dictionary can grow to one
entry per distinct length, alongside 96 suffix slots and the output.
Short batches may get little reuse. Nearly all distinct lengths can make
the cost of storing complete labels outweigh the work avoided.

## Synthetic records and checks

`make(seed, n, k)` cycles through k lengths. The step of 137 centimetres
modulo 10,000 visits distinct lengths for all supported slots. Each
return to a slot advances the micrometre remainder by 193 modulo 10,000.
Both steps are coprime to 10,000, so neither sequence can repeat within
8,192 steps. This keeps raw records distinct even for one shared length.

Run `python3 -B -bb check.py` to check the generator, manual examples,
all 96 suffixes, permutations, repeated inputs and mixed batches. The
checks decode the printed measurements and verify that another eighth
of an inch would exceed the offered length.
