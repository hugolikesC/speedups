package main

import "math/big"

// solveBQ sums guide wear over the nested speed bands of a lens sweep.
func solveBQ(n int64, e []any) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	excess := e[1].([]any)[2].([]any)
	weighted := excess[1].([]any)
	load, speed := weighted[1].([]any), weighted[2].([]any)
	lower := speed[6].([]any)
	pitch, neutral := num(e, 1, 1), -num(load, 2, 4)
	last := n - 1
	split := (neutral + pitch - 1) / pitch
	slow, medium, fast := num(lower, 6), num(lower, 5), num(speed, 5)

	// A threshold h admits (2*x-last)^2 <= last^2-4*h.
	// For the full generator range the discriminant can exceed int64.
	small := n <= 200000
	var square big.Int
	if !small {
		square.SetInt64(last)
		square.Mul(&square, &square)
	}
	width := func(band []any) int64 {
		var radius int64
		if small {
			d := last*last + 4*num(band, 4)
			if d < 0 {
				return 0
			}
			radius = root(d)
		} else {
			// Here both thresholds are below the peak. Even the higher
			// one is at most four fifths of the peak plus two.
			d := whole(band, 4)
			d.Lsh(d, 2)
			d.Add(d, &square)
			radius = d.Sqrt(d).Int64()
		}
		return n - 2*((n-radius)/2)
	}

	// Each band has mean index last/2. Correct the signed displacement
	// only on its prefix before the spring reaches neutral (at most 113 steps).
	correction := func(w int64) int64 {
		start := (n - w) / 2
		if start >= split {
			return 0
		}
		k := min(w, split-start)
		return k * (2*neutral - pitch*(2*start+k-1))
	}
	m, f := width(lower), width(speed)
	weight := slow*n + (medium-slow)*m + (fast-medium)*f
	adjust := slow*correction(n) + (medium-slow)*correction(m) + (fast-medium)*correction(f)
	mean2 := 2*(num(load, 1)-neutral) + pitch*last
	offset := pitch*(adjust-n*num(excess, 2)) + min(n, 2)*num(e, 2, 5)

	// The offset fits even at 10^15 steps (pitch <= 8, allowance <= 400).
	// At 200000 steps the doubled weighted product is below 2*10^13.
	if small {
		return big.NewInt(weight*mean2*pitch/2 + offset)
	}
	result := new(big.Int).Mul(big.NewInt(weight), big.NewInt(mean2*pitch))
	result.Rsh(result, 1)
	return result.Add(result, big.NewInt(offset))
}
