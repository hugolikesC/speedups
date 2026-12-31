# One vector per join key

The planner replaces equal join fields with their common ancestor,
expands the expression and collects like terms. For each child it
groups terms with identical factors outside that subtree. For example,
`x*a + x*b - 2*y*a - 2*y*b` needs one child sum of `a+b` when
`x,y` belong to the parent. Proportional expressions share a vector entry.
The first entry counts matches, including choices unused by a term.

Equality uses a dictionary. For `!=` the solver subtracts equal keys from
the total. Ordered comparisons sort the side with fewer distinct keys,
then accumulate prefixes or suffixes with the specified tie rule.
Unconditional choices fold into coefficients.

Given a parent row, sibling selections are independent. Multiplying
their sums accounts for every combination. Local factors stay together
on each row. A repetitive sample can trigger exact grouping by all
observable fields. Multiplicity scales every entry. The root adds vectors
by label, retaining zero totals with positive counts.

Let N count rows, T distributed terms before cancellation and E expression
nodes plus edges. Let D bound factors per term including child entries,
with a minimum of one. Expected work is
`O(ETD log(2TD) + N log(2N) + NTD)`. Storage is `O(ETD + NT)`.
These bounds assume ordinary hashing and unit-cost arithmetic.
Large integers and wide vectors increase costs. Planning can dominate
tiny inputs. Misleading samples can waste a counting pass.
