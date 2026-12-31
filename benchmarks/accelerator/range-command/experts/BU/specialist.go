// Package expert sums the family seating quotes for one corner section.
package expert

import (
	"math/big"
	"math/bits"
)

// Return the high and low halves of a word product plus an incoming carry.
func ticketWord(x, factor, carry uint64) (uint64, uint64) {
	hi, lo := bits.Mul64(x, factor)
	lo, overflow := bits.Add64(lo, carry, 0)
	return hi + overflow, lo
}

// Solve returns total cents under the generated ticket pricing rules.
func Solve(params map[string]int64) *big.Int {
	n := uint64(params["n"])
	if n == 0 {
		return new(big.Int)
	}
	// Each extra rate is a multiple of 50 cents. The average price
	// per quote is therefore an integer even before counting quotes.
	fifth := uint64(params["adult"]+params["junior"]) / 5
	mean := uint64(params["bundle"]) + (n-1)*fifth
	if n <= 2048 {
		span := n * (n + 3)
		count := span * (span + 2) / 24
		return new(big.Int).SetUint64(count * mean)
	}

	// In descending order f[top%k] is a multiple of k for k = 3, 4.
	// The other even factor is two slots from the multiple of four.
	top := n + 3
	f := [4]uint64{top, n + 2, n + 1, n}
	f[top%4] /= 4
	f[(top+2)%4] /= 2
	f[top%3] /= 3

	// Three length factors fit 120 bits. The fourth raises the bound
	// to 160 bits and the mean price adds at most 50 further bits.
	w1, w0 := bits.Mul64(f[0], f[1])
	carry, w0 := bits.Mul64(w0, f[2])
	w1 = w1*f[2] + carry
	carry, w0 = bits.Mul64(w0, f[3])
	w2, w1 := ticketWord(w1, f[3], carry)
	carry, w0 = bits.Mul64(w0, mean)
	carry, w1 = ticketWord(w1, mean, carry)
	w3, w2 := ticketWord(w2, mean, carry)

	if bits.UintSize == 64 {
		return new(big.Int).SetBits([]big.Word{big.Word(w0), big.Word(w1), big.Word(w2), big.Word(w3)})
	}
	words := make([]big.Word, 8)
	for i, w := range [...]uint64{w0, w1, w2, w3} {
		words[2*i], words[2*i+1] = big.Word(uint32(w)), big.Word(w>>32)
	}
	return new(big.Int).SetBits(words)
}
