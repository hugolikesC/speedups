// Package expert advances the three rotating museum racks.
package expert

import (
	"math/big"
	"math/bits"
)

// Advance uses the four tour variants and the three-station rack rotation.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	a, b, c := state[0], state[1], state[2]
	usedA, usedB, usedC := state[3], state[4], state[5]
	maps, models := state[6], state[7]

	// In twelve slots each rack hears each clip once at each gallery.
	// Even 10^15 charges of 24*222 seconds plus prior usage fit int64.
	if blocks := ticks / 12; blocks != 0 {
		var first, second int64
		for _, step := range schedule {
			first += step[4][0]
			second += step[5][1]
		}
		perRack := blocks * (first + second)
		usedA += a * perRack
		usedB += b * perRack
		usedC += c * perRack
		all := blocks * (a + b + c)
		maps += all * first
		models += all * second
	}

	// Both phases restart at zero. Charge before moving the racks.
	tail := ticks % 12
	for i := int64(0); i < tail; i++ {
		step := schedule[i%4]
		first, second := a*step[4][0], b*step[5][1]
		maps += first
		models += second
		usedA, usedB, usedC = usedC, usedA+first, usedB+second
		a, b, c = c, a, b
	}

	// Give each returned integer its own storage. On 64-bit targets one
	// word holds any nonnegative total. Limit capacity to isolate fields.
	result := new(struct {
		refs   [8]*big.Int
		fields [8]big.Int
		words  [8]big.Word
	})
	for i, v := range [...]int64{a, b, c, usedA, usedB, usedC, maps, models} {
		if bits.UintSize == 64 && v >= 0 {
			result.words[i] = big.Word(v)
			result.refs[i] = result.fields[i].SetBits(result.words[i : i+1 : i+1])
		} else {
			result.refs[i] = result.fields[i].SetInt64(v)
		}
	}
	return result.refs[:]
}
