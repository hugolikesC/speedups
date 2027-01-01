package main

import "math/big"

func solveCO(n int64, e []any) *big.Int {
	// Demand is scale - (span - 2*x)^2. Each qualifying interval is
	// [start, n-start). Strict thresholds require one extra demand unit.
	span := n - 1
	scale := span * span
	regularStart := (n - root(scale+num(e, 1, 6, 4))) / 2
	loadStart := (n - root(scale-num(e, 2, 1, 4)-1)) / 2
	peakStart := (n - root(scale+num(e, 1, 4)-1)) / 2

	quiet := num(e, 1, 6, 6)
	regular := num(e, 1, 6, 5)
	regularGain := regular - quiet
	peakGain := num(e, 1, 5) - regular
	base := num(e, 2, 1, 6)
	loaded := num(e, 2, 1, 5)

	// The loaded interval lies inside regular service and contains every peak.
	reserve := (n*quiet + (n-2*regularStart)*regularGain) * base
	reserve += (n - 2*loadStart) * regular * (loaded - base)
	reserve += (n - 2*peakStart) * peakGain * loaded

	// Credits end by the midpoint, so only the opening thresholds matter.
	days := -num(e, 2, 2, 4)
	credited := days*quiet + max(0, days-regularStart)*regularGain + max(0, days-peakStart)*peakGain
	// At most 200000 days, 130 runs per day and 24 cents per run.
	return big.NewInt(reserve + num(e, 2, 2, 5)*credited)
}
