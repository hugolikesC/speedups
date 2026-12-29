# Split blocks when reuse changes

Each stage samples the ends and interior of blocks of up to 2048 homogeneous keys. Fresh samples take the direct path, saving a few endpoint answers for later blocks. Different repetition patterns across the two halves can trigger a split, isolating a repetitive tail after many distinct inputs.

Each dictionary stores final answers. A raw hit skips both functions. An intermediate hit skips the second. For promising blocks, itemgetter can fetch the entire ordered tuple. A missing key triggers grouping and evaluation of distinct misses if reuse warrants it. Only exact matches authorize reuse. Tables grow at most linearly and expire on return.

Sampling can miss every repeat. In a 512-position block, the first and last twelve positions and every sixteenth position starting at index twelve have unique values. A single other value fills the rest. All 512 positions run despite just 56 distinct keys.
