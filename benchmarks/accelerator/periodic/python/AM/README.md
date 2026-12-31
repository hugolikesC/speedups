# Exact jumps from whole-period differences

Short runs apply simultaneous updates directly. One field uses the geometric sum of the composed scalar update. Longer runs in dimension d probe at most max(6, d + 1) complete periods. Fixed points, two-cycles and constant drift need at most two probes.

A complete period maps x to Ax + b. Subtracting consecutive states cancels b, so every positive-order difference evolves by A. An exactly zero difference vector therefore stays zero. With m periods left, the current backward difference of order k contributes its value times the binomial coefficient choosing k from m + k − 1. Repeated increments instead certify a repeating sequence of changes. The same difference test works on equally spaced samples at the requested phase.

If probes fail, compose the p steps in order and square the transform for the remaining periods. Apply leftover steps individually. Dense worst-case work is O((p + log(ticks + 1)) d³) integer operations with O(d²) auxiliary storage. Unsuccessful probes add cost, and wide integers make multiplication more expensive.
