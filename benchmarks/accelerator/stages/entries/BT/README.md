# Metric browsing paths for custom picture frames

A framing shop imports a supplier catalog. Each product has a distinct
stock code, but shoppers browse by frame profile, coating and opening size.
The shop needs a category path for each product in the original order.

For example, the supplier record `Desk & Wall/Blue-Grey/8 x 10 in/SKU-Q71`
belongs to `Desk & Wall/Blue-Grey/8 x 10 in`. Its browsing path is
`desk-and-wall/blue-grey/203.2x254.0-mm`.

## Input and conversion

The records, categories and results use printable ASCII bytes. A slash
separates fields and cannot occur inside one. The profile and coating use
letters, digits, spaces, hyphens and ampersands. Sizes are positive whole
numbers in inches or centimetres, with width first. The last field is a
product code.

`prepare` removes the product code. `finish` lowercases the names and writes
each ampersand as the word `and`. It replaces each run of spaces and
hyphens between words with one hyphen. Spelling variants can therefore
share a browsing path. The original code remains the product identifier.

The size conversion preserves orientation. One inch equals 254 tenths of
a millimetre and one centimetre equals 100. Integer division and remainder
give the whole millimetres and the single decimal digit exactly.

## Sharing work within a batch

`fast` looks up the full category after removing the code. On a miss, it
splits the category at its last slash. The two names determine the prefix
independently of size, and the size determines the metric suffix
independently of the names. Each part has a separate lookup. Concatenating
the parts produces the same bytes as normalizing all three fields together.

Every call starts with empty dictionaries. Storage beyond the output grows
with the numbers of distinct categories, name pairs and sizes. With little
overlap in any of these, or only a few records, slicing, hashing and storing
results can cost more than the direct conversion.

## Catalog construction and checks

The catalog combines 16 profiles, 16 coatings and 64 sizes. An odd step
through these 16,384 combinations visits each once before repeating.
Within a unit, width and the difference between height and width identify
the size. Cycling through the first k combinations for a seed gives exactly
k categories. Sequential stock codes keep the records distinct. Even when
all categories differ, at most 256 name pairs and 64 sizes need conversion.

Run `python3 -B -bb check.py` for hand examples, an independent decimal
conversion, generation checks, permutations, mixed catalogs, duplicate
records and custom orders with distinct name pairs and distinct sizes.
