# Counting destination lines per inbound link

Traffic field 1 matches page field 0. Each matching pair contributes the product of its two field 3 values. Grouping the shorter table by ID and multiplying each subtotal by every matching weight preserves duplicate rows and signs.

A single ID needs only a scan. Otherwise the index uses an array when the ID span fits within three slots per input row and a map for wider spans. Expected time is linear in both lengths. Storage is linear in the shorter length.

Each group has magnitude at most 16,384 × 10⁶. Multiplication by one row therefore fits int64. Scan blocks cover at most 9,223,372 potential pairs each, so even their absolute totals stay below 2⁶³ at 10¹² per pair. The solver uses arbitrary precision for the sum across blocks and for multiplying two single-ID subtotals when both tables can contribute several rows.
