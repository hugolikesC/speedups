package main

import "math/big"

// solveBT totals staffing charges for a symmetric ticket-window schedule.
func solveBT(n int64, e []any) *big.Int {
	windows := e[1].([]any)
	lower := windows[6].([]any)
	fee := e[2].([]any)
	quiet, busy, rush := num(lower, 6), num(lower, 5), num(windows, 5)
	busyExtra, rushExtra := busy-quiet, rush-busy

	// Each tier satisfies (2*x - (n-1))² <= (n-1)² + 4*c.
	// The right side is (n+1)² minus four times a threshold at most
	// the peak, so it lies between zero and 200001². Integer division
	// gives the first included slot, also the margin at the far end.
	square := (n - 1) * (n - 1)
	busyStart := (n - root(square+4*num(lower, 4))) / 2
	rushStart := (n - root(square+4*num(windows, 4))) / 2
	staffed := n*rush - 2*(busyStart*busyExtra+rushStart*rushExtra)

	// Evening starts after the midpoint, so only the right margins apply.
	evening := n + num(fee, 4)
	premium := evening*quiet + max(0, evening-busyStart)*busyExtra +
		max(0, evening-rushStart)*rushExtra
	day := num(fee, 5)
	// At most 200000 slots, 10 windows per slot and 1070 cents per window.
	return big.NewInt(staffed*day + premium*(num(fee, 6)-day))
}
