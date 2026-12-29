# Cut list labels in feet and fractional inches

A workshop receives metric cut lists and wants a second display for
people reading a tape marked in sixteenths of an inch. Each part keeps
its original millimetre length. Only the display is rounded.

For example, `ORDER=1 PART=7 MM=1000` gives the integer 1000 and the
label `3 ft 3 3/8 in`. A label omits zero feet and reduces fractions to
lowest terms. An exact foot includes `0 in`.

## Conversion

The final field always has four decimal digits and represents 1 through
9,999 millimetres. The order and part number distinguish records with
the same length. An inch is 25.4 millimetres, so the number of sixteenths
is the length times 80 divided by 127. The denominator is odd, so an
integer length cannot land halfway between ticks. Adding 63 to the
numerator before integer division rounds to the nearest tick.

The example rounds to 630 ticks. Three feet use 576 ticks, leaving 54,
or three inches plus six sixteenths. Rounding the total first also
handles a carry into the next foot.

## Reusing a label or just part of it

`prepare` parses the last four characters. `finish` converts one length,
reduces the fraction and formats the label. `fast` keeps a dictionary
keyed by those four characters. Equal fields always give equal lengths.
A repeated field needs neither another integer conversion nor formatting.

Even when every length differs, one foot contains only 192 possible
sixteenth-inch positions. The longest valid length rounds to less than
33 feet. Two small lists hold the prefixes and inch portions as they
are first needed. Joining the two pieces gives exactly the same text as
formatting the full length. All lookups start empty for each batch.

The dictionary takes space proportional to the number of distinct
lengths, in addition to the output and 225 list slots. Small batches
with few repeated parts of a label can spend more work on allocation
and lookup than they save.

## Inputs and checks

The generator steps by 256 modulo 9,999 from an order-specific offset.
The stride is a power of two and the modulus is odd, so different
residues through the supported range select different lengths. Each
part number is unique within its order.

Run `python3 -B -bb check.py`. The checks include a separate conversion
that starts with whole inches, every supported millimetre length, mixed
orders, permutations and repeated records.
