package main

import "math/big"

// solveAA totals fleet charges for the generated plans of 8 to 200000 trips.
func solveAA(n int64, e []any) *big.Int {
	dispatch := num(e, 1)
	usage := e[2].([]any)
	p, target := num(usage, 3), -num(usage, 4)
	reduced := num(usage, 5, 1)
	regular := num(usage, 6, 1, 1)
	rebate := num(usage, 6, 2, 5)

	// Mileage after j trips is j*(j+p). The trip crossing the target
	// still pays the regular rate and earns the only rebate.
	k := 1 + (root(p*p+4*(target-1))-p)/2

	// p <= 23 and 1 <= target <= n*(n+p), so the numerator is
	// nonnegative, k <= n and the gross charge is below 3e12 cents.
	base := n * (dispatch + reduced*(n+p))
	return big.NewInt(base + (regular-reduced)*k*(k+p) - rebate)
}
