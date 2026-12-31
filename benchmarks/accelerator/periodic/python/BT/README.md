# Jumping through reset and copy schedules

Short runs apply rows to the previous tuple. For long runs, substitution
starts at the final step of a period and works backward. A reset carries
a constant. A copy reuses its source expression. A scaled copy adds just
a multiplier and offset. Only mixed rows need coefficient lists, and a
later reset can make earlier rows unnecessary.

With at most one dependency per output, each path reaches a constant or
a cycle within the state dimension. One cycle is a scalar affine map.
A geometric sum repeats it exactly.

For mixed updates, a bounded probe takes consecutive differences.
Each positive order evolves under the same linear map. A zero vector
stays zero, allowing exact binomial extrapolation. Repeated increments
permit skipping whole cycles with their accumulated drift.

Otherwise binary squaring advances the remaining periods. A final prefix
runs in order. With dimension d, period length p and q complete periods,
dense work costs O(d³(p + log(q+1))) integer operations and O(d²) scratch
space. Dense composition and probing can cost more than a short simulation.
