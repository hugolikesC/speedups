# Share subtree sums across arithmetic terms

An equality makes two fields interchangeable in every match. The planner gives them one column number and substitutes known values from single-row tables. It expands the expression into signed products and combines equal terms, retaining repeated fields as powers.

Each subtree computes only the distinct parts of those products that depend on it. The empty product counts choices. A term ignoring a child still needs that child's count. An unused independent leaf contributes just its length.

For a fixed parent row, child choices are independent. Multiplication combines their sums, and adding over physical rows preserves duplicates and correlations. Factors depending only on the grouping key apply once per group. A zero total survives whenever the count is positive.

Equality uses key lookups. Inequality excluding one value subtracts the equal subtotal. Ordered comparisons share binary search boundaries across all prefix or suffix sums. A repeated prefix can prompt deduplication of lookup keys. Every distinct key is still checked.

Let N include all rows and parent probes, T count products including the empty one and D denote maximum degree. After bounded expression expansion, expected work is O(N log N + NT(D + 1)) with O(NT) auxiliary slots. These estimates count integer operations. Wide integers, many distinct products and sparse matches can make intermediate columns expensive.
