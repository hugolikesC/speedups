# Summing independent factors before expansion

A product can contain several sums that share no tables. The kernel
flattens multiplication and groups factors connected by a shared table.
Each group can be summed separately because every choice in one group
pairs with every choice in another. Eight independent two-term sums
therefore require eight separate additions and a final product. Expanding
them together would produce 256 terms.

Within a group, products of overlapping sums still require distribution.
Each column exponent occupies one byte of an integer. A formula has at
most 64 leaves, so adding these integers combines powers without carries.
Matching terms share a coefficient.

For each table the kernel sums a given product of fields once per call.
It multiplies fields from the same row before adding, preserving their
correlation. Products of one, two or three fields use dedicated loops.
Unused tables contribute their row counts.

Many distinct products on one large table still require repeated scans.
Small inputs can spend more work on grouping than on arithmetic.
