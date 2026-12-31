# Summing only the active branches

Addends can split at different indices. A product needs a span where its factors agree on their branch choices. Starting at the first unprocessed index, visit only selected branches and shorten the span at each relevant boundary. Skip remaining factors after a zero. Evaluate isolated indices directly.

Normalize inequalities to a positive leading coefficient and an inclusive test. Completing the square gives an integer interval whose endpoints follow from the integer square root of the discriminant. Equality also requires a perfect square and exact divisibility. Linear and constant tests use simpler rules.

On each span, at most d + 1 samples determine a polynomial of degree d. Its forward differences multiply binomial coefficients to give the exact sum. Short spans use direct addition.

With T nodes, C conditions and fixed depth, at most 4C + 1 spans suffice. The arithmetic cost is O((C + 1)(T(d + 1) + d²)). Many distinct boundaries inside products can force repeated tree walks.
