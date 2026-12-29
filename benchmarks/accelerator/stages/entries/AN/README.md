# Drawing palette to linear RGB

A drawing editor exports each shape's opaque fill as a CSS swatch. Its
compositor needs the same fill in linear light so it can blend colors. Each
record stores the drawing slot above 24 bits of sRGB, with red in the high
byte of the color. Several shapes can use the same paint.

The first stage formats the color as a lowercase six-digit hex swatch with
a leading hash sign. The second decodes its three bytes and divides each by
255. For a normalized value at or below 0.04045, the linear intensity is
that value divided by 12.92. For a larger value, the converter adds 0.055,
divides by 1.055 and raises the result to the power 2.4. It scales each
intensity by 65,535, rounds to the nearest integer and packs red, green and
blue into successive 16-bit fields, red first.

For example, slot 42 with fill `0xFF0001` gives the record `0x2AFF0001` and
the swatch `#ff0001`. Red becomes 65,535, green stays zero and blue rounds
to 20. The packed result is `0xFFFF00000014`.

## Why the two stages can share work

A repeated swatch always gives the same packed result. A map that caches
by swatch can therefore skip the decoding and intensity calculations even
when every drawing slot differs.

The handwritten batch path extracts the color bits directly, avoiding the
hex round trip. A local dictionary saves finished colors. A second lookup
shares intensities across colors and channels, since a code has the same
transfer function in red, green and blue. Even an entirely distinct palette
needs at most 256 intensity calculations per job. A negative sentinel keeps
zero available for valid black levels.

Both lookups start fresh. The dictionary grows with the number of distinct
colors, and the channel table has 256 slots. The batch path also builds a
list before returning a tuple in input order. Allocating these structures
can cost more than converting a short list directly. The shortcut assumes
opaque sRGB fills and a common transfer function for every slot.

## Synthetic drawings

The seed selects a block of slot numbers and a starting color. The palette
advances by an odd step modulo `2**24`. This visits every color before
repeating, so its first k entries are distinct. Position i uses palette
entry `i % k`, starting at zero in each drawing. The slot numbers remain distinct
through 8,192 records and the packed inputs fit in 43 bits.
