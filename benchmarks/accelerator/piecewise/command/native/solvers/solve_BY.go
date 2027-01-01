package main

import "math/big"

// solveBY computes packing payroll for generated runs of 8 to 200000 shifts.
func solveBY(n int64, e []any) *big.Int {
	opening := num(e, 1, 1, 1)
	daily := num(e, 1, 2)
	trend := num(e, 2, 3)
	award := num(e, 2, 6, 5)
	extra := num(e, 2, 5, 2, 2)
	last := n - 1

	// Completing the square bounds (2*x - trend)^2. Both tests pass
	// at the peak. The strict target drops one from its integer bound.
	// Here 1 <= trend <= 200008, so Go division rounds both ends down.
	square := trend * trend
	end := (trend + root(square+4*num(e, 2, 6, 4)-1)) / 2
	// Reflect the untrimmed upper endpoint before clipping either end.
	paid := min(last, end) - max(0, trend-end) + 1

	// Stretch shifts already earn the team award. Only their extra
	// per-worker pay needs a second interval.
	end = (trend + root(square+4*num(e, 2, 4))) / 2
	lo, hi := max(0, trend-end), min(last, end)

	// Use twice each arithmetic sum to defer the exact division.
	// Even with every shift at the highest rate, twice payroll is below 8e14.
	base := n * (2*opening + last) * daily
	bonus := (hi - lo + 1) * (2*opening + lo + hi) * extra
	return big.NewInt(paid*award + (base+bonus)/2)
}
