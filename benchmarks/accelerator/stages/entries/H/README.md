# Metric carton labels

A warehouse scan assigns a serial number to each carton. The printed shelf
label describes the outside dimensions, the volume the carton occupies and
its gross weight. Hollow space inside a carton still takes up shelf space.

A scan such as `C00000000000001 0250,0125,0100,00307` ends in a 20-character
ASCII specification. Its three four-digit dimensions are millimetres in
length, width and height order. The five-digit weight is in grams.
`prepare` extracts that specification as bytes for the label queue.
`finish` turns it into the following text.

```text
25.0 x 12.5 x 10.0 cm, 3.13 L, 0.307 kg
```

The product is 3,125,000 cubic millimetres, or 3.125 litres. Each centilitre
is 10,000 cubic millimetres. Adding 5,000 before integer division rounds to
the nearest centilitre with ties up. Dimensions and weight convert exactly
by moving the decimal point. The routines assume valid positive quantities
in the fixed-width format, including leading zeros.

## Sharing work within a batch

The serial matters for tracking, but two cartons with equal specifications
can use the same label. Even with distinct specifications, the same box
size may hold many different loads.

`fast` builds two dictionaries from scratch. It keys full labels by the
ASCII text suffix, which compares equal exactly when the encoded bytes
would match. It also keys the dimension and volume text by the first 14
characters of that suffix. Each new weight needs only the decimal point
after its first two digits, with one possible leading zero removed. Each
input appends its label in the original order.

The sample inventory has four footprints, four heights and 512 fill
levels per size. The generator rotates the size by the seed. Each further
cycle through the sizes advances the fill level by one modulo 512. Thus
8,192 distinct specifications are possible. The formatter accepts other
sizes and weights without any predefined catalogue.

Under ordinary hashing, processing is linear in record count. Extra space
covers the output and one entry per distinct specification and size.
Small jobs or entirely different sizes may make direct conversion cheaper.

Run `python3 -B -bb check.py` for manual examples, an independent decimal
calculation, generator checks and reordered batches from both test seeds.
