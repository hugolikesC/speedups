package main

import "math/big"

// expertR sums two arithmetic progressions of lane lengths.
func expertR(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}

	// One-based lane j is sheltered when j*width <= edge + width/2.
	// Both j*width and edge are integers, so rounding width/2 down
	// preserves the test. The edge lies within the slope, so 0 <= k <= n.
	width := p["width"]
	k := (p["edge"] + width/2) / width

	// The first and last sheltered lengths sum to ends. For the
	// exposed lanes the two indices sum to n more, adding n*gain.
	// An empty block contributes zero through its lane count.
	gain := p["gain"]
	ends := 2*p["base"] + (k-1)*gain

	// With n <= 10^6, width <= 6, base <= 650 and gain <= 5,
	// each pair of lengths sums to less than 10,002,000 metres.
	// Rates are at most 8, so both doubled amounts fit below 81*10^12.
	debit := (n - k) * (ends + n*gain) * p["extra"]
	credit := k * ends * p["saving"]
	return big.NewInt((debit - credit) / 2)
}
