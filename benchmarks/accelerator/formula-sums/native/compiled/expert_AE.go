package main

import "math/big"

// A bundle finished exactly at departure qualifies for regular service.
// The cutoff lies within the shift and minutes is positive, so integer
// division counts the on-time bundles and leaves between 0 and n late.
// All costs are nonnegative and bounded by 20 * 1,000,000 * (40 + 18)
// cents. The intermediate products fit in int64.
func expertAE(p map[string]int64) *big.Int {
	bundles := p["n"]
	late := bundles - p["cutoff"]/p["minutes"]
	return big.NewInt(p["sheets"] * (bundles*p["rate"] + late*p["rush"]))
}
