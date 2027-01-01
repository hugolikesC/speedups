package main

import "math/big"

// For n > 0, capacity is the floor of the area at day (n-1)/2.
// Area increases strictly and is integral on each billed day. The last
// n/2 days therefore use the scrubber, with any middle day washed by hand.
func expertAA(p map[string]int64) *big.Int {
	n, r, c := p["n"], p["rows"], p["cols"]
	m := n / 2
	span := r + c

	// Sum (r+x)(c+x) for the first m days. Pair day x with day x+n-m.
	// Shifting by d adds d*(span+2*x+d) panels to its partner.
	hand := m*r*c + m*(m-1)*(3*span+2*m-1)/6
	scrub := hand + m*(n-m)*(span+n-1)
	if n%2 != 0 {
		hand += (r + m) * (c + m)
	}

	// With m <= 500000 and span <= 54, the numerator before division and
	// the adjustment for the later days are each less than 2.51e17.
	// Each group has at most 500000 days. The hand and scrub areas are
	// at most 500030^2 and 1000030^2 per day. Rates of at most 22 and 8
	// plus hire of at most 7500 keep the entire bill below 6.76e18.
	return big.NewInt(hand*p["hand"] + scrub*p["scrub"] + m*p["hire"])
}
