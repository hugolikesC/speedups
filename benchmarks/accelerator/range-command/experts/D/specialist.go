// Package expert totals the club's booklet runs for the given pricing schema.
package expert

import (
	"math/big"
	"math/bits"
)

// The full numerator occupies at most 169 bits. Multiplying its low and
// middle words in full and propagating both carries therefore loses no bits.
func timesWord(low, middle, high, factor uint64) (uint64, uint64, uint64) {
	carry, lowProduct := bits.Mul64(low, factor)
	upper, middleProduct := bits.Mul64(middle, factor)
	middleProduct, bit := bits.Add64(middleProduct, carry, 0)
	return lowProduct, middleProduct, high*factor + upper + bit
}

// Solve returns the exact cost in cents of the first n issues.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	if n == 0 {
		return new(big.Int)
	}
	opening, growth := params["opening"], params["growth"]
	rate := params["sheet_cost"]
	base := params["cover"] + rate*params["sheets"]
	first := params["setup"] + opening*base
	extra := 8*opening*rate + growth*(4*base+(3*n-2)*rate)

	// Through 10,000 issues even the undivided numerator is below 4e18.
	if n <= 10_000 {
		return big.NewInt(n * (n + 1) * (12*first + (n-1)*extra) / 24)
	}

	// extra < 4e14 and first <= 18,750. Widen before forming (n-1)*extra.
	upper, low := bits.Mul64(uint64(n-1), uint64(extra))
	low, carry := bits.Add64(low, uint64(12*first), 0)
	low, middle, high := timesWord(low, upper+carry, 0, uint64(n))
	low, middle, high = timesWord(low, middle, high, uint64(n+1))

	// Long division by the common denominator, from most significant word.
	middle, remainder := bits.Div64(high%24, middle, 24)
	low, _ = bits.Div64(remainder, low, 24)
	high /= 24

	// SetBits takes least-significant words first. Each result owns its slice.
	if bits.UintSize == 64 {
		return new(big.Int).SetBits([]big.Word{big.Word(low), big.Word(middle), big.Word(high)})
	}
	return new(big.Int).SetBits([]big.Word{
		big.Word(low), big.Word(low >> 32),
		big.Word(middle), big.Word(middle >> 32),
		big.Word(high), big.Word(high >> 32),
	})
}
