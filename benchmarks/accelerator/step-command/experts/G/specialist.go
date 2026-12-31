// Package expert advances a four-cue camera dolly on a horizontal conveyor.
package expert

import "math/big"

// Advance returns x, y, vx and vy for the paired ramps of this dolly.
// The schedule must use the generator's opposite velocity marks and durations.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	x, y, vx, vy := state[0], state[1], state[2], state[3]

	// Every lap restores velocity and only translates x. Apply that
	// translation last so the unfinished lap always fits in int64.
	for _, cue := range schedule[:ticks%4] {
		frames := cue[0][2]
		x += frames*vx + cue[0][4]
		y += frames*vy + cue[1][4]
		vx += cue[2][4]
		vy += cue[3][4]
	}

	var result [4]big.Int
	laps := ticks / 4
	var drift int64
	if laps != 0 {
		first, second := schedule[0], schedule[1]
		halfFrames := first[0][2] + second[0][2]
		// Initial and opposite horizontal velocities sum to twice belt speed.
		twiceBelt := 2*state[2] + first[2][4] + second[2][4]
		drift = halfFrames * twiceBelt
	}

	// Up to 240 frames per lap at a belt speed of 1500. The prefix
	// covers at most 180 frames at speed 8500 from an origin within 400000.
	const maxDrift = 240 * 1500
	const maxPrefix = 400000 + 180*8500
	const safeLaps = (1<<63 - 1 - maxPrefix) / maxDrift
	if laps <= safeLaps {
		result[0].SetInt64(x + laps*drift)
	} else {
		result[0].Mul(big.NewInt(laps), big.NewInt(drift))
		result[0].Add(&result[0], big.NewInt(x))
	}
	result[1].SetInt64(y)
	result[2].SetInt64(vx)
	result[3].SetInt64(vy)
	return []*big.Int{&result[0], &result[1], &result[2], &result[3]}
}
