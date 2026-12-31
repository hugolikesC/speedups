// Package expert totals the displayed value of active cafe punch cards.
package expert

import "math/big"

// Solve assumes the generated reward limits and a threshold up to 10^12.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	if n < 2 {
		return new(big.Int)
	}
	a, b, c := n-1, n, n+1
	paired := params["premium"] + params["bakery"]
	weight := b*params["regular"] + 2*c*paired // At most 48*n + 38.

	// Cancel the divisor 12 before multiplying. For even n, both n and
	// the weight are even. For odd n the two neighbors are even.
	if n&1 == 0 {
		b /= 2
		weight /= 2
	} else {
		a /= 2
		c /= 2
	}
	switch n % 3 {
	case 0:
		b /= 3
	case 1:
		a /= 3
	case 2:
		c /= 3
	}

	// All reduced factors are positive. At n <= 2^15 their product
	// is below (2^45 * 2^21) / 12, so every partial product fits.
	if n <= 1<<15 {
		return big.NewInt(a * b * c * weight)
	}
	// At n <= 2^28, a*c < 2^56 and b*weight < 2^62.
	if n <= 1<<28 {
		return new(big.Int).Mul(big.NewInt(a*c), big.NewInt(b*weight))
	}
	total := new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
	total.Mul(total, big.NewInt(c))
	return total.Mul(total, big.NewInt(weight))
}
