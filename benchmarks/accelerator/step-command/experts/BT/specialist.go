package expert

import "math/big"

// Advance returns the four fade settings and cumulative millijoules for
// the two-bank generator. Its initial rates and phases close every period.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	period := int64(len(schedule))
	turns, tail := ticks/period, ticks%period
	warm, wr, cool, cr := state[0], state[1], state[2], state[3]

	// Whole periods leave all four settings unchanged. Play the prefix
	// once to get the final settings and its contribution to the meter.
	var watts int64
	for _, step := range schedule[:tail] {
		wr += step[1][5]
		cr += step[3][5]
		warm += wr
		cool += cr
		watts += warm + cool
	}
	prefix := 250 * watts
	base := state[4] + prefix

	var cycle int64
	if turns != 0 {
		// Complete this same period using only combined values. The
		// meter row's offset is 250 times the sum of both rate changes.
		cycle = prefix
		level := 250 * (warm + cool)
		rate := 250 * (wr + cr)
		for _, step := range schedule[tail:] {
			rate += step[4][5]
			level += rate
			cycle += level
		}
	}

	// Maximum simultaneous power is 210 + 165 W. Reserve the full
	// allowed initial counter magnitude even though presets start at zero.
	const safeTicks = ((1 << 63) - 1 - 1000000) / (375 * 250)
	var energy *big.Int
	if ticks <= safeTicks {
		energy = big.NewInt(base + turns*cycle)
	} else {
		energy = new(big.Int).Mul(big.NewInt(turns), big.NewInt(cycle))
		energy.Add(energy, big.NewInt(base))
	}
	return []*big.Int{big.NewInt(warm), big.NewInt(wr), big.NewInt(cool), big.NewInt(cr), energy}
}
