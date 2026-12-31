// Package expert totals signed rendering deviations for contiguous display clips.
package expert

import (
	"math/big"
	"math/bits"
)

// A run ends just after the first frame whose successor is not its neighbour.
// An exclusive end in 1..200000 fits in 18 bits. Even a full archive sum
// has magnitude at most 2e11, leaving ample room above the low 18 bits.
const endBits = 18
const endMask = (1 << endBits) - 1

type archive struct {
	next []int
	cost []int64
	run  []int64
}

// extend fills only missing entries from start to the next jump or known
// suffix. A zero word is vacant even when the actual remaining cost is zero.
func (a *archive) extend(start int) int64 {
	i := start
	for a.next[i] == i+1 && a.run[i+1] == 0 {
		i++
	}
	word := int64(i + 1)
	if a.next[i] == i+1 {
		word = a.run[i+1]
	}
	for ; i >= start; i-- {
		word += a.cost[i] << endBits
		a.run[i] = word
	}
	return word
}

// resolve returns the next frame and the terms laps*cycle + delta.
func (a *archive) resolve(x int, t int64) (int, int64, int64, int64) {
	var paid int64
	for {
		entry := a.run[x]
		if entry == 0 {
			entry = a.extend(x)
		}
		limit := int(entry & endMask)
		distance := int64(limit - x)
		paid += entry >> endBits
		if t < distance {
			y := x + int(t)
			return y, 0, 0, paid - (a.run[y] >> endBits)
		}
		t -= distance
		x = a.next[limit-1]
		if t == 0 {
			return x, 0, 0, paid
		}
		if x > limit {
			// The first title skips the alternate and enters the shared reveal.
			continue
		}

		// The backward edge starts an uninterrupted repeating suffix.
		// A start inside the loop can leave the loop's beginning unindexed.
		whole := a.run[x]
		if whole == 0 {
			whole = a.extend(x)
		}
		period := int64(limit - x)
		laps := t / period
		y := x + int(t-laps*period)
		// A partial lap is one full lap minus the unvisited suffix.
		return y, laps + 1, whole >> endBits, paid - (a.run[y] >> endBits)
	}
}

// Each big integer gets separate writable digits, including duplicate answers.
type amount struct {
	value big.Int
	words [128 / bits.UintSize]big.Word
}

func (a *amount) set(laps, cycle, delta int64) *big.Int {
	// The product fits in 128 bits. Negating the small signed terms is safe.
	neg := cycle < 0
	if neg {
		cycle, delta = -cycle, -delta
	}
	hi, lo := bits.Mul64(uint64(laps), uint64(cycle))
	if delta >= 0 {
		low, carry := bits.Add64(lo, uint64(delta), 0)
		lo, hi = low, hi+carry
	} else if sub := uint64(-delta); hi == 0 && lo < sub {
		lo = sub - lo
		neg = !neg
	} else {
		low, borrow := bits.Sub64(lo, sub, 0)
		lo, hi = low, hi-borrow
	}

	a.words[0] = big.Word(lo)
	a.words[len(a.words)/2] = big.Word(hi)
	if bits.UintSize == 32 {
		a.words[1] = big.Word(lo >> 32)
		a.words[len(a.words)-1] = big.Word(hi >> 32)
	}
	z := a.value.SetBits(a.words[:])
	if neg {
		z.Neg(z)
	}
	return z
}

// Solve preserves query order and charges each frame before its transition.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	storage := make([]amount, len(queries))
	a := archive{next: next, cost: cost}
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		switch {
		case t == 0:
			states[i] = x
			totals[i] = &storage[i].value
		case t == 1 || next[x] == x:
			states[i] = next[x]
			totals[i] = storage[i].set(t, cost[x], 0)
		default:
			if a.run == nil {
				a.run = make([]int64, len(next))
			}
			y, laps, cycle, delta := a.resolve(x, t)
			states[i] = y
			totals[i] = storage[i].set(laps, cycle, delta)
		}
	}
	return states, totals
}
