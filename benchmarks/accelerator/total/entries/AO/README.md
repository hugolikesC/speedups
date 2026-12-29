# Sparse samples and exact dictionary lookups

Short requests use nested maps, with one calculation for a constant input. Larger requests sample adjacent pairs at square-root intervals. The second stage samples actual prepared values from both ends and keeps them in order around a lazy middle. If a sample has no repeats, that stage skips the full index.

When a few keys dominate the sample, the algorithm calculates their answers and tries to assemble every position with itemgetter. A missing key triggers a complete inventory. Only unseen keys need calculation. Other samples with repeats lead directly to an inventory, which can still favor mapping when nearly all keys differ.

Work and storage are linear under ordinary hashing. With unique inputs, distinct codes at both ends can hide a single repeated code throughout the middle. The sampling then adds overhead and saves no calls.
