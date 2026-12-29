# Tile catalog section headings

A supplier exports one row per stock number. Several products can appear
under the same category, such as different pack sizes of the same tile.
A catalog preview needs the heading for every row in the order received.

Each row ends in a vertical bar and a 13-digit stock number. The text before
that fixed-width suffix is a category path. Its five fields describe the
section, material, shape, finish and shade. The catalog uses lowercase ASCII
words separated by spaces and puts a spaced slash between fields.

For example, the row
`wall tiles / ceramic / square / matte / deep blue|0000000000042`
has the path `wall tiles / ceramic / square / matte / deep blue`.
The display rule capitalizes each word, giving
`Wall Tiles / Ceramic / Square / Matte / Deep Blue`.

## Reusing parts of the heading

The direct version slices off the suffix and applies string title case.
The batch version looks up the complete path after the same slice. A hit
supplies the finished heading immediately. On a miss it splits at the last
spaced slash. One dictionary holds formatted parent paths including their
trailing separator. Another holds formatted shade names.

The separator contains no letters, so title case starts a new word on its
right. Formatting the two sides independently and joining them gives the
same heading as formatting the complete path. A new shade can reuse the
entire parent heading, and that shade can later appear under another parent.
This sharing can occur even when every complete path differs.

Each call builds empty dictionaries. It formats each distinct parent and
each distinct shade once and combines them once per distinct path. Storage
grows with the number and size of those strings and the output references.
A small catalog or a set of unrelated categories may gain little from reuse.
Splitting, hashing, allocating dictionaries and joining fragments can then
cost more than applying title case directly.

## Synthetic records

An odd stride visits all 32768 category codes before repeating. Each field
occupies separate bits and has distinct spellings. The first k paths cycle
through the stock rows, with a new number for every row. The largest stock
number is 2 to the power of 43, which fits the 13-digit field.

The synthetic catalog has 512 possible parent paths and 64 shades. Even
with 8192 distinct paths, the batch version therefore calls title case at
most 576 times. That bound depends on the vocabulary. The implementation
itself needs only the row format. The checks cover the cycle across
different request sizes, hand-worked examples, reordered and repeated
rows, mixed catalogs and empty input.
