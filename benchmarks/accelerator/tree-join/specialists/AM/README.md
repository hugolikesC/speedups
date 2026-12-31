# League broadcast plans by category

The six tables have fixed roles. Group camera setups by site, keeping a count and a signed weight sum. Each venue adds that count and its own weight times that sum to its category. Accumulate outlet options separately and drop categories lacking either choice.

Index home and visiting commentary teams separately by club. Each fixture with both teams contributes the product of their counts and the fixture weight times both weight sums. Venue and outlet choices depend only on category, so multiply those factors into the fixture totals once per category.

Distributivity accounts for every combination, including duplicate records. A zero weight sum never removes a group with a positive count. The dictionaries accept sparse signed keys in any row order. They require space for distinct keys. Frequent missing fixture keys incur exception handling. Different join columns require another plan.
