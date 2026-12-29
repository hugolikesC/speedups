# Finding distant cycles with a short prefix

At either stage, let s be the integer square root of the key count n. Check the first s positions and positive multiples of s. For any period p through n minus s, round p up to a multiple of s. Subtracting p from that sampled index yields a matching prefix index. Neighbor and diagonal probes also catch clusters.

After a sampled repeat, the algorithm looks for earlier occurrences of the key three quarters through the sequence. It verifies a proposed period by comparing shifted tuples. A dictionary handles scattered duplicates when grouping removes at least a quarter of the positions. Ordered lookups and tuple repetition restore both stages in reverse.

Cheap distinct operations still pay for sampling and an intermediate tuple. Sampling can miss irregular repeats. One test hides 899 equal keys among 1,024 positions by keeping every sampled value distinct.
