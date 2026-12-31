// Package expert totals engraving travel on the specified calibration grid.
package expert

import (
	"math/big"
	"math/bits"
)

// Return the high and low words of x*y+add. Even three maximal inputs fit.
func mulAddAN(x, y, add uint64) (uint64, uint64) {
	hi, lo := bits.Mul64(x, y)
	lo, carry := bits.Add64(lo, add, 0)
	return hi + carry, lo
}

// Solve returns the total distance in micrometres for the generated settings.
func Solve(params map[string]int64) *big.Int {
	n := uint64(params["n"])
	if n == 0 {
		return new(big.Int)
	}
	base := 6 * uint64(params["stroke"]+params["lift"])
	change := 3*uint64(params["growth"]) + (n+1)*uint64(params["curve"])
	gap := n - 1

	// The numerator is n^3 * (base + gap * change).
	if n <= 4096 {
		// Here n^3 <= 2^36 and the parenthesis is below 2^27.
		return new(big.Int).SetUint64(n * n * n * (base + gap*change) / 3)
	}

	// Divide by three before multiplying. Either n, n-1 or n+1
	// supplies a factor. In the last case change is divisible by three.
	third := n
	switch n % 3 {
	case 0:
		third /= 3
	case 1:
		base /= 3
		gap /= 3
	case 2:
		base /= 3
		change /= 3
	}

	// The parenthesis fits 83 bits. Each factor adds at most 40,
	// so successive products fit 123, 163 and 203 bits.
	w1, w0 := mulAddAN(gap, change, base)
	carry, w0 := bits.Mul64(w0, n)
	w1 = w1*n + carry

	carry, w0 = bits.Mul64(w0, n)
	w2, w1 := mulAddAN(w1, n, carry)

	carry, w0 = bits.Mul64(w0, third)
	carry, w1 = mulAddAN(w1, third, carry)
	w3, w2 := mulAddAN(w2, third, carry)

	// SetBits uses native words in increasing order of significance.
	if bits.UintSize == 64 {
		return new(big.Int).SetBits([]big.Word{big.Word(w0), big.Word(w1), big.Word(w2), big.Word(w3)})
	}
	words := make([]big.Word, 8)
	for i, w := range [...]uint64{w0, w1, w2, w3} {
		words[2*i], words[2*i+1] = big.Word(uint32(w)), big.Word(w>>32)
	}
	return new(big.Int).SetBits(words)
}
