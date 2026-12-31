# Ordered link pairs by directory

Each ordered pair of rows with equal directory keys in field 0 contributes the product of the incoming counts in field 3. Duplicate rows and pairs of a document with itself count separately.

The solver sums counts by directory in the smaller table. Each row in the other table multiplies its count by the matching total. A compact key range uses an array indexed from its minimum. Wider ranges use a map. A single directory needs only two totals and one exact multiplication. Expected time is linear in the combined row count. Extra space is linear in the smaller table.

Each directory total has magnitude at most 16,384 times 1,000,000. Each original pair contributes at most a trillion in magnitude. Limiting each block to 9,223,372 possible pairs keeps every product and partial sum within signed 64 bits. Combining blocks and multiplying two directory totals use arbitrary precision, so even large cancelling contributions remain exact.
