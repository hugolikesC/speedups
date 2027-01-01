package main

import "math/big"

// solveCJ totals the signed fruit adjustments for a generated packhouse run.
func solveCJ(n int64, e []any) *big.Int {
	product := e[1].([]any)
	trays, correction := product[1].([]any), product[2].([]any)
	b, c := num(trays, 3), num(trays, 4)
	deep, regular := num(trays, 5), num(trays, 6)
	change := -num(correction, 4)
	early, late := num(correction, 5), num(correction, 6)

	// The discriminant is (last-first)^2. Both terms fit below 4*n^2
	// with n <= 200000, and each crate has at most seven trays.
	gap := root(b*b - 4*c)
	first := (-b - gap) / 2
	extra := deep - regular

	// For n >= 8, the rounded change is at least 0.42n - 0.5 > first
	// and at most 0.58n + 0.5 < last + 1. The early prefix ends in the deep run.
	earlyTrays := change*deep - first*extra
	allTrays := n*regular + (gap+1)*extra

	// Each of the two distinct endpoint crates contributes one sample.
	return big.NewInt(early*earlyTrays + late*(allTrays-earlyTrays) - 2*num(e, 2, 5))
}
