// Package expert advances a five-slot capture ring with two read meters.
package expert

import "math/big"

// A short run charges both kinds of reads before replacing the oldest slot.
func take(ring *[5]int64, schedule [][][]int64, phase, count int) (int, int64, int64) {
	a, b, c, d, e := ring[0], ring[1], ring[2], ring[3], ring[4]
	var replay, archive int64
	for range count {
		step := schedule[phase]
		rates := step[5]
		replay += rates[0]*(a+b) + rates[2]*(c+d+e)
		archive += e
		a, b, c, d, e = step[0][7], a, b, c, d
		phase++
		if phase == len(schedule) {
			phase = 0
		}
	}
	*ring = [5]int64{a, b, c, d, e}
	return phase, replay, archive
}

// All three inputs are nonnegative. Test the bound before multiplying.
func meter(dst *big.Int, base, per, cycles int64) *big.Int {
	const highest int64 = 1<<63 - 1
	if cycles == 0 || per == 0 || cycles <= (highest-base)/per {
		return dst.SetInt64(base + per*cycles)
	}
	var factor big.Int
	dst.SetInt64(cycles)
	dst.Mul(dst, factor.SetInt64(per))
	return dst.Add(dst, factor.SetInt64(base))
}

// Advance returns the five newest sizes, replay total and archive total.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	ring := [5]int64{state[0], state[1], state[2], state[3], state[4]}
	warm := min(ticks, 5)
	phase, replay, archive := take(&ring, schedule, 0, int(warm))

	// Once all five slots come from the schedule, each complete cycle
	// restores the same ring at the same phase. Take the tail first.
	p := int64(len(schedule))
	cycles, tail := (ticks-warm)/p, int((ticks-warm)%p)
	phase, partialReplay, partialArchive := take(&ring, schedule, phase, tail)
	replay += state[5] + partialReplay
	archive += state[6] + partialArchive

	var cycleReplay, cycleArchive int64
	if cycles != 0 {
		// Reuse the tail's reads to complete one cycle on a private copy.
		scratch := ring
		_, restReplay, restArchive := take(&scratch, schedule, phase, len(schedule)-tail)
		cycleReplay = partialReplay + restReplay
		cycleArchive = partialArchive + restArchive
	}

	var values [7]big.Int
	out := make([]*big.Int, 7)
	for i, blocks := range ring {
		out[i] = values[i].SetInt64(blocks)
	}
	out[5] = meter(&values[5], replay, cycleReplay, cycles)
	out[6] = meter(&values[6], archive, cycleArchive, cycles)
	return out
}
