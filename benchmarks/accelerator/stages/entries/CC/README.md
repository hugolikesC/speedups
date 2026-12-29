# Spreadsheet labels for drawing tiles

A drawing editor exports point locations. A production checklist uses one spreadsheet cell per tile of the drawing. The job attaches a cell address to every point in export order so marks on the same tile refer to the same checklist entry.

The drawing has 100 columns and 100 rows. The printable byte record `27,63/042,960` locates a point in tile `27,63`, with offsets of 42 and 960 thousandths of a tile along the two axes. Both tile indices start at zero in the southwest corner. Spreadsheet columns run from A to CV, and row 1 is at the top. East index 27 gives AB and north index 63 gives row 37, so the answer is `AB37`.

## Sharing the work

The first stage takes the five bytes before the slash. The second converts the two indices to a column name and row number. Repeated tile coordinates need only one conversion even when every point has a different offset.

The handwritten batch implementation keeps the formatted address for each tile it encounters. On a miss it decodes the two fixed-width decimal fields directly from their ASCII digits. It also keeps separate lists for column names and row numbers. Even a batch visiting each tile only once can share the column conversion down a column and the row conversion across a row.

All tables start inside the call. There are 200 axis slots and at most 10,000 distinct cell entries, plus the ordered output. For short batches or points with little overlap, allocating the tables and storing each new address may outweigh the work saved. The digit positions and two-letter column limit depend on the specified grid and export format.

## Synthetic points and checks

For a request for k tiles, the generator cycles through k slots. A stride of 137 modulo 10,000 assigns distinct tiles because the stride is coprime to 10,000. Successive visits within one tile advance by 7,001 modulo 1,000,000 in the combined offset field. This is also a full cycle, so every point in a batch of up to 8,192 is distinct. The seed changes the starting position. The conversion functions work in arbitrary order.

The checks compare both paths to a separate one-based spreadsheet conversion, exercise all grid coordinates and cover repeated points, permuted input, mixed seeds and empty batches.
