# Passing polynomial coefficients up a join tree

Expand the formula into signed monomials and collect equal powers. On an equality edge, a child key can use the parent field because every surviving pair agrees there. The edge still determines which rows survive.

Group terms by the factors outside each child subtree. For example, if x belongs to the parent and a and b to the child, the child can return the sum of a plus b as one coefficient of x. If individual monomials need fewer slots, send those instead. Every vector also counts matching choices, even when all values cancel.

Aggregate vectors by child key. Equality looks up one bucket. Inequality uses a sorted prefix or suffix with the appropriate endpoint. Exclusion subtracts the equal bucket from the total. An unrestricted child supplies one constant vector.

Fixing a parent row makes its child choices independent. Distributivity therefore allows multiplying their contributions while preserving correlations among fields of each row. Adding these results by root label retains physical duplicates.

For R input rows and T expanded terms plus one, expected work under the schema limits is O(RT + R log R) with ordinary dictionary operations. Storage is O(RT). This counts arithmetic operations. Large integers, many distinct thresholds and wide vectors can make planning and row copying expensive.
