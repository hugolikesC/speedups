// Package expert totals the travel time of two-stop picking trips.
package expert

import (
	"math/big"
	"math/bits"
)

// Solve returns a fresh total in milliseconds for the warehouse generator.
func Solve(params map[string]int64) *big.Int {
	n := params["n"]
	if n < 2 {
		return new(big.Int)
	}
	empty, single, full := params["empty"], params["single"], params["full"]
	pitch := params["pitch"]
	base := (empty+full)*params["lead"] + (single+full)*pitch + 2*params["handoff"]
	extra := (empty + single + 2*full) * pitch

	// One base charge per pair and one extra charge per triple.
	// base <= 53000 and extra <= 29750, so factor < 2^55.
	factor := 3*base + (n-2)*extra
	if n <= 1<<16 {
		// Here factor < 2^31 and n*(n-1) < 2^32.
		return big.NewInt(n * (n - 1) * factor / 6)
	}

	// Rates are multiples of ten, so factor is even. Remove the
	// remaining divisor three from whichever factor contains it.
	a, b := n, n-1
	factor /= 2
	switch n % 3 {
	case 0:
		a /= 3
	case 1:
		b /= 3
	default:
		// n-2 and 3*base are both divisible by three.
		factor /= 3
	}

	if bits.UintSize == 32 {
		var term big.Int
		total := big.NewInt(a)
		total.Mul(total, term.SetInt64(b))
		return total.Mul(total, term.SetInt64(factor))
	}

	// Form the full product in three words, carrying the high half of
	// each multiplication. The result is below 2^132, so top+carry fits.
	upper, lower := bits.Mul64(uint64(a), uint64(b))
	cross, low := bits.Mul64(lower, uint64(factor))
	top, middle := bits.Mul64(upper, uint64(factor))
	middle, carry := bits.Add64(middle, cross, 0)
	return new(big.Int).SetBits([]big.Word{big.Word(low), big.Word(middle), big.Word(top + carry)})
}
