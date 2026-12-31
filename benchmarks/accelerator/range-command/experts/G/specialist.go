// Package expert totals squared timing errors over all two-camera cuts.
package expert

import "math/big"

// Solve assumes the prescribed stretch, target and boundary count ranges.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	if n < 3 {
		return new(big.Int)
	}
	r, e := params["stretch"], params["extra"]
	// The mean squared error per triple is ((n+1)*slope + offset)/20.
	slope := (r*r+1)*(2*n-1) - 2*r*(n+2) - 10*e*(r-1)
	offset := 20 * e * e

	if n <= 2_000_000 {
		// The undivided cubic is below 8e18 and the weight below 6e13.
		triples := n * (n - 1) * (n - 2) / 6
		weight := (n+1)*slope + offset
		if n <= 5_000 {
			// Here triples * weight has magnitude below 7.4e18.
			return big.NewInt(triples * weight / 20)
		}
		total := new(big.Int).Mul(big.NewInt(triples), big.NewInt(weight))
		return total.Quo(total, big.NewInt(20))
	}

	// Only the linear factors fit in int64 throughout the full domain.
	var factor big.Int
	total := new(big.Int).Mul(big.NewInt(n+1), big.NewInt(slope))
	total.Add(total, factor.SetInt64(offset))
	total.Mul(total, factor.SetInt64(n))
	total.Mul(total, factor.SetInt64(n-1))
	total.Mul(total, factor.SetInt64(n-2))
	return total.Quo(total, factor.SetInt64(120))
}
