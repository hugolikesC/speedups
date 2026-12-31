// Package expert advances the four-phase two-colour granule blending schedule.
package expert

import "math/big"

// Advance assumes the generator's row layout, calibration ranges and tick bound.
// The last three fields measure bagged grams, imbalance and waiting gram-ticks.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	light, dark, mixer, receiver := state[0], state[1], state[2], state[3]
	bagged, imbalance, wait := state[4], state[5], state[6]
	bulk, trim, first, second := schedule[0], schedule[1], schedule[2], schedule[3]
	cycles, tail := ticks/4, ticks%4

	if cycles != 0 {
		preload, ratio := second[0][7], second[5][1]
		lightDose := preload + bulk[0][7] + trim[0][7]
		trimmedDark := bulk[1][7] + trim[1][7]
		darkDose := trimmedDark + first[1][7]
		batch := lightDose + darkDose
		extra := light - preload

		// The first drain bags the initial receiver and mixer contents.
		// Every later drain bags the previous batch, never the current one.
		bagged += receiver + mixer
		if cycles == 1 {
			mixer = batch + extra + dark
		} else {
			bagged += (cycles-1)*batch + extra + dark
			mixer = batch
		}

		// Count hopper contents just before each of the four transfers.
		// Per cycle at most 25932 gram-ticks times at most 250 trillion
		// cycles, with at most 153 extra gram-ticks from the initial stock.
		perCycle := preload + (preload + bulk[0][7] + bulk[1][7]) +
			(lightDose + trimmedDark) + darkDose
		wait += cycles*perCycle + 3*extra + 4*dark
		imbalance += cycles*(ratio*darkDose-lightDose) + ratio*dark - extra
		light, dark, receiver = preload, 0, 0
	}

	// A partial cycle can start either from the input or from a full reset.
	if tail >= 1 {
		wait += light + dark
		light += bulk[0][7]
		dark += bulk[1][7]
	}
	if tail >= 2 {
		wait += light + dark
		light += trim[0][7]
		dark += trim[1][7]
		receiver, mixer = receiver+mixer, 0
	}
	if tail == 3 {
		wait += light + dark
		mixer, light = light, 0
		dark += first[1][7]
		bagged, receiver = bagged+receiver, 0
	}

	// Each result has its own receiver, including zero-valued fields.
	var result [7]big.Int
	return []*big.Int{
		result[0].SetInt64(light),
		result[1].SetInt64(dark),
		result[2].SetInt64(mixer),
		result[3].SetInt64(receiver),
		result[4].SetInt64(bagged),
		result[5].SetInt64(imbalance),
		result[6].SetInt64(wait),
	}
}
