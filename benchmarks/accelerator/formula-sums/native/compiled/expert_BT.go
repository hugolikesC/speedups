package main

import "math/big"

// Each batch covers exactly one cycle of orders. Within every cycle
// the cabinet starts empty, reaches peak at minute delay, then loses
// rate meals per minute. Only ages 0 through active-1 contribute.
func expertBT(p map[string]int64) *big.Int {
	n, cycle, phase := p["n"], p["cycle"], p["phase"]
	delay := cycle - phase
	if n <= delay {
		return new(big.Int)
	}

	rate := p["rate"]
	peak := rate*phase - p["booked"]
	active := 1 + (peak-1)/rate
	cycles := n / cycle
	tail := min(active, max(0, n-cycles*cycle-delay))

	// Subtract the orders arriving over the sum of all active ages.
	// The generator gives 1 <= active <= phase <= 11 and peak <= 76.
	// There are at most 10^6 active minutes, so both products below
	// fit int64 (at most 76*10^6 and 7*10*10^6 respectively).
	whole := cycles * active
	twiceAge := whole*(active-1) + tail*(tail-1)
	return big.NewInt((whole+tail)*peak - rate*twiceAge/2)
}
