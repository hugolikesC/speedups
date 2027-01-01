package main

import "math/big"

// Seats trail arrivals by 30 sixtieths. For a counter a, someone stands
// exactly when a%60 < 30, or equivalently when q = floor(a/30) is even.
// On those minutes q is twice the number of people waiting.
func expertBU(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}
	counter := p["arrivals"]
	if n == 1 {
		if counter%60 < 30 {
			return big.NewInt(counter / 60)
		}
		return new(big.Int)
	}
	rate := p["rate"]

	// Reduce rate/30 to jump/gap. Advancing gap minutes adds exactly
	// jump to q, so at most 30 starting positions need inspection.
	jump, gap := rate, int64(30)
	if jump%2 == 0 {
		jump, gap = jump/2, gap/2
	}
	if jump%3 == 0 {
		jump, gap = jump/3, gap/3
	}
	if jump%5 == 0 {
		jump, gap = jump/5, gap/5
	}
	// Rise is the increase in whole passengers between crowded visits.
	flips := jump&1 != 0
	rise := jump
	if !flips {
		rise = jump / 2
	}
	rounds, extra := n/gap, n%gap
	var doubled int64
	for i, stop := int64(0), min(n, gap); i < stop; i++ {
		q := counter / 30
		counter += rate
		count := rounds
		if i < extra {
			count++
		}
		if flips {
			// Parity alternates. Skip an odd start, then keep every other visit.
			skip := q & 1
			count = (count + 1 - skip) / 2
			q += skip * jump
		} else if q%2 != 0 {
			continue
		}
		// Selected q values increase by 2*rise. With arrivals <= 3659,
		// rate <= 516 and n <= 1e6, each q is below 18 million and
		// the doubled sum is below 18 trillion, safely within int64.
		doubled += count * (q + (count-1)*rise)
	}
	return big.NewInt(doubled / 2)
}
