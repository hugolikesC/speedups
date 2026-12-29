# Finding distant repeats with a sparse sample

Each stage samples long sequences at multiples of a stride s and includes the first and last s keys. The stride grows with the square root of length. Round any gap p up to a multiple of s and cap it at the last index. That sampled position has a partner p places earlier in the sampled prefix. Every exact period therefore produces a match.

Distinct samples skip grouping. A candidate cycle must match throughout before its answers can repeat. Otherwise an ordered dictionary groups equal keys to save callback work. Bulk updates fill values, and lookups restore positions in reverse stage order. If all prepared values agree, one answer fills the output. Auxiliary storage is linear.

Sampling can miss heavy reuse. At length 4096, assign distinct intermediates to sampled positions and one common value elsewhere. The final function runs at every position. Tiny requests use direct mapping.
