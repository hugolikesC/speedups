# Grouped arithmetic with sparse prefix sums

Expand the formula into signed monomials and combine equal terms. Six bits per exponent suffice because at most 48 leaves contribute. Replace a column by a literal only after verifying every value.

Each subtree reports counts and sums of requested products. Given a parent row, distinct child branches have independent choices. Multiply their contributions with that row’s factors, preserving column alignment. Sum alternatives. Separate counts preserve duplicates and groups whose signed totals vanish.

Equality uses shared slots. For `!=`, subtract matching sums from the total. Ordered joins sort the smaller distinct key set. With child keys sorted, parents read prefixes. With parent keys sorted, each child writes at the first accepting threshold. Reverse ranks for upper tails and adjust ties for strict comparisons. Sparse joins can discard rows without partners. Constant keys allow filtering one side and summing the two components independently.

For N rows and T collected terms, aggregation takes O((T+1)N) arithmetic operations. Indexing and output ordering cost O(N log N) expected time with linear storage. These bounds exclude expansion and integer bit costs. Each edge caches at most 65,536 vector entries. Distinct terms can force repeated scans. On tiny inputs, planning can cost more than enumeration.

Run `python3 -IBS -bb check.py`.
