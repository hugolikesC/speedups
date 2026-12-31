// Package expert advances the two-frame conveyor camera schedule.
package expert

import "math/big"

// cameraBatch counts fresh arrivals and their event-seconds up to a shutter.
// Only the last step writes its arrivals directly into the frame.
func cameraBatch(steps [][][]int64) (count, wait int64) {
	last := len(steps) - 1
	for _, step := range steps[:last] {
		count += step[1][6]
		wait += count
	}
	count += steps[last][3][6]
	return count, wait + count
}

// Advance assumes two shutter events per period, the second at the end.
// The generator caps arrivals at 23 per second and waiting at six seconds
// per new event. Even the delay total fits int64 through 10^15 seconds.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	frames, pending, age := state[0], state[1], state[2]
	last, tagged, delay := state[3], state[4], state[5]

	period := int64(len(schedule))
	if ticks >= period {
		cycles := ticks / period
		ticks -= cycles * period
		busy := 2
		for schedule[busy-1][0][6] == 0 {
			busy++
		}
		first, firstWait := cameraBatch(schedule[:busy])
		second, secondWait := cameraBatch(schedule[busy:])

		// Only the first exposure inherits the initial backlog.
		frames += 2 * cycles
		tagged += pending + cycles*(first+second)
		delay += age + int64(busy)*pending + cycles*(firstWait+secondWait)
		last = second
		pending, age = 0, 0
	}

	// Before a full period the original pending counters are still live.
	for _, step := range schedule[:ticks] {
		if step[0][6] == 0 {
			pending += step[1][6]
			age += pending
			continue
		}
		frames++
		last = pending + step[3][6]
		tagged += last
		delay += age + last
		pending, age = 0, 0
	}

	return []*big.Int{
		big.NewInt(frames), big.NewInt(pending), big.NewInt(age),
		big.NewInt(last), big.NewInt(tagged), big.NewInt(delay),
	}
}
