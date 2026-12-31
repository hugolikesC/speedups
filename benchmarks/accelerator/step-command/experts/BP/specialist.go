// Package expert counts images for the five-tray inspection conveyor.
package expert

import (
	"math/big"
	"math/bits"
)

// Advance expects the conveyor generator's loads and camera program.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	a, b, c, d, e := state[0], state[1], state[2], state[3], state[4]
	top, side := state[5], state[6]
	period := len(schedule)
	repeats, tail := ticks/int64(period), int(ticks%int64(period))

	// The top view at tick j is view[j mod 5]. The side view is three
	// ticks ahead. Repeating the pattern avoids wrapping either lookup.
	view := [12]int64{a, e, d, c, b, a, e, d, c, b, a, e}
	var seen [9]int64
	phase := 0
	switch {
	case repeats == 0:
		schedule = schedule[:tail]
	case period == 5:
		for i := range 5 {
			seen[i] = repeats * view[i]
		}
	default:
		// Periods 3, 4 and 6 visit every tray at a given setting in
		// five repeats. Add the remaining zero to four rotations.
		base := (repeats / 5) * (a + b + c + d + e)
		for i := range 5 {
			seen[i] = base
		}
		for k := repeats % 5; k > 0; k-- {
			for i := range 5 {
				seen[i] += view[phase+i]
			}
			phase = (phase + period) % 5
		}
	}
	copy(seen[5:], seen[:4])

	// Each camera adds at most 5*21+1 images per tick, so even the
	// complete totals at 10^15 ticks fit int64.
	for i, step := range schedule {
		x, y, visits := seen[i], seen[i+3], repeats
		if i < tail {
			x += view[phase+i]
			y += view[phase+i+3]
			visits++
		}
		above, profile := step[5], step[6]
		top += above[0]*x + visits*above[7]
		side += profile[2]*y + visits*profile[7]
	}

	// Each position after zero looks one entry further back in the view.
	r := (phase + tail) % 5
	values := [7]int64{view[r], view[r+4], view[r+3], view[r+2], view[r+1], top, side}
	return cameraResults(values)
}

// The generator gives nonnegative counts. SetBits shares its input storage,
// so each number gets a distinct array with capacity limited to its own words.
// Store the words next to the headers and returned pointers for this call.
func cameraResults(values [7]int64) []*big.Int {
	var result struct {
		fields [7]big.Int
		words  [7][64 / bits.UintSize]big.Word
		ptrs   [7]*big.Int
	}
	for i, value := range values {
		// One word on 64-bit machines, low then high on 32-bit machines.
		for j := range result.words[i] {
			result.words[i][j] = big.Word(uint64(value) >> (j * bits.UintSize))
		}
		result.ptrs[i] = result.fields[i].SetBits(result.words[i][:])
	}
	return result.ptrs[:]
}
