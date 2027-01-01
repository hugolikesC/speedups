package main

import "math/big"

// expertBY sums each allowed interval of boards in one arithmetic series.
// Stepping the base index by pitch makes both interval ends change by
// whole numbers of boards. There are at most six starting indices to visit.
func expertBY(p map[string]int64) *big.Int {
	n, h := p["n"], p["h"]
	if n == 0 || h == 0 {
		return big.NewInt(0)
	}
	first := p["stock"] - p["kerf"]
	pitch, step := p["pitch"], p["step"]
	cut, width := p["cut"], p["width"]
	last := first + pitch*(n-1)
	// A base B requires a usable board length in [2B, 3B].
	h = min(h, 1+(last-2*cut)/(2*step))
	if h == 1 {
		boards := min(n, 1+(3*cut-first)/pitch)
		return big.NewInt(width * boards * (2*(first-cut) + pitch*(boards-1)) / 2)
	}

	var twice int64
	for y := int64(0); y < min(pitch, h); y++ {
		base := cut + y*step
		rows := 1 + (h-1-y)/pitch
		// The first board is 2*cut or 2*cut+1, so the ceiling
		// numerator stays nonnegative and lo is zero at y = 0.
		lo := (2*base - first + pitch - 1) / pitch
		common := 2*(first-base) + pitch*lo

		// Before clipping, lo and hi rise by 2*step and 3*step.
		// In row j, twice the upright sum is
		// (count + j*step) * (span + 3*j*step*pitch).
		var k int64
		if 3*base < last {
			k = min(rows, 1+(last-3*base-1)/(3*step*pitch))
			hi := (3*base - first) / pitch
			count, span := hi-lo+1, common+pitch*hi
			// For j from 0 through k-1, sum(3*j*j) = (2*k-1)*sum(j).
			tri := k * (k - 1) / 2
			growth := span + pitch*(3*count+step*(2*k-1))
			twice += k*count*span + tri*step*growth
		}
		if k < rows {
			// After clipping, hi stays at n-1. The endpoint sum is
			// constant, and the board counts form a decreasing series.
			mean := n - lo - step*(k+rows-1)
			twice += (rows - k) * mean * (common + pitch*(n-1))
		}
	}
	// With at most 1600*1200 layouts, upright lengths below 10500
	// and width <= 140, even twice the area is below 6e12. Each
	// positive series term is bounded by the total before scaling.
	return big.NewInt(twice * width / 2)
}
