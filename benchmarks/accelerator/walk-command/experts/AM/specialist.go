// Package expert projects paper savings for the contiguous press schedule.
package expert

import (
	"math/big"
	"math/bits"
)

// Every press has at most 640 tickets. For a rotation, head is its
// first slot and offset is the ticket's rank in service order.
// A zero width denotes a rush queue. Its head is the resume ticket
// and offset counts dispatches remaining before the rotation.
type ticket struct {
	head          int32
	width, offset uint16
}

func layout(next []int, cost []int64) ([]ticket, []int32, []int64) {
	index := make([]ticket, len(next))
	order := make([]int32, len(next))
	prefix := make([]int64, len(next)+1)
	for first := 0; first < len(next); {
		// A whole rotation or one rush queue occupies a consecutive range.
		// Starting at its minimum makes the first edge back unambiguous.
		v, end := first, first
		for {
			order[end] = int32(v)
			prefix[end+1] = prefix[end] + cost[v]
			end++
			v = next[v]
			if v <= first {
				break
			}
		}
		if v == first {
			for i := first; i < end; i++ {
				index[order[i]] = ticket{int32(first), uint16(end - first), uint16(i - first)}
			}
		} else {
			for i := first; i < end; i++ {
				index[i] = ticket{int32(v), 0, uint16(end - i)}
			}
		}
		first = end
	}
	return index, order, prefix
}

// Each fresh answer owns one private word for the common 64-bit case.
// The one-element array also limits capacity if the caller grows the sum.
type answer struct {
	sum  big.Int
	word [1]big.Word
}

func (a *answer) set(laps, lapCost, correction int64) {
	magnitude := lapCost
	if magnitude < 0 {
		magnitude = -magnitude
	}
	hi, lo := bits.Mul64(uint64(laps), uint64(magnitude))
	// A queue plus a partial rotation contributes less than 2^31
	// in magnitude, so the spare high bit covers either correction.
	if hi == 0 && lo < 1<<62 {
		value := int64(lo)
		if lapCost < 0 {
			value = -value
		}
		value += correction
		if bits.UintSize != 64 {
			a.sum.SetInt64(value)
		} else if value < 0 {
			a.word[0] = big.Word(-value)
			a.sum.SetBits(a.word[:])
			a.sum.Neg(&a.sum)
		} else if value > 0 {
			a.word[0] = big.Word(value)
			a.sum.SetBits(a.word[:])
		}
		return
	}
	var tmp big.Int
	a.sum.SetInt64(lapCost)
	a.sum.Mul(&a.sum, tmp.SetInt64(laps))
	a.sum.Add(&a.sum, tmp.SetInt64(correction))
}

// Solve takes only schedules formed from a rotation followed by zero or
// more contiguous rush queues per press. Each charge is paid on departure.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	answers := make([]answer, len(queries))
	var index []ticket
	var order []int32
	var prefix []int64
	for i, q := range queries {
		x, steps := int(q[0]), q[1]
		dst := &answers[i]
		sums[i] = &dst.sum
		if steps <= 1 {
			states[i] = x
			if steps == 1 {
				states[i] = next[x]
				dst.set(0, 0, cost[x])
			}
			continue
		}
		if index == nil {
			index, order, prefix = layout(next, cost)
		}
		entry := index[x]
		var correction int64
		if entry.width == 0 {
			remaining := int64(entry.offset)
			if steps < remaining {
				y := x + int(steps)
				states[i] = y
				dst.set(0, 0, prefix[y]-prefix[x])
				continue
			}
			correction = prefix[x+int(remaining)] - prefix[x]
			steps -= remaining
			entry = index[entry.head]
		}
		// Count crossings of the rotation origin. The prefix correction
		// can be negative when the final rank precedes the initial rank.
		first := int(entry.head)
		width := int64(entry.width)
		advanced := steps + int64(entry.offset)
		laps := advanced / width
		stop := first + int(advanced%width)
		states[i] = int(order[stop])
		correction += prefix[stop] - prefix[first+int(entry.offset)]
		dst.set(laps, prefix[first+int(width)]-prefix[first], correction)
	}
	return states, sums
}
