# Drawing section labels from survey coordinates

A drafting team prints a site plan in 100 m squares. Each survey point needs the extent of its drawing section beside it in a point list. The input contains easting and northing in metres on a local grid. Each coordinate has four digits before the decimal point and two after it. The comma has no surrounding spaces. Both coordinates lie between 0 and 9999.99 m.

For example, `0713.45,1200.80` lies in column 7 and row 12. Its section ID is 712 and its label is `E [700, 800) m / N [1200, 1300) m`. The west and south edges belong to the section. A point exactly 800 m east belongs to the next column.

## From points to sections

The first two digits of each coordinate give its zero-based section index. Reading the two pairs together as a decimal integer gives 100 times the column plus the row. Division by 100 recovers both indices, including when the original text had leading zeros. No floating-point rounding is involved.

The synthetic points vary at centimetre precision. For a fixed seed, position i selects a section by its remainder modulo k. A step of 2,437 over 10,000 sections visits each section before repeating. Within each section, successive visits step by 61,803,397 over 100,000,000 centimetre positions. Both steps are coprime to their respective grid sizes, so even 8,192 points in a single section are distinct.

## Sharing the formatting work

The batch implementation keeps the two digit pairs as separate keys. A column stores its easting prefix and the labels already assembled in that column. A second table shares northing suffixes across columns. A repeated square can reuse the whole label. Even a list of distinct squares has at most 100 easting prefixes and 100 northing suffixes. Concatenating them gives the same text as formatting both bounds together.

All tables start empty for each call. The method uses one pass and stores one label per occupied square in addition to the output references and axis tables. For small batches, or when few coordinates share either axis, the dictionary work and storage may outweigh the formatting saved.
