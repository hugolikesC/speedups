// Package expert sums the forward work of all spring fixture placements.
package expert

import (
	"math/big"
	"math/bits"
)

// triple returns the high and low words of a*b*c. The inputs below
// guarantee that the product fits in 127 bits.
func triple(a, b, c uint64) (uint64, uint64) {
	high, low := bits.Mul64(a, b)
	carry, low := bits.Mul64(low, c)
	return high*c + carry, low
}

// Solve accepts the generator's n, drag and stiffness parameters.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	if n < 4 {
		return new(big.Int)
	}
	m := uint64(n - 1)
	scale := 18*uint64(params["drag"]) + m*uint64(params["stiffness"])

	// Below this cutoff even the undivided numerator fits in one word,
	// since 750^5 * (18*750 + 750*75) < 2^64.
	if m <= 750 {
		square := m * m
		return new(big.Int).SetUint64(m * (square - 1) * (square - 4) * scale / 360)
	}

	// The numerator contains five consecutive factors times scale.
	// Cancel 3*3*5 using only single-word divisions. When m is the only
	// multiple of three among the five, scale supplies the second three.
	a, b, c, d, e := m-2, m-1, m, m+1, m+2
	switch m % 3 {
	case 0:
		c /= 3
		scale /= 3
	case 1:
		b /= 3
		e /= 3
	case 2:
		a /= 3
		d /= 3
	}
	switch m % 5 {
	case 0:
		c /= 5
	case 1:
		b /= 5
	case 2:
		a /= 5
	case 3:
		e /= 5
	case 4:
		d /= 5
	}

	// Each mark factor is below 2^40, and scale is below 2^47.
	// Two independent triples thus fit in two words each.
	x1, x0 := triple(a, b, c)
	y1, y0 := triple(d, e, scale)
	w1, w0 := bits.Mul64(x0, y0)
	w3, w2 := bits.Mul64(x1, y1)
	h, l := bits.Mul64(x0, y1)
	w1, carry := bits.Add64(w1, l, 0)
	w2, carry = bits.Add64(w2, h, carry)
	w3 += carry
	h, l = bits.Mul64(x1, y0)
	w1, carry = bits.Add64(w1, l, 0)
	w2, carry = bits.Add64(w2, h, carry)
	w3 += carry

	// Five consecutive integers contain a multiple of four and another
	// even number. Cancel the remaining eight across word boundaries.
	w0, w1, w2, w3 = w0>>3|w1<<61, w1>>3|w2<<61, w2>>3|w3<<61, w3>>3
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
