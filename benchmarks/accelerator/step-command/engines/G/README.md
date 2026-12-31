# Exact counters under a repeating schedule

Appending a constant one makes each affine step a matrix. Multiplying each new step on the left preserves schedule order and simultaneous reads. For two or more complete periods the engine squares the period matrix, applying selected powers to the state from low to high bits. It skips unused higher powers and finishes with the remaining literal steps. If fewer than two periods fit, at most 31 literal steps suffice.

Row masks skip zero terms. Dense rows use consecutive word operations. Before multiplication, the engine sums products of matching column and row magnitude bounds. If that sum fits a signed word, every partial sum fits. Otherwise arithmetic switches to arbitrary precision. Resets can restore word arithmetic.

Completed entries above 4,096 bits cause a decline. Cancellation is allowed within a dot product. At most 17 products of two 4,096-bit values require at most 8,197 bits of temporary precision.

Dense multiplication takes cubic work in dimension. The number of squarings grows logarithmically with the period count.
