package main

import "math/big"

// solveBU totals the generated retaining wall delivery charges in cents.
func solveBU(n int64, e []any) *big.Int {
	dispatch := num(e, 1, 1)
	perBay := num(e, 1, 2, 1)
	// Trips cover 1 through n bays. Even at 200000 panels and 22 cents
	// per bay the haul stays below 441 billion cents, well within int64.
	total := n*dispatch + n*(n+1)/2*perBay

	// Completing the square gives an inclusive interval around an integer
	// station inside the wall. Clip each side independently at the ends.
	station := -num(e, 2, 1, 3) / 2
	reach := root(station*station - num(e, 2, 1, 4))
	covered := 1 + min(station, reach) + min(n-1-station, reach)
	total += covered * num(e, 2, 1, 5)

	crossing := -num(e, 2, 2, 4)
	total += (n - crossing) * num(e, 2, 2, 5)
	return big.NewInt(total)
}
