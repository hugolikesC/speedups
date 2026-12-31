# Summing costs between quadratic boundaries

The solver totals independent summands separately. Inside products it represents each active branch by a tuple of polynomial coefficients. Only a change of branch requires an interval list. Merging two lists at their combined endpoints preserves both operand values, so ordinary polynomial arithmetic gives the cost on each overlap.

For integer values a strict inequality becomes inclusive by adding one. After normalizing signs, a quadratic is nonpositive exactly when the square of twice its leading coefficient times x plus its linear coefficient is at most the discriminant. An integer square root therefore gives exact inclusive bounds. Equality additionally requires a perfect square and exact division. Each qualifying root gets its own position.

The power sums vanish at zero and their consecutive differences are the corresponding monomials. Subtracting prefix values therefore totals each piece. With N nodes, B interior boundaries and degree d, work is O(N(B+1)(d+1)²) arithmetic operations. Many overlapping conditions and large integer products increase cost. Tiny inputs can favor direct evaluation.
