package main

import (
	"math/big"
	"math/bits"
)

// lastHandG returns floor(sqrt(limit)) for the positive tray limits.
// With b <= sqrt(limit) < 2*b, write t = sqrt(limit)/b. The ratio
// 11*(t+2/t)/32 is within 1/32 of 1 on [1,2]. Round this estimate
// of the width to the nearest integer using only shifts and products.
func lastHandG(limit int64) int64 {
	shift := (bits.Len64(uint64(limit)) - 1) / 2
	b := int64(1) << shift
	w := (11*(limit+2*b*b) + 16*b) >> (shift + 5)

	// Each update floors the real Newton average, so it cannot undershoot
	// the integer root. Check the final square to include exact fits.
	w = (w + limit/w) >> 1
	if w*w > limit {
		w = (w + limit/w) >> 1
		for w*w > limit {
			w--
		}
	}
	return w
}

func expertG(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}
	first := p["side"]
	stop := first + n
	// The generated limit is at least first^2 and strictly below stop^2.
	// The first conveyor tray follows the last square that fits the bench.
	cut := lastHandG(p["limit"]) + 1

	// Subtract square prefixes for the hand trays. Remaining row counts
	// form an arithmetic progression from cut through stop-1.
	// stop <= 1,000,010, so the undivided cubic is below 2.01e18,
	// root calculations stay below 2e13 and the total below 1.68e18.
	fruit := (cut*(cut-1)*(2*cut-1) - first*(first-1)*(2*first-1)) / 6
	trays := stop - cut
	rows := trays * (cut + stop - 1) / 2
	return big.NewInt(fruit*p["hand"] + trays*p["setup"] + rows*p["feed"])
}
