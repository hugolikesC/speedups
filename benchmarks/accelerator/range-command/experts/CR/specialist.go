// Package expert counts raw readings used in two successive rolling averages.
package expert

import (
	"math/big"
	"math/bits"
)

// Solve expects the generated n, initial and growth parameters.
func Solve(params map[string]int64) *big.Int {
	n := uint64(params["n"])
	if n == 0 {
		return new(big.Int)
	}
	rate := 2*uint64(params["initial"]) + (n-1)*uint64(params["growth"])

	// The product before division is below 2805^5, and the final
	// result is below 2805^5 * 11300 / 120, both less than 2^64.
	if n <= 2800 {
		ends := n * (n + 4)
		visits := ends * (ends + 3) * (n + 2) / 120
		return new(big.Int).SetUint64(visits * rate)
	}

	// Cancel 5! in the five consecutive factors. The first four contain
	// a multiple of four and another even number two places away.
	f := [5]uint64{n, n + 1, n + 2, n + 3, n + 4}
	i := (n+3)/4*4 - n
	f[i] /= 4
	f[i^2] /= 2
	// Dividing out twos preserves divisibility by three and five.
	f[(n+2)/3*3-n] /= 3
	f[(n+4)/5*5-n] /= 5

	a0, a1 := triple(f[0], f[1], f[2])
	b0, b1 := triple(f[3], f[4], rate)
	return product(a0, a1, b0, b1)
}

// triple returns low and high limbs. Every input factor is below 2^42,
// so the upper limb and the intermediate carry fit in one word.
func triple(x, y, z uint64) (uint64, uint64) {
	carry, base := bits.Mul64(x, y)
	upper, lower := bits.Mul64(base, z)
	return lower, upper + carry*z
}

// product combines the four partial products of two two-limb integers.
func product(a0, a1, b0, b1 uint64) *big.Int {
	h00, w0 := bits.Mul64(a0, b0)
	h01, l01 := bits.Mul64(a0, b1)
	h10, l10 := bits.Mul64(a1, b0)
	h11, l11 := bits.Mul64(a1, b1)

	w1, carry := bits.Add64(h00, l01, 0)
	w2, carry := bits.Add64(l11, h01, carry)
	w3 := h11 + carry
	w1, carry = bits.Add64(w1, l10, 0)
	w2, carry = bits.Add64(w2, h10, carry)
	w3 += carry

	// SetBits takes ownership of a fresh, least-significant-word-first slice.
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
