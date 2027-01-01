package main

import "math/big"

// solveAY totals family pool renewals for up to 200000 invoices.
// Each costs at most 6*6400 + 2000 cents, so the sum fits in int64.
func solveAY(n int64, e []any) *big.Int {
	passes := num(e, 1, 1)
	early := -num(e, 1, 2, 4)
	reduced := num(e, 1, 2, 5)
	if n <= early {
		return big.NewInt(n * passes * reduced)
	}
	tickets := passes * (early*reduced + (n-early)*num(e, 1, 2, 6))

	// The deadline is fee-free. Each later invoice pays one fee per family.
	late := n + num(e, 2, 4) - 1
	if late <= 0 {
		return big.NewInt(tickets)
	}
	half := num(e, 2, 6, 2)
	ceiling := num(e, 2, 6, 6)

	// Below the cap, d*(d+1) <= bound, so (2*d+1)^2 <= 4*bound+1.
	// The generator gives bound <= 399 and thus k <= 19.
	bound := (ceiling - 1) / half
	k := min(late, (root(4*bound+1)-1)/2)
	// Summing d*(d+1) from 1 through k gives k*(k+1)*(k+2)/3.
	accrued := half * k * (k + 1) * (k + 2) / 3
	return big.NewInt(tickets + accrued + (late-k)*ceiling)
}
