# Sum a join without building groups

This scalar engine retains BY’s packed exponents and shared key ranks. It drops the preliminary count pass, root grouping and output sort. It combines identical monomials and substitutes equal join fields before evaluating rows.

Process children before parents. For each remaining term, split its factors into those from the current subtree and those outside it. If several outside expressions are proportional, their local factors can share one weighted sum by distributivity. An omitted branch contributes its matching count. A zero weighted sum can therefore disappear without losing another term’s multiplicity.

Each local product reads fields from the same physical row. Given that row, independent child sums multiply. Unrestricted sums fold into coefficients. Conditional joins index the shorter input and use exact key matches or cumulative sums. The final join feeds the scalar result directly.

Planning can dominate tiny requests. Many unrelated terms can require separate vectors of large integers. Run `python3 -IBS -bb check.py` for exhaustive comparisons on small inputs and analytic checks on large ones.
