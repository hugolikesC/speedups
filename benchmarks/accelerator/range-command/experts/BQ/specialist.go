package expert

import (
	"math/big"
	"math/bits"
)

// Solve totals the stopping distances for every notch and its allowed delays.
func Solve(params map[string]int64) *big.Int {
	n := uint64(params["n"])
	if n == 0 {
		return new(big.Int)
	}
	factor := uint64(params["scale"]) * (3*n + 4*uint64(params["lag"]) + 1)

	// Cancel six in n(n+1)(n+2). Halving an even multiple of three
	// leaves it divisible by three.
	a, b, c := n, n+1, n+2
	if n&1 == 0 {
		a /= 2
	} else {
		b /= 2
	}
	switch n % 3 {
	case 0:
		a /= 3
	case 1:
		c /= 3
	case 2:
		b /= 3
	}

	// All three factors are below 2^40. The upper word of their product
	// is below 2^56, so the upper-word multiply and addition fit exactly.
	high, low := bits.Mul64(a, b)
	carry, low := bits.Mul64(low, c)
	high = high*c + carry

	// The remaining factor is below 2^44. Keep the full product, including
	// the carry from adding the two contributions to the middle word.
	carry, low = bits.Mul64(low, factor)
	top, middle := bits.Mul64(high, factor)
	middle, overflow := bits.Add64(middle, carry, 0)
	top += overflow

	// SetBits borrows the words. Keep them private to this result.
	var result struct {
		value big.Int
		words [192 / bits.UintSize]big.Word
	}
	if bits.UintSize == 64 {
		result.words[0] = big.Word(low)
		result.words[1] = big.Word(middle)
		result.words[2] = big.Word(top)
	} else {
		for i, word := range [...]uint64{low, middle, top} {
			result.words[2*i] = big.Word(word)
			result.words[2*i+1] = big.Word(word >> 32)
		}
	}
	return result.value.SetBits(result.words[:])
}
