package main

import "math/big"

// solveAN sums the generated LED cues for 8 <= n <= 200000.
func solveAN(n int64, e []any) *big.Int {
	// The negated linear coefficient gives the sum of the starting sides.
	b := -num(e, 2, 3)
	extra := b - 2*n
	dimRows := n - num(e, 1, 2, 4)
	dim, bright := num(e, 1, 2, 5), num(e, 1, 2, 6)

	// Six times the tile sum for heights 1 through h is h(h+1)(2h+1+3*extra).
	// Even at 90 watts and extra = 10 the scaled products stay below 1.45e18.
	offset := 1 + 3*extra
	allTiles := n * (n + 1) * (2*n + offset)
	dimTiles := dimRows * (dimRows + 1) * (2*dimRows + offset)
	light := (bright*allTiles - (bright-dim)*dimTiles) / 6

	// b-2x stays positive. The second controller runs only while this
	// quantity strictly exceeds the square root of the discriminant.
	r := root(b*b - 4*num(e, 2, 4))
	dualCount := (b - r + 1) / 2
	// Both controllers draw the same power when active.
	return big.NewInt(light + (n+dualCount)*num(e, 2, 6))
}
