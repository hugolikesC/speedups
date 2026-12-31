package expert

import "math/big"

type layout struct {
	lanes, pitch, gap int64
}

func paperTotal(base, small, wide, smallPitch, widePitch, ticks int64) *big.Int {
	// Prior feed plus the paper for opening stock is at most 85,963 mm.
	// Each tick brings at most 319 small and 151 wide repeats.
	const initial = 1111 + (305+611)*45 + (157+275)*101
	const perTick = 319*45 + 151*101 + 1323
	if ticks <= (1<<63-1-initial)/perTick {
		return big.NewInt(base + small*smallPitch + wide*widePitch)
	}
	total := big.NewInt(base)
	var batch big.Int
	batch.Mul(big.NewInt(small), big.NewInt(smallPitch))
	total.Add(total, &batch)
	batch.Mul(big.NewInt(wide), big.NewInt(widePitch))
	return total.Add(total, &batch)
}

// Advance counts all arriving stock, then removes the unprinted queues.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	period := int64(len(schedule))
	copies, phase := ticks/period, int(ticks%period)
	// Traverse the final sheet in time order. After the wrap, each
	// position also occurred once in the unfinished sheet.
	index, visits := phase, len(schedule)
	if copies == 0 {
		index, visits, copies = 0, phase, 1
	}
	pending := [2]int64{state[0], state[1]}
	stock := pending
	var press [2]layout
	var strips int64
	for range visits {
		if index == len(schedule) {
			index = 0
			copies++
		}
		run := schedule[index]
		index++
		active := run[0][0]
		press[active] = layout{run[2][active], run[3][active], run[4][active]}
		small, wide := run[0][5], run[1][5]
		stock[0] += copies * small
		stock[1] += copies * wide
		strips += copies * run[3][5]

		// A cutoff removes old stock before new requests arrive.
		pending[active] = 0
		pending[0] += small
		pending[1] += wide
	}
	small, wide := stock[0]-pending[0], stock[1]-pending[1]
	s, w := press[0], press[1]
	// Even at 10^15 ticks these totals fit. Only paper may need more bits.
	labels := state[2] + small*s.lanes + wide*w.lanes
	waste := state[4] + strips + small*s.gap + wide*w.gap
	paper := paperTotal(state[3]+strips, small, wide, s.pitch, w.pitch, ticks)
	return []*big.Int{
		big.NewInt(pending[0]), big.NewInt(pending[1]),
		big.NewInt(labels), paper, big.NewInt(waste),
	}
}
