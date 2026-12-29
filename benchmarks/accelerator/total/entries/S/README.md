# Share work across two mapping stages

Different product codes can select the same print template. Even with
unique codes, rendering each template once can save work.

Both callbacks must be pure and total. Each stage takes one exact key
type among integers, strings and bytes. Each pass samples spaced pairs
to detect runs and scattered repeats in larger batches. A dictionary can
group equal keys in encounter order. A constant or repeating sequence
can instead use one verified cycle. The processor expands results to
prepared positions and then to original input positions, including any
partial final cycle.

Distinct data pays for sampling and an intermediate tuple. Sampling can
also miss extensive reuse. In a 576-item batch, give positions zero and
one modulo 17 unique values and all other positions the value -1. With
an identity first stage both samples see only unique keys, so every
position incurs the final call.
