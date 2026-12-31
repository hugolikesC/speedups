// Package expert totals the five repeating shifts of a cabinet door workshop.
package expert

import "math/big"

type workshop struct {
	waiting, curing, ready, completed int64
	waitDays, readyDays               int64
}

// Advance uses the workshop's Friday-to-Monday curing continuity.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	weeks, tail := ticks/5, ticks%5
	week := workshop{state[0], state[1], state[2], state[3], state[4], state[5]}
	prefix := week
	for i := int64(0); i < min(ticks, 5); i++ {
		day := schedule[i]
		finished := day[3][6]
		week.waiting += day[0][6]
		week.ready += week.curing - finished
		week.curing = day[1][6]
		week.completed += finished
		week.waitDays += week.waiting
		week.readyDays += week.ready
		if i+1 == tail {
			prefix = week
		}
	}

	// The opening curing batch equals Friday's output. Only the two
	// queues and the counters shift between corresponding weekdays.
	dw, dr := week.waiting-state[0], week.ready-state[2]
	prefix.waiting += weeks * dw
	prefix.ready += weeks * dr
	prefix.completed += weeks * (week.completed - state[3])
	prefix.waitDays += weeks * (week.waitDays - state[4])
	prefix.readyDays += weeks * (week.readyDays - state[5])

	// Each full week k adds five copies of k times the queue change.
	// Each trailing day adds one copy of weeks times that change.
	factor := 5*(weeks-1) + 2*tail
	var scale *big.Int
	if weeks <= 1000000000 {
		// The undivided product is at most 5,000,000,003,000,000,000.
		// Each weekly queue change is between zero and three.
		weight := weeks * factor / 2
		prefix.waitDays += dw * weight
		prefix.readyDays += dr * weight
	} else if dw != 0 || dr != 0 {
		scale = new(big.Int).Mul(big.NewInt(weeks), big.NewInt(factor))
		scale.Rsh(scale, 1)
	}

	var out [6]big.Int
	out[0].SetInt64(prefix.waiting)
	out[1].SetInt64(prefix.curing)
	out[2].SetInt64(prefix.ready)
	out[3].SetInt64(prefix.completed)
	setDays(&out[4], prefix.waitDays, dw, scale)
	setDays(&out[5], prefix.readyDays, dr, scale)
	return []*big.Int{&out[0], &out[1], &out[2], &out[3], &out[4], &out[5]}
}

func setDays(dst *big.Int, base, change int64, scale *big.Int) {
	if scale == nil || change == 0 {
		dst.SetInt64(base)
		return
	}
	dst.Mul(scale, big.NewInt(change))
	dst.Add(dst, big.NewInt(base))
}
