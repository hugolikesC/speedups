package main

import "math/big"

// Each cycle bills ages 0 through delay-1. Count billed slots and sum
// their ages between two cuts measured from the initial delivery.
func expertBQ(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}

	cycle, drop := p["cycle"], p["drop"]
	delay := drop - p["pickup"]
	start := drop - cycle
	stop := start + n
	turns := stop / cycle

	// Subtract the initial prefix and add the final one. A prefix of
	// length t (clipped at pickup) contributes t*(t-1)/2 to the age sum.
	a := min(start, delay)
	b := min(stop-turns*cycle, delay)
	full := turns * delay
	delta := b - a
	slots := full + delta
	twiceAge := full*(delay-1) + delta*(a+b-1)

	// full <= stop <= 1,000,009 and a,b,delay <= 8. The products above
	// are below 8 million in magnitude. At most 37 cents per slot are due.
	return big.NewInt(slots*p["base"] + (twiceAge/2)*p["extra"])
}
