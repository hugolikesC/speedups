# Wall art catalog labels

A print shop lists individual prints under categories defined by collection,
palette, medium and sheet size. Each listing needs its category displayed
in the order received, even when many prints share a category.

For example, the stock record
`fine-lines>navy-blue>matte-paper@297x420#P0000000000001` describes one
print. The index stores its category as the ASCII bytes
`b"fine-lines>navy-blue>matte-paper@297x420"`. The display label is
`Fine Lines > Navy Blue > Matte Paper > 29.7 x 42 cm`.

Names consist of lowercase ASCII words joined with hyphens. The three
names are separated by `>`. After `@` come width and height in whole
millimeters, in that order. The stock ID follows `#`. The size display
uses tenths of a centimeter and drops a zero fractional digit. Reversing
the dimensions changes the label.

## Category selection

The synthetic catalog combines eight collections, eight palettes, eight
media and sixteen sizes. The seed selects a starting position and an odd
step through these 8,192 combinations. Since the count is a power of two,
that step visits every combination before repeating. The first k positions
supply the categories. Record i uses category i modulo k and gets its own
print ID. Changing the batch length leaves the category sequence intact
for a given seed and k.

## Sharing work in one batch

`prepare` removes the stock ID and encodes the index key. `finish` decodes
that key, formats the names and converts the dimensions. Two different
stock IDs with the same key require exactly the same label.

`fast` works on the text before the stock ID. ASCII encoding and decoding
preserve that text exactly. It saves complete labels by category and, on
a miss, separately looks up the formatted names and dimensions. Each
fragment depends only on its own text. Even a complete catalog with no
repeated categories has only 512 distinct name combinations and 16 sizes.

The three dictionaries start empty and last for one call. Their storage
grows with the distinct categories, name combinations and sizes. Short
batches with little overlap can pay for several lookups and allocations
without reusing enough work to cover that cost.
