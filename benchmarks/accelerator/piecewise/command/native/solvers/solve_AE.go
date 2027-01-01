package main

import "math/big"

// solveAE counts texture reads for a generated row of 8 to 200000 pixels.
func solveAE(n int64, e []any) *big.Int {
	inner := e[1].([]any)
	outer := inner[6].([]any)
	cost := e[2].([]any)
	light := cost[2].([]any)

	// Each linear coefficient is exactly minus twice its center.
	focus := -num(inner, 3) / 2
	lamp := -num(light, 3) / 2
	square := focus * focus
	highRadius := root(square - num(inner, 4))
	midRadius := root(square - num(outer, 4))
	// Subtract one for the strict rim. For s = n-1 >= 7 the light's
	// radius floor(s/6) exceeds its vertical offset floor(s/13).
	litRadius := root(lamp*lamp - num(light, 4) - 1)

	// In units of n-1 the focus lies at 43..57% and the lamp at
	// 61..78%, rounded down. The respective radii are at most
	// floor((n-1)/3) and floor((n-1)/6), so neither needs clipping.
	// Rounding can tie the centers but cannot reverse their order.
	litWidth := 2*litRadius + 1
	distance := lamp - focus
	overlap := func(radius int64) int64 {
		// Cap the inclusive crossing length by both widths for containment.
		return max(0, min(2*radius+1, litWidth, radius+litRadius+1-distance))
	}

	low, mid, high := num(outer, 6), num(outer, 5), num(inner, 5)
	samples := n*low + (mid-low)*(2*midRadius+1) + (high-mid)*(2*highRadius+1)
	lit := litWidth*low + (mid-low)*overlap(midRadius) + (high-mid)*overlap(highRadius)
	unlit := num(light, 6)
	// Squared coordinates fit below 4e10 and at most 80 reads occur per pixel.
	return big.NewInt((num(cost, 1)+unlit)*samples + (num(light, 5)-unlit)*lit)
}
