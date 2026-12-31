# Multiplying conditional rates over short runs

Each expression receives the original indices where its value matters.
Arithmetic combines those values with built-in operators through map.
Zero ticks return zero immediately. One tick needs only the constant
term of each predicate.

When two factors share a predicate, the solver multiplies matching
branches and tests each index once. Complementary comparisons swap
the second pair of branches. For different predicates with integer
outcomes, one loop selects both rates. A zero fallback on the first
factor can skip the second test.

The solver assumes valid immutable trees and at most sixteen ticks.
Mixed branches still allocate short lists to preserve index order.
For longer runs, testing every index could outweigh the setup cost
of locating roots.
