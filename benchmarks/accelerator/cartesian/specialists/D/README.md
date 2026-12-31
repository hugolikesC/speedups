# Ink totals for food labels

The solver checks the exact expression tree and expects format, artwork, order and press tables in that order. Lengths may differ. An empty table gives zero.

For each format, subtract twice the side margin from width and twice the end margin from height. Sum the resulting widths as W and the products of adjusted width and height as A. The colour area weighted by coverage is W times the sum of band height times colour coverage. For black ink, multiply A by summed black coverage, then subtract W times the sum of black coverage times combined band and reserve height.

Sum cartons times packs plus spares and samples across orders. For each press setting, add its startup copies once per order and multiply this count by each ink rate. Sum the two channels separately and multiply by their respective weighted areas.

Add one purge per combination, converting microlitres to picolitres. Distributivity keeps correlated products within rows and requires at most one scan per table.
