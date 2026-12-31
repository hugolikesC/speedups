# Large products with small residuals

Two tests stop one tick apart. A pulse passes through twelve delay positions, growing by a factor of one million at each amplification. At tick 207 the two output registers sum to one despite their 3,887-bit magnitudes. The next tick forms opposing 3,907-bit products and leaves the counter at thirteen. Rounding away the unit difference corrupts the total.

Other cases test inverse shears, a change of coordinates around a quarter turn, signed amplification, a sixteen-channel sum and two dense updates. Skipping a partial period or treating nearly cancelling rows as identical can change the answer. The checks compare analytical results with direct stepping and matrix composition.
