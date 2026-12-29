# Finding distant repeats in two stages

This assumes pure, total callbacks and homogeneous primitive keys at each stage.

For each stage of a longer batch, let s be the integer square root of
the length. Take the first and last s keys and sample the interior at
intervals of s. These positions include a pair at every separation d.
The first sampled position j at or beyond d has j minus d inside the
prefix. A repeating cycle must leave a match.

The algorithm verifies a proposed cycle by comparing the overlapping
slices. It groups other matches in a dictionary when at least one in
eight occurrences is redundant. Expanding intermediate answers before
raw answers reverses both reductions. Either stage can skip expensive work.

Among 100 unique inputs, suppose the 28 sampled positions yield distinct
intermediates and the other 72 share one different value. Both stages run
in full, with extra sampling and storage.
