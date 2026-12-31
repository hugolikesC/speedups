# Updating a polynomial only where a test changes

Completing the square turns a quadratic comparison into a bound on a squared integer. For an open interior, subtract one from the discriminant before taking the integer square root. Equality also requires exact division. The solver schedules at most four changes per test and evaluates the initial choices at zero.

Each change updates the polynomial along its path toward the root. An inactive branch remembers its new value for later use. Changes at the same position finish together.

When P changes to Q at index t, add the sum of P(x) minus Q(x) for 0 ≤ x < t. Add the final polynomial’s sum over the whole domain. These corrections telescope to the requested total. All nine power sums share denominator 2520, so one final division suffices.

With N nodes, E changes, height H and degree d, work is O((N + EH)(d+1)² + E log(E+1)) arithmetic operations. Deep overlapping tests can repeat updates. Short inputs may favor a loop.
