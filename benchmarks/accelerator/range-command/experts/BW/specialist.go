// Package expert sums squared stitch mismatches on triangular panels.
package expert

import "math/big"

// Solve returns a fresh exact score for the fixed panel shape and parameter ranges.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	if n == 0 {
		return new(big.Int)
	}
	offset := params["offset"]
	if n == 1 {
		return big.NewInt(offset * offset)
	}
	drift, gap := params["drift"], params["gap"]

	// Six times the score is ((h*n+c)*n-m)*n.
	gap2 := gap * gap
	m := drift * (2*offset - drift)
	h := (3*drift*drift+gap2)*n + 4*m
	c := 6*offset*(offset-drift) - gap2

	// Native stages stop at n^4, n^3 or n^2 <= 2^48 respectively.
	// The absolute coefficient bounds from highest degree down are
	// 16128, 232704, 8827200 and 58176. Thus every native partial
	// result fits int64, including each product before cancellation.
	if n <= 1<<12 {
		return big.NewInt(((h*n+c)*n - m) * n / 6)
	}

	var value, count, term big.Int
	count.SetInt64(n)
	if n <= 1<<16 {
		value.SetInt64((h*n+c)*n - m)
	} else {
		if n <= 1<<24 {
			value.SetInt64(h*n + c)
		} else {
			value.Mul(&count, term.SetInt64(h))
			value.Add(&value, term.SetInt64(c))
		}
		value.Mul(&value, &count)
		value.Sub(&value, term.SetInt64(m))
	}
	value.Mul(&value, &count)
	return value.Quo(&value, term.SetInt64(6))
}
