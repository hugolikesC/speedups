package expert

import (
	"math/big"
	"math/bits"
)

// Update w to w*m+carry, least significant limb first. Each new carry
// is at most m since the incoming carry fits one word. All multipliers
// are at most 10^12+1 and the full numerator fits in 207 bits.
func metronomeMulAdd(w *[4]uint64, used int, m, carry uint64) int {
	for i := 0; i < used; i++ {
		hi, lo := bits.Mul64(w[i], m)
		next, overflow := bits.Add64(lo, carry, 0)
		w[i] = next
		carry = hi + overflow
	}
	if carry != 0 {
		w[used] = carry
		used++
	}
	return used
}

// Solve returns elapsed milliseconds for the specified progressive warmup.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	if n == 0 {
		return new(big.Int)
	}
	beats := params["bar_beats"]
	initial := params["count_in"] + beats
	target := params["target_ms"]
	if n == 1 {
		return big.NewInt(initial * target)
	}

	// Both period parameters are multiples of five milliseconds.
	target /= 5
	step := params["step_ms"] / 5
	fixed := initial * target
	linear := initial*step + beats*target
	quadratic := beats * step

	// After factoring n(n+1)/12 the remaining cubic is (a*n+b)*n+c.
	// F <= 1200, L <= 760, Q <= 24. F-L >= 80 - 10*4 > 0.
	a := (6*n-1)*quadratic + 10*linear
	b := 20*fixed - 9*quadratic
	c := 10*(fixed-linear) + 4*quadratic
	if n <= 2048 {
		// The cubic stays below 1.28*10^12 and n(n+1) below 4.2*10^6.
		return big.NewInt(((a*n+b)*n + c) * n * (n + 1) / 12)
	}

	// The positive cubic is below 2^127 and n(n+1) below 2^80.
	var w [4]uint64
	w[0] = uint64(a)
	k := metronomeMulAdd(&w, 1, uint64(n), uint64(b))
	k = metronomeMulAdd(&w, k, uint64(n), uint64(c))
	k = metronomeMulAdd(&w, k, uint64(n), 0)
	k = metronomeMulAdd(&w, k, uint64(n+1), 0)

	// Exact division from the top limb. The remainder is always below
	// the divisor, as required by Div64. The result owns its word slice.
	words := make([]big.Word, k*(64/bits.UintSize))
	var rem uint64
	for i := k - 1; i >= 0; i-- {
		q, r := bits.Div64(rem, w[i], 12)
		rem = r
		if bits.UintSize == 64 {
			words[i] = big.Word(q)
		} else {
			words[2*i] = big.Word(q)
			words[2*i+1] = big.Word(q >> 32)
		}
	}
	return new(big.Int).SetBits(words)
}
