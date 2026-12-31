# Sharing grouped sums across a join tree

A table of identical rows contributes one choice with a multiplicity. A fixed row turns its comparisons into filters on neighboring tables. The planner substitutes fixed fields, identifies equal columns and collects signed monomials. Six bits per exponent suffice for at most 48 leaves. Independent components fold into the coefficients before the root scan. Powers of the grouping field move outside that scan.

Each subtree sends a count and sums of distinct products to its parent, grouped by the connecting field. One scan computes these together, sharing intermediate multiplications. Factors depending only on the outgoing key can wait until rows have been grouped. Equality uses a dictionary. Inequality uses total minus equality for exclusion, or prefixes and suffixes over the smaller sorted key domain for ordered comparisons.

Multiplying sibling sums is exact because their choices are independent given a parent row. Products within one row use that same row throughout. Separate counts preserve duplicates and groups with cancelling totals.

Let N count input rows and W bound the slots and arithmetic steps per local plan, including final weighting. For up to eight tables, expected work after planning is O(NW + N log(N+1)) and auxiliary space is O(NW) under unit-cost arithmetic. Distinct keys enlarge dictionaries, wide expansions increase W and large integers raise arithmetic costs. Planning can dominate tiny inputs.
