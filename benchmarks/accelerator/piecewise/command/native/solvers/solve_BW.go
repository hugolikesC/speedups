package main

import "math/big"

func solveBW(n int64, e []any) *big.Int {
	initial := num(e, 2, 1, 2, 1)
	half := num(e, 2, 1, 2, 2, 1)
	// Event-days in [0,t) for one copy. Even before division the
	// numerator is below 1.56e18 for t <= 200000 and half <= 96.
	prefix := func(t int64) int64 {
		return t * (t + 1) * (3*initial + 2*half*(t-1)) / 6
	}

	// Migration adds a second copy on both endpoint days.
	left, right := prefix(n/3), prefix(2*n/3+1)
	total := prefix(n) + (right - left)

	// At most 200000*(160000+96*199999)*1024 < 4e15 payload bytes.
	// The 2^64 cutoff is unreachable, so its oversized offset is never read.
	// Reuse the payload integer for the potentially much larger total.
	result := whole(e, 2, 2, 1)
	payload := result.Int64() // 480 to 1024 bytes per event
	narrow := num(e, 2, 2, 2, 5)
	if n*(initial+half*(n-1))*payload < 1<<32 {
		// At most two copies of less than 2^33 combined bytes per day.
		return result.SetInt64((payload + narrow) * total)
	}

	// The first day at or above 2^32 follows the last strict solution.
	// Here c < 0 and the discriminant is positive and below 3e16.
	a := num(e, 2, 2, 2, 2)
	b := num(e, 2, 2, 2, 3)
	c := num(e, 2, 2, 2, 4)
	first := 1 + (root(b*b-4*a*c-1)-b)/(2*a)
	before := prefix(first)
	before += max(0, min(before, right)-left)

	// At most eight bytes per entry times 5.2e17 event-days fits int64.
	medium := num(e, 2, 2, 2, 6, 5)
	index := narrow*before + medium*(total-before)
	result.Mul(result, big.NewInt(total))
	return result.Add(result, big.NewInt(index))
}
