package main

import "math/big"

// solveCR prices the generated exhibition stands, including one proof.
func solveCR(n int64, e []any) *big.Int {
	area := e[1].([]any)[1].([]any)
	rate := e[1].([]any)[2].([]any)
	frame := e[2].([]any)[1].([]any)
	initial := num(area, 1, 1) * num(area, 2, 1)
	wall := -num(rate, 4)
	both, one := num(rate, 5), num(rate, 6)
	b, c := num(frame, 3), num(frame, 4)

	// The initial area is at most 228 tiles and the limit is at least 300.
	// The positive root is inclusive for standard frames, so count index zero too.
	standard := min(n, (root(b*b-4*c)-b)/2+1)
	frames := standard*num(frame, 6) + (n-standard)*num(frame, 5)

	// Sum x² + b*x + initial over each prefix, scaled by six.
	// For n <= 200000 and rates <= 18, even the scaled cost is below 3e17.
	p, q := 6*initial, 3*b-1
	allTiles := n * (p + (n-1)*(q+2*n))
	wallTiles := wall * (p + (wall-1)*(q+2*wall))
	printed := (both*allTiles - (both-one)*wallTiles) / 6
	return big.NewInt(printed + frames + num(e, 2, 2, 5))
}
