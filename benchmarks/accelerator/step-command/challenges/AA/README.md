# Signed counter controls

Every update reads the entire old state. A tick counts one step, including a partial period.

- **quarterturn** rotates two counters with a translation. The first two states are (9, 2) and (0, 6). The third is (−4, −3).
- **undo** pairs inverse updates. A reset flips the second field and clears the third before one more update.
- **upper** adds 32,768 per pair. Starting at 32,767 fills the low 15 bits of the largest signed 64-bit value.
- **lower** divides that same endpoint by 18,447. Start at the remainder, add 18,447 once per pair, then negate and subtract one.
- **unitdrift** adds 500,000 and −499,999 alternately. Each pair leaves one unit.
- **mirror** applies an involution twice and adds a common displacement. A final reflection preserves the displacement while cancelling large products.
- **cascade** negates the identity plus a shift. The sixteenth shift vanishes, so the signed binomial expansion ends at degree 15.
- **phases** removes the alternating sign to expose increments from 1 through 16. They total 136. The balance also collects the preceding triangular sums, totalling 680 per period before adding its starting counter sixteen times.

The checker independently powers complete periods and verifies short prefixes literally. It bounds product magnitudes before every matrix multiplication.
