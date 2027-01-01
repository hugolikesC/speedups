package main

import "math/big"

// A fee applies while q(x) = x*(a*x+b) is strictly below the initial gap.
// The generator gives 1 <= a <= 12 and 181 <= b <= 2441, so paid weeks
// form a prefix. For at most a million weeks both q and the order minimum
// stay below 13 trillion. Even billing every box would cover fewer than
// 1.51 trillion boxes and cost less than 69 trillion cents, within int64.
func expertV(p map[string]int64) *big.Int {
	paid := p["n"]
	if paid == 0 {
		return big.NewInt(0)
	}
	boxes, price := p["boxes"], p["price"]
	gap := p["minimum"] - boxes*price
	if gap <= 0 {
		return big.NewInt(0)
	}
	extra, rise := p["extra"], p["rise"]
	a := extra * rise
	b := boxes*rise + extra*price - p["step"]

	// Test the last remaining week. For a free week x, every predecessor
	// back to x-d is also free if d*(2*a*x+b) <= surplus, since
	// q(x-d) = q(x) - d*(2*a*x+b) + a*d*d. Discard that entire suffix,
	// including x itself even when the order exactly meets the minimum.
	// For the first free week k, surplus >= q(x)-q(k) >= (x-k)*(2*a*x+b)/2.
	// Each step therefore removes at least half the remaining free weeks.
	for {
		x := paid - 1
		ax := a * x
		surplus := x*(ax+b) - gap
		if surplus < 0 {
			break
		}
		paid = x - surplus/(2*ax+b)
	}

	units := boxes*paid + extra*(paid*(paid-1)/2)
	return big.NewInt(paid*p["fee"] + units*p["handling"])
}
