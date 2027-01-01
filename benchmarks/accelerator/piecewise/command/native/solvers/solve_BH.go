package main

import "math/big"

func solveBH(n int64, e []any) *big.Int {
	// Each centre is at least its radius. The outer and foil right edges
	// are at most 76% and 78% of n. No horizontal clipping is needed.
	// The row offset is at most floor(27*n/100), within the outer radius.
	centre := -num(e, 1, 3) / 2
	square := centre * centre
	outer := 2*root(square-num(e, 1, 4)) + 1
	background := num(e, 1, 6)
	rim := num(e, 1, 5, 6)
	total := n*background + outer*(rim-background)

	// The rim includes the core boundary. Reduce the squared limit by
	// one to convert the strict inequality into an inclusive one.
	if core := square - num(e, 1, 5, 4) - 1; core >= 0 {
		total += (2*root(core) + 1) * (num(e, 1, 5, 5) - rim)
	}

	// Foil adds its price independently of the underlying colour.
	spot := -num(e, 2, 3) / 2
	if foil := spot*spot - num(e, 2, 4); foil >= 0 {
		total += (2*root(foil) + 1) * num(e, 2, 5)
	}

	// Squared coordinates fit in int64 for n <= 200000. Even with foil,
	// the generated prices cannot exceed 32 cents per tile.
	return big.NewInt(total)
}
