// Package expert forecasts trolley trips on consecutive shelving rounds.
package expert

import "math/big"

// A desk's entry describes one complete round. For any other stop, the
// entry ends at the first arrival at its own desk.
type toDesk struct {
	seconds int32
	moves   uint16
	offset  uint16
}

// Each answer has a private word alongside its integer. SetBits can keep
// that storage for ordinary elapsed times without an allocation per reply.
type answer struct {
	total big.Int
	word  [1]big.Word
}

func (a *answer) setSeconds(v int64) {
	if v >= 0 && int64(big.Word(v)) == v {
		a.word[0] = big.Word(v)
		a.total.SetBits(a.word[:])
	} else {
		a.total.SetInt64(v)
	}
}

// Fill a section prefix through the end of the requested run. Existing
// prefixes always end at a turn, so no run needs to be scanned twice.
func indexRun(index []toDesk, next []int, cost []int64, start int) {
	end := start
	for next[end] == end+1 {
		end++
	}
	desk := next[end]
	if next[desk] < desk {
		// This turn leads to the lift, one move short of the desk.
		desk = next[desk]
	}
	var moves uint16
	var seconds int32
	for i := end; i >= desk && index[i].moves == 0; i-- {
		if next[i] != i+1 {
			moves, seconds = 0, 0
			if next[i] != desk {
				moves, seconds = 1, int32(cost[next[i]])
			}
		}
		moves++
		seconds += int32(cost[i])
		index[i] = toDesk{seconds, moves, uint16(i - desk)}
	}
}

// Solve assumes the numbered desk, shelving, lift and intake arrangement.
// Costs may be signed. Each result owns its own mutable integer.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	stops := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	values := make([]answer, len(queries))
	var index []toDesk
	var factor, addend big.Int

	for i, query := range queries {
		x, t := int(query[0]), query[1]
		out := &values[i]
		totals[i] = &out.total
		if t == 0 {
			stops[i] = x
			continue
		}
		if t == 1 {
			stops[i] = next[x]
			out.setSeconds(cost[x])
			continue
		}

		if index == nil {
			index = make([]toDesk, len(next))
		}
		if index[x].moves == 0 {
			indexRun(index, next, cost, x)
		}
		start := index[x]
		if t < int64(start.moves) {
			// The last edge alone can jump to a lift before the desk.
			stop := next[x+int(t)-1]
			stops[i] = stop
			out.setSeconds(int64(start.seconds) - int64(index[stop].seconds))
			continue
		}

		desk := x - int(start.offset)
		round := index[desk]
		length, charge := int64(round.moves), int64(round.seconds)
		remaining := t - int64(start.moves)
		laps := remaining / length
		stop := desk + int(remaining-laps*length)
		stops[i] = stop
		base := int64(start.seconds) + charge - int64(index[stop].seconds)

		// Generated costs never exceed 90 seconds. Also handle larger signed
		// costs on these routes without multiplying outside the int64 range.
		if laps == 0 || (-90*length <= charge && charge <= 90*length) {
			out.setSeconds(base + laps*charge)
		} else {
			z := &out.total
			z.SetInt64(laps)
			z.Mul(z, factor.SetInt64(charge))
			z.Add(z, addend.SetInt64(base))
		}
	}
	return stops, totals
}
