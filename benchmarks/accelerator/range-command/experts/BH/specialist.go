// Package expert totals thread for all rectangular borders on a square chart.
package expert

import "math/big"

// Solve returns tenths of a millimetre for the generated stitch settings.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	steps := params["across"] + params["down"]
	weight := 2*steps*(n+2) + 3*params["tails"]

	// For I = n(n+1)/2 intervals per axis the total is I² * weight / 3.
	// Here I <= 4,501,500 and weight <= 362,640, so even the undivided
	// product fits int64.
	if n <= 3000 {
		intervals := n * (n + 1) / 2
		return big.NewInt(intervals * intervals * weight / 3)
	}

	// Split the even factor before multiplication. If 3 divides I,
	// rewrite I² * weight / 3 as (I/3)² * (3 * weight). Otherwise
	// 3 divides n+2, hence weight. No large division is needed.
	a, b := n, n+1
	if n&1 == 0 {
		a /= 2
	} else {
		b /= 2
	}
	switch n % 3 {
	case 0:
		a /= 3
		weight *= 3
	case 1:
		weight /= 3
	case 2:
		b /= 3
		weight *= 3
	}
	total := new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
	total.Mul(total, total)
	return total.Mul(total, big.NewInt(weight))
}
