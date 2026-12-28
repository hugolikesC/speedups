# Warehouse count sheet import

A warehouse compares a stocktake export with a product catalogue. The catalogue uses compact bin and product codes. Count sheets add punctuation for readability and let staff use several names for the same stock unit. Each input row becomes a separate import record, preserving its position even if another row is identical.

For example, the count sheet row

    a-03.12.L2 / pc-001.407 ; 1,200 ; pcs

becomes

    A0312L2|PC001407|1200|EA

Codes retain leading zeros. The quantity stays in its reported unit. Pieces become EA, packs become PK and cartons become CTN. A pack and a single piece remain distinct because the number of pieces in a pack depends on the product.

## Row format

Rows use printable ASCII. A slash separates the bin from the product. Two semicolons delimit the count and unit. Both codes contain letters or digits and may include decorative blanks, dots and hyphens. Counts are nonnegative whole numbers with optional comma grouping. Units are EA, PCS, PK, PACK, CTN or CARTON in any letter case. Spaces around fields are optional. The sample export covers 64 aisles with 32 bays and four levels each. An odd step modulo 8192 visits all bins without a repeat.

## Batch conversion

The individual converter parses fields and normalizes each according to its role. In a batch, the same characters can be dropped everywhere because only the identifiers use dots and hyphens and only the count uses commas. A translation table built in the call also uppercases the codes and replaces both delimiters. Newlines separate records temporarily. Matching complete units between a field boundary and a newline leaves a product named PCS intact, even on the last row.

Short batches use individual conversions. Larger ones count distinct rows. If at least half the entries are repeats, the converter formats one copy of each row and looks up the answers in the original order. Nothing survives the call. Hashing mostly unique strings and allocating the joined text and replacement strings can outweigh the work saved. Signed adjustments or fractional counts would need different parsing because deleting their punctuation could change the amount.
