package main

import "math/big"

func solveBO(n int64, e []any) *big.Int {
	charge := e[1].([]any)
	after := charge[1].([]any)[6].([]any)
	h, linear, offset := num(after, 2), num(after, 3), num(after, 4)

	// The credit falls on day ceil(n/2), always in the term for n >= 8.
	credit := num(e, 2, 5)
	// The prior-usage test at t gives excess for the first t days.
	// At most 200000*(4*200000+44) previews cost at most 7 credits each.
	final := n*(h*n+linear) + offset
	if final <= 0 {
		return big.NewInt(credit)
	}

	price := charge[2].([]any)
	change := -num(price, 4)
	early := max(0, change*(h*change+linear)+offset)
	return big.NewInt(credit + early*num(price, 5) + (final-early)*num(price, 6))
}
