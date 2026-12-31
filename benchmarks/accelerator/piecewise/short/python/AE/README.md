# Sum short schedules with successive differences

For a quadratic with coefficients a, b and c, the value at zero is c. The first difference starts at a+b and increases by 2a each step. Two integer accumulators generate up to sixteen values. Comparing each with zero preserves exact ties. When the initial sign and both differences guarantee movement away from zero, one comparison suffices.

Constant rates need only a count of matching indices. Additive terms can be totaled separately. Products consume aligned streams, so the interpreter visits each subtree once. A uniform selection skips its unused branch. Mixed selections may compute both branches across the full range.

Inputs must already be valid. Iterator construction and temporary selection flags can outweigh the savings on tiny trees.
