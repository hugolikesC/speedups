// Package expert totals scores for leftward slides on odd-width rows.
package expert

import (
	"math/big"
	"math/bits"
)

type factor struct {
	high, low uint64
}

// Both factors and every partial value in their construction fit in 128 bits.
func (x factor) scaleAdd(scale, add uint64) factor {
	upper, lower := bits.Mul64(x.low, scale)
	lower, carry := bits.Add64(lower, add, 0)
	return factor{high: x.high*scale + upper + carry, low: lower}
}

// productOver90 forms the full four-word product, then divides exactly.
func productOver90(a, b factor) *big.Int {
	w1, w0 := bits.Mul64(a.low, b.low)
	w3, w2 := bits.Mul64(a.high, b.high)
	hi, lo := bits.Mul64(a.high, b.low)
	w1, carry := bits.Add64(w1, lo, 0)
	w2, carry = bits.Add64(w2, hi, carry)
	w3 += carry
	hi, lo = bits.Mul64(a.low, b.high)
	w1, carry = bits.Add64(w1, lo, 0)
	w2, carry = bits.Add64(w2, hi, carry)
	w3 += carry

	// Only a remainder below 90 enters the high half of each division.
	w2, rem := bits.Div64(w3%90, w2, 90)
	w1, rem = bits.Div64(rem, w1, 90)
	w0, _ = bits.Div64(rem, w0, 90)
	w3 /= 90

	if bits.UintSize == 64 {
		return new(big.Int).SetBits([]big.Word{
			big.Word(w0), big.Word(w1), big.Word(w2), big.Word(w3),
		})
	}
	return new(big.Int).SetBits([]big.Word{
		big.Word(w0), big.Word(w0 >> 32), big.Word(w1), big.Word(w1 >> 32),
		big.Word(w2), big.Word(w2 >> 32), big.Word(w3), big.Word(w3 >> 32),
	})
}

// Solve assumes the board generator's bounds and nonnegative scores.
func Solve(params map[string]int64) *big.Int {
	n := uint64(params["n"])
	if n < 2 {
		return new(big.Int)
	}
	base, rise := uint64(params["base"]), uint64(params["rise"])
	if n <= 700 {
		// Even before division this is below 5.7e18.
		square := n * n
		flat := 3 * base * (4*square + 5*n - 1)
		ramp := rise * n * (8*square - 17)
		return big.NewInt(int64(n * (square - 1) * (flat + ramp) / 90))
	}

	// Divide the cubic flat+ramp by n-2 symbolically. The quotient
	// and remainder have only positive terms, so no signed borrow is needed.
	rows := factor{low: n - 1}.scaleAdd(n, 0).scaleAdd(n+1, 0)
	weight := factor{low: 8*rise*(n+2) + 12*base}
	weight = weight.scaleAdd(n, 39*base+15*rise)
	weight = weight.scaleAdd(n-2, 75*base+30*rise)
	return productOver90(rows, weight)
}
