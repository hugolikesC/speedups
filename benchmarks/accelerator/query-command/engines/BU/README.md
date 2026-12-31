# Checked sums over independent table choices

Try expands at most 64 products and combines equal terms. Four six-bit exponents per table encode repeated fields. Multiplying those fields on one physical row preserves correlations and duplicate rows retain their multiplicity.

The kernel sums isolated tables first and merges terms after each independent component. A zero subtotal can eliminate a term before any join index exists. Unused components still contribute their matching row counts.

Each filtered edge indexes its shorter table. Compact integer keys use direct addressing. Sparse keys use a map and ordered comparisons also sort distinct keys. Children send equal-key sums, complements or cumulative sums to parents. Each node retains counts and one weighted result per rank. After setup each product needs at most a linear pass over the rows for fixed formula size.

Three raw fields multiply within signed 64 bits. Larger products and unbounded sums use overflow checks. An intermediate overflow can require exact fallback even when later cancellation would yield a small answer.
