package expert

import "math/big"

// Solve returns loaded travel in millimetres for the triangular tile display.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	if n == 0 {
		return new(big.Int)
	}
	reach := params["reach"]
	increase := 3*params["spacing"] + params["thickness"]

	// There are 2*C(n+3,4) trips. The aggregate of any one gap over
	// those trips is 2*C(n+3,5). Divide before applying the distances.
	if n <= 4096 {
		pair := n * (n + 3)
		trips := pair * (pair + 2) / 12
		gap := trips * (n - 1) / 5
		return big.NewInt(trips*reach + gap*increase)
	}

	// Both factors fit int64 up to three billion. Above that point
	// construct the first pair in arbitrary precision before multiplying.
	var pair, adjacent, product, numerator big.Int
	if n <= 3_000_000_000 {
		p := n * (n + 3)
		pair.SetInt64(p)
		adjacent.SetInt64(p + 2)
	} else {
		pair.Mul(big.NewInt(n), big.NewInt(n+3))
		adjacent.Add(&pair, big.NewInt(2))
	}
	weight := 5*reach + (n-1)*increase
	product.Mul(&pair, &adjacent)
	numerator.Mul(&product, big.NewInt(weight))
	return product.Quo(&numerator, big.NewInt(60))
}
