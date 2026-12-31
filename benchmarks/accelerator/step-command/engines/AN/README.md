# Advancing a periodic affine schedule

For up to sixteen ticks the engine first tries direct updates in two machine integer buffers. Overflow restarts the calculation from the original inputs. Every step reads a separate old state, including when two fields exchange values.

Adding a constant coordinate of one turns each affine update into matrix multiplication. The engine composes one period in schedule order, applies powers selected by the binary period count, then runs the remaining steps. When a power consists entirely of resets and independent increments with machine-sized displacements, multiplying each displacement by the remaining count finishes all full periods.

Row masks skip zeros. Signed multiply-adds that exceed machine range use arbitrary precision. The engine declines completed entries above 4,096 bits. Partial sums may cancel, so each dot product allows up to seventeen products of two 4,096-bit magnitudes before checking.

Dense matrix products take cubic work in the field count and quadratic storage. Squaring needs at most 49 rounds. Large integers increase arithmetic costs.
