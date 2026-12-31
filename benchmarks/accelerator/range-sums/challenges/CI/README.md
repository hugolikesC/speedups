# Range bounds that skip intervening axes

A zero slope still marks an index position. Dropping it can attach a later loop to the wrong variable. These cases include crossed dependencies, a last loop reading the first of five positions and a bound combining two separated axes. An unused middle position can multiply the answer. A singleton position can also force an empty range despite a huge intervening loop.

The expected values use gap sums, binomial identities, symmetry and telescoping. Six cases have large constants. The checks shrink those constants together, preserving their offsets, and enumerate only small versions. Each affine summation raises polynomial degree by at most one, so exact interpolation determines the large answers. One extra sample checks the reconstruction.

Moving the final active slope to the nearest preceding position changes all eight small examples.
