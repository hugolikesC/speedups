# Summing products by parent thresholds

Expand the expression into signed monomials and combine equal field powers. For each monomial, process children before parents. Each physical row multiplies its own fields by the matching totals of its children. Sibling choices are independent once that row is fixed. Unused rows still contribute multiplicity.

Each edge indexes distinct parent values once. Equality collects child weights at the matching key. Exclusion subtracts that bucket from the total. For an ordered comparison, sort parent thresholds and place each child at the first threshold it satisfies. Prefix sums recover all matching totals. Independent components contribute scalar factors.

A leaf with at most two fields per product can safely accumulate 16,384 contributions of magnitude at most 10¹² in signed 64 bits. Larger products, coefficients and joins use arbitrary precision.

Storage is linear in input rows for the bounded tree. Adjacent terms reuse unchanged subtree sums. Sorting and large integer products can dominate when few terms share work.
