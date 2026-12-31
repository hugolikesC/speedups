# Large products that cancel in counter updates

The expected tuples come from the following identities. The checker independently composes homogeneous matrices, compares short prefixes with literal simultaneous updates and checks every product and partial sum against the 4096-bit budget. In each case it finds a dot product with a term of magnitude at least 2⁶⁴ whose sum fits signed 64 bits.

- **upper** advances two counters by 9224. Their difference stays one, so the reading is one. Starting at the remainder of the signed maximum modulo 9224 makes the first counter finish exactly at that maximum.
- **reflected** negates and swaps the counters before adding opposite offsets. Each pair of ticks moves them by −20000 and 20000. The odd final tick reaches both signed endpoints. The preceding sum is one, giving a reading of −3.
- **quadratic** adds a rate rising by two to two totals, deducting two from the second increment. Their difference always exceeds the rate by one. The final accumulator therefore gains one per tick.
- **tower** uses Pascal's identity. Level k equals 1000000ᵏ times the binomial coefficient choosing k from the tick count. Level fourteen and its companion sum to −1, giving a reading of −9.
- **reset** stops just before the fourth step restores the initial counters. The third step receives 3b+1 and 2b. Its first and last readings reduce to 1 and 15.
- **balanced** adds the same multiple of the difference between two half sums to all six fields. Equal half sizes preserve the difference of six million, giving linear growth.
- **shear** adds and removes one million times the second field. Each complete period then adds the old first field to the second and increments the first. The last two steps cancel, leaving an arithmetic series.
- **reversible** applies seven shears, a reflection and the inverse shears. Two periods restore every state. The requested duration is divisible by thirty. Here the large cancellation occurs when squaring the period matrix.
