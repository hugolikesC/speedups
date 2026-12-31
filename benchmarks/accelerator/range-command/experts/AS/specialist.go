package expert

import "math/big"

// Solve counts the packed headers, missing-frame rows and visible-frame scores.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	if n < 3 {
		return new(big.Int)
	}
	h, r, s := params["header_bytes"], params["row_bytes"], params["score_bytes"]

	// Divide at each exact combinatorial count so the full numerator
	// never has to fit in a machine integer. Here rows < 1,200,000,000,000,000,
	// so rows*(n+3) and the full byte count both fit int64.
	if n <= 2700 {
		p := n * (n - 1)
		headers := p * (p - 2) / 24
		rows := headers * (n + 2) / 5
		scores := rows * (n + 3) / 3
		return big.NewInt(h*headers + r*rows + s*scores)
	}

	// Factor out (n-2)(n-1)n(n+1)/360. The inner linear term
	// is at most 8,000,000,000,096 on the specified domain.
	inner := 3*r + (n+3)*s
	var pair, other, weight, product, numerator big.Int
	if n <= 1_000_000_000 {
		p := n * (n - 1)
		pair.SetInt64(p)
		other.SetInt64(p - 2)
		weight.SetInt64(15*h + (n+2)*inner)
	} else {
		pair.Mul(big.NewInt(n), big.NewInt(n-1))
		other.Sub(&pair, big.NewInt(2))
		product.Mul(big.NewInt(n+2), big.NewInt(inner))
		weight.Add(&product, big.NewInt(15*h))
	}
	product.Mul(&pair, &other)
	numerator.Mul(&product, &weight)
	return product.Quo(&numerator, big.NewInt(360))
}
