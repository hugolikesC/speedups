// Package expert sums the progressive walks of a hiking club.
package expert

import (
	"math/big"
	"math/bits"
)

// Solve returns the exact person-metres for the supplied training schedule.
// All parameters are nonnegative and have the hiking generator's bounds.
func Solve(params map[string]int64) *big.Int {
	n := uint64(params["n"])
	if n == 0 {
		return new(big.Int)
	}
	f, w := uint64(params["first_m"]), uint64(params["walkers"])
	if n == 1 {
		return new(big.Int).SetUint64(2 * f * w)
	}
	e, j := uint64(params["extra_m"]), uint64(params["joiners"])

	// The unsimplified total is a*b*(head+c*tail)/12. The upper bounds
	// on head and tail are 113100 and 180000000018320 respectively.
	a, b, c := n, n+1, n-1
	head := 12 * f * w
	tail := 4*(2*f*j+e*w) + (3*n-2)*e*j
	if n <= 10000 {
		// Here a*b < 101 million and head+c*tail < 19 billion.
		return new(big.Int).SetUint64(a * b * (head + c*tail) / 12)
	}

	// Divide by four. When a*b supplies just one factor of two,
	// either c is even or both terms of tail are even.
	switch n & 3 {
	case 0:
		a /= 4
	case 1:
		b /= 2
		head /= 2
		c /= 2
	case 2:
		a /= 2
		head /= 2
		tail /= 2
	case 3:
		b /= 4
	}
	// Exactly one of the three consecutive factors supplies the three.
	switch n % 3 {
	case 0:
		a /= 3
	case 1:
		head /= 3
		c /= 3
	case 2:
		b /= 3
	}

	// head+c*tail < 1.81e26 < 2^88. Multiplying by a and then b
	// (each below 2^40) gives values below 2^128 and 2^168.
	hi, lo := bits.Mul64(c, tail)
	lo, carry := bits.Add64(lo, head, 0)
	hi += carry
	upper, lower := bits.Mul64(lo, a)
	upper += hi * a

	middle, low := bits.Mul64(lower, b)
	high, cross := bits.Mul64(upper, b)
	middle, carry = bits.Add64(middle, cross, 0)
	high += carry
	return fromWords(low, middle, high)
}

// SetBits uses least-significant native words first. Each answer owns
// the backing slice on both 32-bit and 64-bit machines.
func fromWords(low, middle, high uint64) *big.Int {
	if bits.UintSize == 64 {
		return new(big.Int).SetBits([]big.Word{
			big.Word(low), big.Word(middle), big.Word(high),
		})
	}
	return new(big.Int).SetBits([]big.Word{
		big.Word(low), big.Word(low >> 32),
		big.Word(middle), big.Word(middle >> 32),
		big.Word(high), big.Word(high >> 32),
	})
}
