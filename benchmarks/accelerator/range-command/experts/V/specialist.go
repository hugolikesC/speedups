// Package expert totals the ribbon used for all distinct bookmark pairs.
package expert

import (
	"math/big"
	"math/bits"
)

// Solve expects the catalogue dimensions and allowances of this application.
func Solve(params map[string]int64) *big.Int {
	n := uint64(params["n"])
	if n < 2 {
		return new(big.Int)
	}
	last := n - 1
	ends := 2*uint64(params["base_mm"]+params["trim_mm"]) + last*uint64(params["step_mm"])

	// Of n and n-1, n/2 is half the even one and last|1 is the odd one.
	pairHi, pairLo := bits.Mul64(n/2, last|1)
	hi, lo := bits.Mul64(pairLo, ends)
	// Pairs < 2^79 and ends < 2^45, so the final high word is below 2^60.
	hi += pairHi * ends
	if hi == 0 {
		return new(big.Int).SetUint64(lo)
	}
	// SetBits takes ownership of fresh words, least significant first.
	if bits.UintSize == 64 {
		return new(big.Int).SetBits([]big.Word{big.Word(lo), big.Word(hi)})
	}
	return new(big.Int).SetBits([]big.Word{
		big.Word(uint32(lo)), big.Word(lo >> 32),
		big.Word(uint32(hi)), big.Word(hi >> 32),
	})
}
