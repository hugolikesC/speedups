# Summing short runs from the first two decisions

At position zero a quadratic guard depends only on its constant. At one it depends on the sum of all three coefficients. For two positions, arithmetic propagates pairs. When both decisions select the same branch, the evaluator descends once. When they diverge, it evaluates each child only at its selected position.

For longer runs, adding twice the leading coefficient to each successive difference generates every remaining guard value exactly. Each sign selects a child, with zero handled separately for ties. Arithmetic iterators feed the final sum.

Inputs must be valid trees with at most sixteen positions. Mixed decisions can still evaluate both children across a full run. The temporary lists and arithmetic grow with run length.
