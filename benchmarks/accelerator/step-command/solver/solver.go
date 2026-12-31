// Package solver advances an integer schedule using the selected arithmetic.
package solver

import (
	"math/big"
	full "speedups.local/steps/engines/AS"
	small "speedups.local/steps/engines/CO"
)

func Solve(state []int64, steps [][][]int64, ticks int64) ([]*big.Int, bool) {
	if z, ok := small.Try(state, steps, ticks); ok {
		result := make([]*big.Int, len(z))
		for i, v := range z {
			result[i] = big.NewInt(v)
		}
		return result, true
	}
	return full.Advance(state, steps, ticks)
}
