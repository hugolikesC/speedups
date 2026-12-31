// Package expert sums the wood volume of the divider catalogue.
package expert

import (
	"math/big"
	"math/bits"
)

// integer128 returns a fresh magnitude with limbs in increasing significance.
func integer128(hi, lo uint64) *big.Int {
	if bits.UintSize == 64 {
		return new(big.Int).SetBits([]big.Word{big.Word(lo), big.Word(hi)})
	}
	return new(big.Int).SetBits([]big.Word{
		big.Word(lo), big.Word(lo >> 32), big.Word(hi), big.Word(hi >> 32),
	})
}

// scale128 multiplies a two-word value by k. Both callers have products
// below 2^128, so the high word and the carry fit together.
func scale128(hi, lo, k uint64) (uint64, uint64) {
	carry, low := bits.Mul64(lo, k)
	return hi*k + carry, low
}

// Solve returns cubic millimetres for the generated catalogue dimensions.
func Solve(params map[string]int64) *big.Int {
	n := uint64(params["n"])
	if n == 0 {
		return new(big.Int)
	}
	c, t := uint64(params["cell"]), uint64(params["thickness"])
	// All height increments are even, so the mean height is integral.
	area := t * (uint64(params["height"]) + (n-1)*(uint64(params["rise"])/2))
	slope := (2*c + t) * (3*n + 1)
	extra := 12 * c * (n + 1)

	// The effective length is n*(n+1)*(slope*(n+2)+extra)/24.
	// For n <= 10000 its numerator fits in 64 bits (below 3.1e18).
	if n <= 10000 {
		length := n * (n + 1) * (slope*(n+2) + extra) / 24
		hi, lo := bits.Mul64(length, n*area)
		return integer128(hi, lo)
	}

	// Cancel three in one of three consecutive integers. When n+2 is
	// chosen, both terms of the length bracket must be divided by three.
	x, y, z := n, n+1, n+2
	switch n % 3 {
	case 0:
		x /= 3
	case 1:
		z /= 3
		extra /= 3
	case 2:
		y /= 3
	}

	// The two factors are bounded by 1.81e37 and 3.07e38 respectively.
	ah, al := bits.Mul64(x, y)
	ah, al = scale128(ah, al, area)
	bh, bl := bits.Mul64(slope, z)
	bl, carry := bits.Add64(bl, extra, 0)
	bh, bl = scale128(bh+carry, bl, n)

	volume := new(big.Int).Mul(integer128(ah, al), integer128(bh, bl))
	return volume.Rsh(volume, 3)
}
