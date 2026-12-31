// Package expert totals squared differences between the two ticket gaps.
package expert

import "math/big"

// Solve assumes consecutive tickets on the roll are stride serials apart.
func Solve(params map[string]int64) *big.Int {
	m := params["n"] - 1
	if m < 3 {
		// With exactly three tickets both gaps have the same length.
		return new(big.Int)
	}
	stride := params["stride"]
	scaled := m * stride * stride // at most 144 * 10^12

	// Twice C(n+1,5) times stride squared. At m <= 2048 the entire
	// numerator is bounded by 144 * 2^55, below the signed int64 limit.
	if m <= 2048 {
		square := m * m
		return big.NewInt(scaled * (square - 1) * (square - 4) / 60)
	}

	// Keep even the first pair of large factors out of machine arithmetic.
	value := big.NewInt(scaled)
	var factor big.Int
	value.Mul(value, factor.SetInt64(m-2))
	value.Mul(value, factor.SetInt64(m-1))
	value.Mul(value, factor.SetInt64(m+1))
	value.Mul(value, factor.SetInt64(m+2))
	return value.Quo(value, factor.SetInt64(60))
}
