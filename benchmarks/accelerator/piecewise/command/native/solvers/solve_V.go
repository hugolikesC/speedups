package main

import "math/big"

func solveV(n int64, e []any) *big.Int {
	power, tariff := e[1].([]any), e[2].([]any)
	hours, rate := tariff[1].([]any), tariff[2].([]any)
	kw, count := num(power, 1), num(power, 2, 6)
	normal, base := num(hours, 5), num(rate, 6)
	extra, premium := num(hours, 6)-normal, num(rate, 5)-base

	// The discriminant is the squared distance between inclusive dates.
	// Their sum is below 400000. Return an exclusive upper bound.
	window := func(rule []any) (int64, int64) {
		sum := -num(rule, 3)
		span := root(sum*sum - 4*num(rule, 4))
		start := (sum - span) / 2
		return start, start + span + 1
	}
	// Each night adds one more bank until all are active.
	banksBefore := func(stop int64) int64 {
		k := min(stop, count)
		return k * (2*stop - k + 1) / 2
	}
	f, g := window(hours)
	a, b := window(rate)
	// The generated dates guarantee f <= a < g <= b, even after rounding.
	toWinter, throughFestival := banksBefore(a), banksBefore(g)
	winter := banksBefore(b) - toWinter
	festival := throughFestival - banksBefore(f)
	both := throughFestival - toWinter
	regular := normal * (base*banksBefore(n) + premium*winter)
	extended := extra * (base*festival + premium*both)
	// At most 200000 nights at 3 kW per bank, 12 banks, 9 hours and 31 cents.
	return big.NewInt(kw * (regular + extended))
}
