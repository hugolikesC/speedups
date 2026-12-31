// Package expert counts two sign placements on each three-exhibit trail.
package expert

import (
	"math/big"
	"math/bits"
)

// Extend a product of used little-endian words by at most one word.
// The carry cannot exceed the multiplier, which is at most 10^12.
func extendTrail(words *[4]uint64, used int, multiplier uint64) {
	var carry uint64
	for i := 0; i < used; i++ {
		high, low := bits.Mul64(words[i], multiplier)
		low, bit := bits.Add64(low, carry, 0)
		words[i] = low
		carry = high + bit
	}
	words[used] = carry
}

// Solve assumes 0..10^12 exhibits, 1..4 hooks per gap and 0..2 clips per plinth.
func Solve(params map[string]int64) *big.Int {
	n := uint64(params["n"])
	if n < 3 {
		return new(big.Int)
	}
	hooks, clips := uint64(params["hooks"]), uint64(params["clips"])
	rail := hooks * (n + 1)
	second := rail + hooks + 10*clips
	bothClips := 20 * clips * clips
	if n <= 3500 {
		// The undivided numerator is below 8.5e18 for these sizes.
		return big.NewInt(int64(n * (n - 1) * (n - 2) * (rail*second + bothClips) / 120))
	}

	// n times the bracket is below 1.61e37, so it still fits in two words.
	high, low := bits.Mul64(rail, second)
	low, bit := bits.Add64(low, bothClips, 0)
	carry, bottom := bits.Mul64(low, n)
	words := [4]uint64{bottom, (high+bit)*n + carry}
	extendTrail(&words, 2, n-1)
	extendTrail(&words, 3, n-2)

	// Divide from the most significant word. Each incoming remainder is < 120.
	rem := words[3] % 120
	words[3] /= 120
	for i := 2; i >= 0; i-- {
		words[i], rem = bits.Div64(rem, words[i], 120)
	}

	if bits.UintSize == 64 {
		return new(big.Int).SetBits([]big.Word{
			big.Word(words[0]), big.Word(words[1]), big.Word(words[2]), big.Word(words[3]),
		})
	}
	halves := make([]big.Word, 8)
	for i, v := range words {
		halves[2*i] = big.Word(v)
		halves[2*i+1] = big.Word(v >> 32)
	}
	return new(big.Int).SetBits(halves)
}
