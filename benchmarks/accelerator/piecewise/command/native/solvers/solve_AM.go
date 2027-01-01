package main

import "math/big"

// solveAM totals warehouse overtime in cents for the generated schedule.
func solveAM(n int64, e []any) *big.Int {
	growth, gap := num(e, 2), num(e, 4)
	// First day x with growth*x*(x+1) > level. Both levels are
	// nonnegative and growth is 1 or 2, so integer division floors.
	above := func(level int64) int64 {
		return (root(4*(level/growth)+1) + 1) / 2
	}
	first := above(-gap)
	if n <= first {
		return new(big.Int)
	}

	charge := e[5].([]any)
	labor := charge[2].([]any)
	unit := labor[2].([]any)
	rate := unit[2].([]any)
	callout, minutes := num(charge, 1), num(unit, 1)
	limit, change := num(labor, 1, 6), -num(rate, 4)
	oldRate, newRate := num(rate, 5), num(rate, 6)

	// Equality reaches the cap. The gap is at least -100 and the cap
	// at most 34, so the rising segment ends by day 12.
	stop := min(n, above(limit-1-gap))
	// Sum of x*(x+1) before day k is (k^3-k)/3.
	base := first * (first*first - 1)
	rise := func(k int64) int64 {
		return gap*(k-first) + growth*(k*(k*k-1)-base)/3
	}
	rising := rise(stop)
	total := rising + limit*(n-stop)
	var early int64
	if change >= stop {
		early = rising + limit*(change-stop)
	} else if change > first {
		early = rise(change)
	}

	// Each of at most 200000 days costs at most 3600 + 6*34*83 cents.
	weighted := oldRate*early + newRate*(total-early)
	return big.NewInt(callout*(n-first) + minutes*weighted)
}
