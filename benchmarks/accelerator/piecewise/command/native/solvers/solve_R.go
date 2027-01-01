package main

import "math/big"

// solveR prices the three meter bands and applies the last day's invoice.
func solveR(n int64, e []any) *big.Int {
	rate := e[1].([]any)[2].([]any)
	later := rate[6].([]any)
	b := num(rate, 3)

	// A day x stays below a threshold while (2*x+b)^2 <= b*b-4*c-1.
	// Both offsets c are negative, so the divisions have nonnegative inputs.
	base := b*b - 1
	first := (root(base-4*num(rate, 4))-b)/2 + 1
	second := (root(base-4*num(later, 4))-b)/2 + 1

	// Twice the meter at day x is x*(x+b). With b <= 99 and n <= 200000,
	// even the full doubled volume at the highest rate of 20 is below 10^12.
	warranty := first * (first + b)
	throughStandard := second * (second + b)
	twice := warranty * num(rate, 5)
	twice += (throughStandard - warranty) * num(later, 6)
	twice += (n*(n+b) - throughStandard) * num(later, 5)
	return big.NewInt(twice/2 + num(e, 2, 5))
}
