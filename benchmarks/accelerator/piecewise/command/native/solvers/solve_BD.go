package main

import "math/big"

// solveBD totals the two dispatch tiers for generated runs of 8 to 200000 days.
func solveBD(n int64, e []any) *big.Int {
	g, slope := num(e, 2), num(e, 3)
	// P(x) = x*(g*x+slope) counts parcels completed before day x.
	// P(n) < 81 billion, so discriminants and payouts fit in int64.
	total := n * (g*n + slope)
	square := slope * slope
	beforeTier := func(target int64) int64 {
		// The last ineligible day satisfies P(x) <= target-1.
		// The numerator is nonnegative, so integer division rounds down.
		day := 1 + (root(square+4*g*(target-1))-slope)/(2*g)
		return day * (g*day + slope)
	}

	// Both tiers start during the run. P(n-1)/P(n) >= (7/8)^2,
	// and even the upper threshold is at most 42% of P(n) rounded up.
	first := beforeTier(-num(e, 6, 4))
	upgrade := beforeTier(-num(e, 4))
	standard := num(e, 6, 5, 1)
	premium := num(e, 5, 1, 1)
	bonus := num(e, 5, 2, 5)
	return big.NewInt(standard*(upgrade-first) + premium*(total-upgrade) + bonus)
}
