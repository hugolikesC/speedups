# Spreadsheet labels for image tile samples

A mosaic editor exports pixel samples from a grid of 512 by 512 image tiles. A worksheet has one cell per tile. Selecting a pixel should reveal its tile's worksheet address. Several different pixels can point to the same cell, so each sample gets a label in input order.

The fixed-width ASCII record `027,014/079,211` identifies column 27 and row 14, then pixel offsets 79 and 211 within the tile. Columns and rows start at one. Offsets run from 0 to 255. The first stage reads the seven-character tile code `027,014`. The second returns `AA14`. In spreadsheet notation column 26 is Z and 27 is AA. Dividing the column number minus one by 26 gives the optional leading letter's one-based index and the last letter's zero-based index. Two letters suffice for this grid.

The batch implementation uses the seven original bytes as a key. Fixed-width ASCII gives exactly one encoding per tile. On a miss it looks up the column letters and the unpadded row separately, computing each component on first use. Even distinct tiles can share a row or column. The next pixel from a known tile needs only the complete label lookup. All three dictionaries start empty on every call.

The dictionaries retain one entry per encountered tile, column and row in addition to output storage. A short list with few shared coordinates can cost more in slicing, hashing and dictionary setup than direct conversion. The functions assume valid records with three digits per field and positive grid coordinates.

For the synthetic samples, each residue modulo k selects a tile in steps of 997 around the grid. Each position selects a local pixel in steps of 257. Both step sizes are odd and the respective grid sizes are powers of two, so each sequence visits all its positions before repeating. This gives exactly k tile codes and distinct pixel offsets throughout a batch of up to 8192 records. The seed selects the starting tile and pixel.
