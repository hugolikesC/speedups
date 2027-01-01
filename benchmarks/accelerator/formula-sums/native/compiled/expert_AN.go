package main

import "math/big"

// expertAN charges for the arithmetic series of seedlings, then deducts
// one rebate per full flat. The first order has at most one flat. Thus
// each threshold k*cells reached by the last order contributes exactly
// 1 + (last - k*cells)/step orders, using nonnegative integer division.
func expertAN(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}
	first, cells, unit := p["first"], p["cells"], p["unit"]
	if n == 1 {
		price := first * unit
		if first == cells {
			price -= p["rebate"]
		}
		return big.NewInt(price)
	}

	// n <= 10^6, first <= 128, step <= 11. Fewer than 6*10^12
	// seedlings cost at most 95 cents each and save at most 10 each.
	step := p["step"]
	last := first + (n-1)*step
	gross := n * (first + last) / 2 * unit
	if last < cells {
		return big.NewInt(gross)
	}

	var flats int64
	for last >= cells {
		if last < 2*cells {
			flats += 1 + (last-cells)/step
			break
		}
		// Read the thresholds backwards. There are h of them and the
		// numerators above threshold are tail + j*cells for 0 <= j < h.
		h := last / cells
		tail := last - h*cells
		slope := cells / step
		base := tail / step
		// h never exceeds n and slope <= 128, so the product fits int64.
		flats += h*(1+base) + h*(h-1)/2*slope

		// Only the remainders still need summing. The divisor decreases
		// each round. A zero next step leaves last below the new divisor.
		next := cells - slope*step
		last = tail - base*step + (h-1)*next
		cells, step = step, next
	}
	return big.NewInt(gross - flats*p["rebate"])
}
