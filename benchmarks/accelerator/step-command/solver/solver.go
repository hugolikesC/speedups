// Package solver selects bounded exact arithmetic for one update task.
package solver

import (
	"math/big"
	full "speedups.local/steps/engines/AA"
	fast "speedups.local/steps/engines/BT"
)

func Solve(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	if small, ok := fast.Try(state, schedule, ticks); ok {
		result := make([]*big.Int, len(small))
		for i, v := range small {
			result[i] = big.NewInt(v)
		}
		return result, true
	}
	return full.Advance(state, schedule, ticks)
}
