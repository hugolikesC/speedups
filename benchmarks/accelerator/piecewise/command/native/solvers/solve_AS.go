package main

import "math/big"

// solveAS totals the warranty reserve in cents. At most 200000 batches
// of 408 units at 720 cents each fit comfortably in int64.
func solveAS(n int64, e []any) *big.Int {
	ramp := -num(e, 1, 4)
	growth := num(e, 1, 5, 2, 1)
	capacity := num(e, 1, 6)
	normal := num(e, 2, 6)
	surcharge := num(e, 2, 5, 1) - normal
	covered := -num(e, 2, 5, 2, 4)
	credit := num(e, 2, 5, 2, 5) // Already negative.

	// The monic quadratic has integer roots at the first and last
	// affected batches. Their sum is below 400000.
	b := num(e, 2, 3)
	gap := root(b*b - 4*num(e, 2, 4))
	first := (-b - gap) / 2
	stop := first + gap + 1
	if first >= ramp {
		// Only standard-rate batches fall short of capacity.
		rates := n*normal + (gap+1)*surcharge + (stop-covered)*credit
		missing := growth * ramp * (ramp + 1) / 2
		return big.NewInt(capacity*rates - normal*missing)
	}

	// The first k batches miss growth times ramp, ramp-1, ... units.
	// Clip the deficit at the end of the ramp, even when n < ramp.
	units := func(k int64) int64 {
		m := min(k, ramp)
		return k*capacity - growth*m*(2*ramp-m+1)/2
	}
	end := units(stop)
	return big.NewInt(normal*units(n) + surcharge*(end-units(first)) + credit*(end-units(covered)))
}
