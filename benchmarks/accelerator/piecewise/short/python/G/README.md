# Paired quadratic tests for short totals

The evaluator visits each needed expression node once. At a quadratic test, the first change is a plus b and every subsequent change increases by twice a. Advancing this recurrence two positions at a time produces exact comparisons, including at roots. When opposite positions have equal values, the evaluator reflects the first half of the decisions.

Uniform decisions skip one branch. Sums and constant multiples can combine totals directly. Other products need values at matching positions, so their children return a scalar or a short sequence.

This assumes valid trees and at most sixteen positions. Mixed tests can still evaluate both subtrees across the entire range. Temporary lists and integer operations can outweigh the savings on tiny expressions.
