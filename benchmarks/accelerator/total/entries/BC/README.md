# Gather answers from a sample of keys

Up to eight items run directly. Larger jobs sample both ends and
spaced interior positions at each stage. Distinct samples lead to direct
evaluation. A constant batch needs only one answer. When a few keys
dominate, the algorithm computes their answers and tries one dictionary
lookup per position. More diverse samples with repeats prompt a full
key collection first.

An uncovered key stops the gather. Only missing keys get computed before
retrying. A newly discovered input can share an expensive final result
with a sampled input. The retry matches their prepared values to reuse it.
This requires pure, total callbacks because representatives can run out
of order.

Storage and expected dictionary probes are linear. For cheap callbacks,
sampling and storing intermediate values can dominate. In the adverse
test, the sample is distinct while 67 unsampled positions share one key.
Its final calculation runs 67 times.
