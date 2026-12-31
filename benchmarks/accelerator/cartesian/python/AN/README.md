# Reusing repeated field combinations in polynomial sums

Expand the expression and combine equal monomials. Each exponent occupies one byte because a valid expression has at most 64 leaves. Process smaller tables first. For each table, sum every required local product once, then combine terms that have become identical. This works by distributivity over independent table choices. Fields within a product always come from the same row. A missing table factor contributes the table length.

Group local products by the columns they read. For example, two powers of a price and quantity pair can reuse its frequency even when every order number differs. For larger inputs and costlier products, sample 64 projections. If at least eight repeat, count exact occurrences in chunks. Weight each distinct projection by its multiplicity. Abandon counting if distinct keys exceed half the row count.

Raw evaluation streams single-use fields and keeps reusable columns locally. Misleading samples can waste a counting pass or miss repetition. The algorithm relies on the distributed term limit.
