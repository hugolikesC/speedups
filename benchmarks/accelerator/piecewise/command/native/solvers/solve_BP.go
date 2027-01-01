package main

import "math/big"

func solveBP(n int64, e []any) *big.Int {
	// The generator fills 3 to 110000 waves. Any residue fits in the
	// next wave, so orders are positive and below 37 billion.
	g, slope := -num(e, 1, 2), -num(e, 1, 3)
	orders := num(e, 1, 4)
	first := slope + g

	// Capacity through j waves is j*(slope + g*j). Subtract one to
	// exclude exact ties. The numerator is nonnegative, so division floors.
	k := min(n, (root(slope*slope+4*g*(orders-1))-slope)/(2*g))
	waves := min(n, k+1)
	spaces := waves * (slope + g*waves)
	total := waves*num(e, 1, 5, 1) + spaces*num(e, 1, 5, 2, 1)

	// Sum the backlog after each of the first j waves. For j <= 110000
	// the product before division is below 8e15. Even at 13 cents per
	// waiting parcel per wave the entire invoice stays below 1e17.
	waiting := func(j int64) int64 {
		return j*orders - j*(j+1)*(3*first+2*g*(j-1))/6
	}
	deadline, regular := -num(e, 2, 2, 4), num(e, 2, 2, 6)
	waits := waiting(k)
	total += regular * waits
	if k > deadline {
		late := num(e, 2, 2, 5)
		total += (late - regular) * (waits - waiting(deadline))
	}
	return big.NewInt(total)
}
