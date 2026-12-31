// Package expert advances the balanced video cadences of the subtitle workload.
package expert

import "math/big"

// Advance assumes the clocks start aligned and the subtitle includes its delay.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	frameTicks := schedule[0][2][0]
	refreshTicks := schedule[0][3][1]
	refresh, total := state[1], state[3]
	gap := refresh*refreshTicks - state[2]
	period := int64(len(schedule))
	cycles, tail := ticks/period, int(ticks%period)

	// At a given phase, every cycle has the same gap before the hold.
	// Each gap is bounded by 5760 + 2*900. Even 10^15 samples fit int64.
	for i, step := range schedule {
		uses := cycles
		if i < tail {
			uses++
		} else if cycles == 0 {
			break
		}
		hold := step[1][4]
		total += uses * gap
		refresh += uses * hold
		gap += hold*refreshTicks - frameTicks
	}

	return []*big.Int{
		big.NewInt(state[0] + ticks),
		big.NewInt(refresh),
		big.NewInt(state[2] + ticks*frameTicks),
		big.NewInt(total),
	}
}
