package expert

import "math/big"

// Advance follows the duplex manifest. After three slots every batch on
// the floor came from the manifest, so only the five totals can drift.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	const warm = 3
	period := len(schedule)
	var cycles int64
	if ticks >= int64(warm+period) {
		cycles = (ticks - warm) / int64(period)
	}
	// Save the state at the requested phase. One additional complete
	// manifest from the warm boundary supplies all five periodic gains.
	cut := int(ticks - cycles*int64(period))
	stop := cut
	if cycles > 0 {
		stop = warm + period
	}
	var current, start, partial [8]int64
	copy(current[:], state)
	for slot := 0; slot < stop; slot++ {
		if slot == warm {
			start = current
		}
		if slot == cut {
			partial = current
		}
		phase := slot
		if phase >= period {
			phase -= period // The manifest has at least four slots.
		}
		step := schedule[phase]
		feed, ready := current[0], current[2]
		current[3] += ready
		for c := 4; c < 8; c++ {
			recipe := step[c]
			current[c] += recipe[0]*feed + recipe[2]*ready + recipe[8]
		}
		current[0], current[1], current[2] = step[0][8], feed+step[1][8], current[1]
	}
	if cycles == 0 {
		partial = current
	}

	// All generated totals and gains are nonnegative. The bounded replay
	// fits int64, but scaling a cartridge meter can exceed even 64 bits.
	const limit int64 = 1<<63 - 1
	out := make([]*big.Int, 8)
	for i, v := range partial {
		if i < 3 || cycles == 0 {
			out[i] = big.NewInt(v)
			continue
		}
		gain := current[i] - start[i]
		if gain == 0 || cycles <= (limit-v)/gain {
			out[i] = big.NewInt(v + cycles*gain)
		} else {
			var product big.Int
			product.Mul(big.NewInt(cycles), big.NewInt(gain))
			out[i] = new(big.Int).Add(&product, big.NewInt(v))
		}
	}
	return out
}
