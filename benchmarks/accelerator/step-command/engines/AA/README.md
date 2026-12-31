# Sparse products for repeated affine schedules

Append a constant one to the state. Each update becomes a matrix whose last row preserves that coordinate. Multiplying each new step on the left builds a period in execution order. Binary squaring supplies the required powers. Each set bit advances the state, then the remaining schedule prefix runs once.

Row and column masks identify matching nonzero factors. Alternating accumulators keep the operands intact. A completed entry over 4,096 bits stops the calculation. Individual products can cancel before this check. At most 17 products of two bounded values meet in a sum, so temporary magnitudes fit in 8,197 bits.

For up to 32 steps, the engine first tries machine arithmetic. A magnitude bound of 500 billion before each step keeps every partial sum within signed 64 bits. Exceeding that bound triggers a restart with big integers if another step remains.

Dense transformations cost cubic work per square. Masks help less when repeated squaring fills the rows.
