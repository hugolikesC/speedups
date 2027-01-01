package main

import "math/big"

// In each period the box arrives at minute 0, 1 or 2. Pickup occurs by
// minute 6, before the next period starts. Count complete periods, then
// intersect the remaining minutes with the occupied interval.
func expertBP(p map[string]int64) *big.Int {
	n := p["n"]
	period, arrival := p["period"], p["arrival"]
	first := period - arrival
	if n <= first {
		return new(big.Int)
	}
	delay := arrival - p["pickup"]
	full := n / period
	tail := min(delay, max(0, n-full*period-first))

	// Twice the fee for a stretch is its duration times the sum of the
	// first and last rates. Their sum is at most 2*8 + 3*3 = 25, so even
	// 1,000,000 occupied minutes give at most 25,000,000 in int64.
	twiceBase, extra := 2*p["base"], p["extra"]
	twice := full * delay * (twiceBase + (delay-1)*extra)
	twice += tail * (twiceBase + (tail-1)*extra)
	return big.NewInt(twice / 2)
}
