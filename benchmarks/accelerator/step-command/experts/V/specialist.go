// Package expert projects the seven counters of a batch label printer.
package expert

import "math/big"

// The largest job has 30 cartons of 24 items. Firings dominate both
// distance increments. Reserve space for each initial meter reading.
const maxFirings = 30*24*19000 + 30*38000 + 12000
const smallMeterTicks = ((1 << 63) - 1 - 1000000) / maxFirings

// Advance expects the printer's fixed pitch and one-batch scanner queue.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	var fields [7]big.Int
	out := make([]*big.Int, len(fields))
	for i := range fields {
		out[i] = &fields[i]
	}
	if ticks == 0 {
		for i, v := range state {
			out[i].SetInt64(v)
		}
		return out
	}

	// Printing the initial queue brings completed counts up to the
	// starting registrations. The next scan has not yet been printed.
	items, cartons := state[0], state[1]
	first := schedule[0]
	rates := first[6]
	fixedDots := state[6] + (items-state[2])*rates[0] + (cartons-state[3])*rates[1] + rates[7]

	period := len(schedule)
	cycles := (ticks - 1) / int64(period)
	tail := int((ticks - 1) % int64(period))
	visits := period
	if cycles == 0 {
		visits = tail
	}
	var cycleDots int64
	for i, arrival := range schedule[:visits] {
		// Batch i uses the design active at its printing one tick later.
		next := i + 1
		if next == period {
			next = 0
		}
		row := schedule[next][6]
		units, boxes := arrival[0][7], arrival[1][7]
		dots := units*row[0] + boxes*row[1] + row[7]
		cycleDots += dots
		copies := cycles
		if i < tail {
			copies++
			fixedDots += dots
		}
		items += copies * units
		cartons += copies * boxes
	}

	queued := schedule[tail]
	out[0].SetInt64(items + queued[0][7])
	out[1].SetInt64(cartons + queued[1][7])
	out[2].SetInt64(items)
	out[3].SetInt64(cartons)

	// At most 751 labels and 24 mm of extra travel per tick.
	labels := items - state[2] + cartons - state[3] + ticks
	pitch := first[4][0]
	extra := ticks * (first[5][7] - pitch)
	if ticks <= smallMeterTicks {
		feed := labels * pitch
		out[4].SetInt64(state[4] + feed)
		out[5].SetInt64(state[5] + feed + extra)
		out[6].SetInt64(fixedDots + cycles*cycleDots)
	} else {
		out[4].Mul(big.NewInt(labels), big.NewInt(pitch))
		out[4].Add(out[4], big.NewInt(state[4]))
		out[5].Add(out[4], big.NewInt(state[5]-state[4]+extra))
		out[6].Mul(big.NewInt(cycles), big.NewInt(cycleDots))
		out[6].Add(out[6], big.NewInt(fixedDots))
	}
	return out
}
