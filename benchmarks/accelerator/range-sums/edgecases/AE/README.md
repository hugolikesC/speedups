# Reading large range stops exactly

Four expressions reach the largest permitted constant offset. One spells it directly. Another assembles it from literals and a parameter interleaved with three contributions from the same index. A third places it inside an empty outer loop. The fourth distinguishes the ceiling from its immediate predecessor. Values at and just above 2³² also test readers that narrow offsets.

The remaining examples exercise embedded keyword fragments, overlapping names, zero factors, signed parameters and nested subtraction. The five-loop case asks for repeated coefficients in a different order from the index declarations. Every expected tree retains its operations even when the total would be zero.

The checker walks Python syntax, collects stop terms by column and compares every node and type without iterating any source range.
