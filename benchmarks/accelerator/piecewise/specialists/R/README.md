# Printer reserve from two meter readings

This specialist assumes daily bundle volume grows by one and the closing invoice applies exactly once to a nonempty run. The supplied slope b equals twice the initial volume minus one. After x days the meter reads `x(x+b)/2` bundles.

Each threshold uses an offset c equal to minus twice the target. The first day at or above that target satisfies `(2x+b)² >= b²−4c`. Since b is positive, the first qualifying day has `2x+b` strictly greater than the integer square root of `b²−4c−1`. Subtracting one before taking the root includes exact hits. Both cutoffs lie between zero and n and can coincide.

The solver prices all bundles at the heavy rate and adjusts two prefixes. It adds the signed invoice last. Checks compare the original loop with small totals and use bisection and arithmetic series for large runs through a quadrillion days.
