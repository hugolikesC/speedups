package main

import "math/big"

// Each signature contributes two sides. Each started bundle adds one wrap.
// With n <= 1e6 there are fewer than 7.1e6 signatures and 356000 bundles
// per run, so even at thickness 2 and wrap 460 the total is below 2e14.
// The reduced sums never increase n and their slopes are at most 40,
// keeping the undivided quadratic products below 5e13.
func expertAY(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}
	first, a, m := p["first"], p["gain"], p["size"]
	sides := n * p["thick"] * (2*first + (n-1)*a)

	// Sum 1 + floor((a*i + b)/m) with 0 <= a < m. Strip common
	// bundles, then count the extra bundles from the last run backwards.
	b := first - 1
	var bundles int64
	for {
		bundles += n * (1 + b/m)
		last := (n-1)*a + b%m
		if last < m {
			break
		}

		// For last = h*m + r, extra level h-j occurs in exactly
		// 1 + floor((r + j*m)/a) runs for 0 <= j < h. Extract the
		// whole part of the new slope, leaving a smaller divisor.
		n, b = last/m, last%m
		if a == 1 {
			bundles += n * (2*(b+1) + (n-1)*m) / 2
			break
		}
		bundles += n * (n - 1) * (m / a) / 2
		a, m = m%a, a
	}
	return big.NewInt(sides + p["wrap"]*bundles)
}
