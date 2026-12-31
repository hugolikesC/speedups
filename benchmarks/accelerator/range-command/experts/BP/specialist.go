// Package expert totals the bytes in every nested concert-program preview.
package expert

import (
	"math/big"
	"math/bits"
)

// mulAddBP splits the exact product plus a carry into high and low words.
func mulAddBP(x, y, carry uint64) (uint64, uint64) {
	hi, lo := bits.Mul64(x, y)
	lo, extra := bits.Add64(lo, carry, 0)
	return hi + extra, lo
}

// Solve assumes the specified RGB page sizes, reductions and header sizes.
func Solve(params map[string]int64) *big.Int {
	n := uint64(params["n"])
	if n == 0 {
		return new(big.Int)
	}
	weight := 5*uint64(params["header"]) + (n+4)*uint64(params["detail"]) +
		2*(n-1)*uint64(params["thumb"])
	if n <= 256 {
		// Every length factor is below 2^9 and weight is below 2^28.
		return new(big.Int).SetUint64(n * (n + 1) * (n + 2) * (n + 3) * weight / 120)
	}

	// Cancel 120 = 4*2*3*5. For k in {3,4,5}, index top%k
	// locates a multiple of k among the descending factors. The only
	// exception is index 4 for k=5, when n-1 and n+4 are multiples of 5.
	top := n + 3
	f := [5]uint64{top, n + 2, n + 1, n, weight}
	even := top % 4
	f[even] /= 4
	f[even^2] /= 2 // The other even factor is two positions away.
	f[top%3] /= 3
	f[top%5] /= 5

	// Each page-count factor fits 40 bits. The first three together
	// fit 120 bits, so the second word needs no outgoing carry yet.
	w1, w0 := bits.Mul64(f[0], f[1])
	carry, w0 := bits.Mul64(w0, f[2])
	w1 = w1*f[2] + carry

	carry, w0 = bits.Mul64(w0, f[3])
	w2, w1 := mulAddBP(w1, f[3], carry)

	// The weight fits 60 bits. The whole product fits 220 bits.
	carry, w0 = bits.Mul64(w0, f[4])
	carry, w1 = mulAddBP(w1, f[4], carry)
	w3, w2 := mulAddBP(w2, f[4], carry)
	if bits.UintSize == 64 {
		return new(big.Int).SetBits([]big.Word{big.Word(w0), big.Word(w1), big.Word(w2), big.Word(w3)})
	}
	words := make([]big.Word, 8)
	for i, w := range [...]uint64{w0, w1, w2, w3} {
		words[2*i], words[2*i+1] = big.Word(uint32(w)), big.Word(w>>32)
	}
	return new(big.Int).SetBits(words)
}
