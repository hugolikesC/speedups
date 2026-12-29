# Show catalogue categories for custom art prints

A print shop displays a category beside each listing. Different designs
can share a subject, print size and paper finish. The listing number packs
a serial above a 16-bit category code. The code gives the print width
first, so portrait and landscape sizes remain distinct.

`prepare` extracts the low 16 bits. `finish` decodes two bytes.

* The upper two bits of the high byte select the subject. The other six
  give the width in centimetres above a minimum of 10.
* The upper six bits of the low byte give the height above the same
  minimum. The last two select the paper finish.

For example, listing `0x2A948D` has serial 42 and category `0x948D`.
The high byte 148 selects Landscapes and a width of 30 cm. The low byte
141 selects a height of 45 cm and Gloss. The displayed category is
`Landscapes > 30 x 45 cm > Gloss`.

## Rendering a batch

The direct version formats both dimensions for every listing. The batch
version saves each complete path under its category code. On a miss it
joins two text fragments, one for each byte. It builds each fragment on
demand. Even two different categories can share the text through the
width, or the text from the height onward. Each side has only 256 possible
fragments. The final strings are appended in request order.

All tables start empty on each call. The batch version pays for two
256-slot lists and a dictionary entry per distinct category. On a short
list or when few fragments recur, this setup and the extra lookups can
outweigh the formatting saved.

## Synthetic listings

The generator assigns consecutive 32-bit serials with wraparound. The
largest batch has 8192 listings, so no serial repeats within a batch.
The seed selects the starting serial and category. The category advances
by 40503 per position modulo 65536 and restarts every k positions. The
step is odd and the modulus is a power of two, so the first k categories
are distinct. The renderer also accepts shuffled listings, duplicates
and combined exports. The checks cover every 16-bit category against an
independent division-based decoder.
