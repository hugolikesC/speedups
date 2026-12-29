# Shelf labels for paper packs

A stationery shop prints shelf strips for several displays. Every print request has its own job and line number. Copies of a product label can go to different displays, and distinct products can share a finish, a paper specification or a pack price.

For example, this request produces the single line below it.

```text
0000000029-0007|P0000000427|smooth  matte/natural white|210x297@120|40@1299
P0000000427 | SMOOTH MATTE / Natural White | 210 x 297 mm, 120 gsm |  40 sheets  $12.99 ($32.48/100)
```

## Format and assumptions

All records and results are printable ASCII bytes. The ten-digit job, hyphen, four-digit line number and separator occupy 16 bytes. `prepare` removes this routing header. The remaining fields give the product code, finish and color, dimensions in millimeters and weight in grams per square meter, then sheet count and total price in cents.

`finish` normalizes spaces and capitalization, aligns the columns and calculates a price per hundred sheets. For the example, 1299 cents times 100 divided by 40 gives 3247.5 cents. Rounding half up gives $32.48. All price calculations use integers. The formatter assumes valid fields, a positive sheet count and names that fit the display.

## Reuse in one print job

`fast` keeps a local dictionary of lines keyed by the whole product record. A new price for the same product code therefore gets a fresh line. On a miss it splits the product into columns. Each formatted column depends only on its own field, so three smaller dictionaries can share work across different products. The formatter appends one result for each request in order.

For a batch with D distinct product records, the implementation joins D lines. It formats each distinct name, specification and offer once. The dictionaries hold one entry per distinct record and per distinct field in those three groups. The output list and tuple take space proportional to the request count. All dictionaries expire when the call returns. Short jobs or feeds with mostly unique fields can spend more on hashing and storing values than they save on formatting.

## Synthetic catalog and checks

The generator selects a finish, tint, size, weight and pack count from a catalog of 16,384 combinations. Its product numbers advance by 5851, an odd stride through a power-of-two catalog, so the first 8192 selections have distinct combinations. Product selection uses the seed and the request index modulo the desired product count. Every request gets a different line number. Prices combine a packaging charge with paper cost by mass. The formatter accepts the supplied price independently of that pricing rule.

Run `python3 -B -bb check.py` with Python 3.10 or newer. The checks include hand calculations, a separate text formatter, 8192 distinct products per seed, reordered records, mixed jobs and a price revision.
