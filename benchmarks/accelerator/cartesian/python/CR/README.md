# Sharing products within a table

Each monomial packs its column exponents into one integer, a byte per column. A formula has at most 64 leaves, so adding keys multiplies monomials without carries. Equal terms combine before scanning.

Eliminate one table at a time. Sum each requested local product over its rows, multiply by the remaining term and combine equal terms again. This follows from distributivity. Products within a row preserve correlations. An absent table contributes its row count.

A compressed trie shares prefixes in column order. Computing `a*b*c` and `a*b*d` together uses three multiplications per row because both reuse `a*b`. Different powers can share a prefix too. Only values with multiple consumers need storage. Single-use products stream into the next multiplication or sum. Each block budgets 65,536 slots for saved column and product entries.

A lone monomial bypasses trie construction. For short tables or products sharing only suffixes, planning and buffering can cost more than separate scans.
