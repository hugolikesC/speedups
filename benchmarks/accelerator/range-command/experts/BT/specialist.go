// Package expert sums all stencil volumes under one adjustment budget.
package expert

import "math/big"

// Solve assumes the dimensions and increments of the stencil workload.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	if n == 0 {
		return new(big.Int)
	}
	w, h, p := params["width"], params["height"], params["pitch"]
	f, r := params["film"], params["rise"]

	// Coefficients of (w+p*z)(h+p*z)(f+r*z), grouped by degree.
	area, edge, square := w*h, p*(w+h), p*p
	base := area * f
	single := edge*f + area*r
	pair := square*f + edge*r
	triple := square * r

	// Factor n(n+1)(n+2)/720 out of the four binomial weights.
	// The remaining cubic starts with a value below 1.26e16 in magnitude.
	tail := 6*pair + (n-3)*triple
	if n <= 65536 {
		// Here |tail| after both folds is below 3.53e18.
		tail = 120*base + (n-1)*(30*single+(n-2)*tail)
		cube := n * (n + 1) * (n + 2)
		if n <= 512 {
			// Both factors are divisible by six. At this cutoff cube
			// is below 136 million and tail below 2.01 trillion.
			return big.NewInt((cube / 6) * (tail / 6) / 20)
		}
		z := new(big.Int).Mul(big.NewInt(cube), big.NewInt(tail))
		return z.Quo(z, big.NewInt(720))
	}

	z := new(big.Int).Mul(big.NewInt(n-2), big.NewInt(tail))
	z.Add(z, big.NewInt(30*single))
	z.Mul(z, big.NewInt(n-1)).Add(z, big.NewInt(120*base))
	z.Mul(z, big.NewInt(n))
	z.Mul(z, big.NewInt(n+1))
	z.Mul(z, big.NewInt(n+2))
	return z.Quo(z, big.NewInt(720))
}
