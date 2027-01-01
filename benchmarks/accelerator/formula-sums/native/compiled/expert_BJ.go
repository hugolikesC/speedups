package main

import "math/big"

// A slot spans d = 2 or 3 gains. With a = floor(room/gain), the local
// count in week x is floor((a+x)/d). Sum the arithmetic progression,
// subtract its remainders, then divide once. Requests lead by half a
// slot, so a hire is due when the leftover room minutes reach half a slot.
func expertBJ(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}
	gain := p["gain"]
	halves := 2 * p["room"] / gain
	a := halves / 2
	sum := n * (2*a + n - 1) / 2

	var local, hires int64
	if p["slot"] == 2*gain {
		// The odd terms have remainder one and require a hire.
		hires = (n + a%2) / 2
		local = (sum - hires) / 2
	} else {
		// Count residue 2 by counting wraps in n successive increments.
		// Shifting the start by one gives the count for residue 1.
		twos := (n + a%3) / 3
		ones := (n + (a+1)%3) / 3
		local = (sum - ones - 2*twos) / 3
		// At residue 1, a further half gain reaches the 1.5-gain threshold.
		hires = twos + (halves%2)*ones
	}

	// room < 13 slots gives a <= 38. At n <= 10^6 the undivided
	// progression product is below 1.01e12. With at most 2.53e11 local
	// slots at 3500 cents and 10^6 hires at 5000, cost stays below 9e14.
	return big.NewInt(local*p["rate"] + hires*p["hire"])
}
