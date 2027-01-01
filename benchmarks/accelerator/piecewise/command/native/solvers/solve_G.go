package main

import "math/big"

// solveG totals the kiln allowance in watt-hours for 8 to 200000 batches.
func solveG(n int64, e []any) *big.Int {
	// Full loads satisfy (2*x - span)^2 <= span^2 - threshold.
	// The inclusive interval has equal margins at the two ends.
	span := n - 1
	radius := root(span*span + num(e, 2, 1, 4))
	first := (span - radius + 1) / 2
	fullCount := n - 2*first

	// Intersect the full loads with the original rate's prefix [0, change).
	change := -num(e, 2, 2, 4)
	early := min(fullCount, max(0, change-first))
	light := num(e, 2, 1, 6)
	extra := num(e, 2, 1, 5) - light
	allShelves := n*light + fullCount*extra
	earlyShelves := change*light + early*extra

	// The squared span is below 4e10 and the total is bounded by
	// 200000 * (29500 + 11 * 1450) watt-hours. Both fit in int64.
	heating := num(e, 1, 5) + span*num(e, 1, 6)
	original := num(e, 2, 2, 5)
	replacement := num(e, 2, 2, 6)
	return big.NewInt(heating + allShelves*replacement + earlyShelves*(original-replacement))
}
