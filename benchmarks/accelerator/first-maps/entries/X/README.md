# Sizing tabs in a drawing index

A layout editor needs a width for every tab before placing a set of drawings. Each label contains a project number, a sheet number and a drawing title. For example, the editor might display `0184-0271 / West wing`. The input is a nonempty sequence of up to 96 printable ASCII bytes. The output is an integer width in pixels.

The editor uses a fixed display face in uppercase. Each space or character in `I1.!:` takes three pixels. Characters in `-/()[]` take four and those in `MW@` take ten. Every other glyph takes seven. The face has no kerning. Adjacent glyphs have a one-pixel gap and each side has six pixels of padding. The tab rounds up to a multiple of four pixels. For example, `wi-1` needs 20 pixels of lettering, three gaps and 12 pixels of padding. The tab is 36 pixels wide.

The generator advances sheet numbers by 73 modulo 10000. Those numbers are coprime, so all 8192 requested labels can have distinct sheet numbers even if titles repeat.

## Batch calculation

The individual operation uppercases the label and adds glyph widths. For two or more labels, the batch operation builds a translation table for both cases. Each translated byte counts the glyph and a trailing gap. Summing the translated bytes leaves one extra gap. Subtracting it, adding 12 pixels of padding and allowing three for upward rounding gives a net addition of 14 before clearing the lowest two bits.

A dictionary detects repeated labels. When every label is distinct, the batch returns the widths directly in input order. Otherwise it measures each distinct label once and looks up the width at every original position. All preparation happens within the call.

Building the table and hashing labels can cost more than measuring a few short tabs directly. Each translation also allocates a temporary byte string. The fixed widths and case mapping apply only to this face and ASCII alphabet. A different font with kerning would need pair measurements.
