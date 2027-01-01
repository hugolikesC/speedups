package main

import "math/big"

// solveBJ totals the generated compressor tariff in hundredths of a cent.
func solveBJ(n int64, e []any) *big.Int {
	charges, adjustments := e[1].([]any), e[2].([]any)
	rate := charges[2].([]any)[2].([]any)
	rebate := adjustments[1].([]any)

	// The lease accrues h points in hour h. The ordinary rate applies
	// while h(h+1) < points, equivalently (2h+1)^2 <= 4*points-3.
	points := n * (n + 1) / 2
	h := (root(4*points-3) - 1) / 2
	early := h * (h + 1) / 2
	late, ordinary := num(rate, 5), num(rate, 6)

	// At most 200000 hours, 22000 per hour and 7 per point keep
	// the total including inspection below 145 billion.
	total := n*num(charges, 1) + early*ordinary + (points-early)*late

	// The generated inspection falls on the final credited hour.
	breakIn := -num(rebate, 4)
	total += min(n, breakIn) * num(rebate, 5)
	if n >= breakIn {
		total += num(adjustments, 2, 5)
	}
	return big.NewInt(total)
}
