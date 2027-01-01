package main

import "math/big"

// At a shift change t, age = (t-1-first) mod gap measures the time
// since the most recent start strictly before t. Jobs are shorter than
// the gap, so only that job can cross. Its remaining minutes are span-age
// when positive, with span = duration-1. Finishing at t costs nothing.
//
// With gap <= shift/2 <= 360 and n <= 1e6, the final minute is below
// 361 million and there are at most 500001 changes. Even rounding up one
// period adds at most 72 changes, each worth under 370 minutes. Twice
// their total and all intermediate products fit comfortably in int64.
func expertBO(p map[string]int64) *big.Int {
	n := p["n"]
	if n == 0 {
		return new(big.Int)
	}
	shift, gap, last := p["shift"], p["gap"], p["last"]
	changes := (last + (n-1)*gap) / shift
	if changes == 0 {
		return new(big.Int)
	}

	first := p["first"]
	span := last - first
	pay := span + p["notes"]
	age := shift - 1 - first
	// The generator places the first change inside job zero or one.
	if age >= gap {
		age -= gap
	}
	if changes == 1 {
		return big.NewInt(pay - age)
	}
	step := shift % gap
	if step == 0 {
		return big.NewInt(changes * (pay - age))
	}

	var total int64
	// For a handful of changes, skip the period calculation.
	if changes > 6 {
		unit := gap
		for b := step; b != 0; {
			unit, b = b, unit%b
		}
		period := gap / unit
		whole := changes / period
		changes %= period
		if changes*2 > period {
			whole++
			changes -= period
		}
		if whole > 0 {
			// A period visits each age congruent to the initial age
			// modulo the gcd once. Below span the fees decrease by unit.
			low := age % unit
			hits := (span + unit - 1 - low) / unit
			total = whole * hits * (2*(pay-low) - (hits-1)*unit) / 2
		}
	}

	// Add a prefix, or walk backwards from the period boundary to
	// subtract a shorter suffix. Each step needs at most one wrap.
	for ; changes > 0; changes-- {
		if age < span {
			total += pay - age
		}
		age += step
		if age >= gap {
			age -= gap
		}
	}
	for ; changes < 0; changes++ {
		age -= step
		if age < 0 {
			age += gap
		}
		if age < span {
			total -= pay - age
		}
	}
	return big.NewInt(total)
}
