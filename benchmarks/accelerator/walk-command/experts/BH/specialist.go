// Package expert computes departure totals on contiguous vehicle tours.
package expert

import (
	"math/big"
	"math/bits"
)

// A van has at most 34 calls, one loading stage and one absorbed spare.
const maxStops = 36

type route struct {
	first, limit int
	prefix       [maxStops + 1]int64
	cycle        int64
	small        bool
}

// load receives a circuit state after all yard and inspection departures.
func (r *route) load(x int, next []int, cost []int64) {
	for x > 0 && next[x-1] == x {
		x--
	}
	r.first = x
	var total int64
	for i := x; ; i++ {
		total += cost[i]
		r.prefix[i-x+1] = total
		if next[i] == x {
			r.limit = i + 1
			break
		}
	}
	r.cycle = total
	// At most 10^15 + 35 positions including the start offset. Even
	// after adding a signed prefix difference and two transfers, this
	// bound leaves the product and sum within a signed 64-bit integer.
	bound := 9000 * int64(r.limit-x)
	r.small = total >= -bound && total <= bound
}

// Each answer has its own word for ordinary nonnegative elapsed seconds.
type answer struct {
	sum  big.Int
	word [1]big.Word
}

func (a *answer) set(v int64) *big.Int {
	if bits.UintSize == 64 && v >= 0 {
		a.word[0] = big.Word(v)
		return a.sum.SetBits(a.word[:])
	}
	return a.sum.SetInt64(v)
}

// Solve returns the pending state and exact elapsed seconds in request order.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	cells := make([]answer, len(queries))
	var r route
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		var extra int64

		// Only transfers point backward without a preceding circuit edge
		// into x. The first comparison also protects the x-1 subscript.
		for t > 0 && next[x] < x && next[x-1] != x {
			extra += cost[x]
			x = next[x]
			t--
		}
		if t <= 1 {
			if t == 1 {
				extra += cost[x]
				x = next[x]
			}
			states[i], totals[i] = x, cells[i].set(extra)
			continue
		}

		if x < r.first || x >= r.limit {
			r.load(x, next, cost)
		}
		from := x - r.first
		span := t + int64(from)
		width := int64(r.limit - r.first)
		laps := span / width
		to := int(span - laps*width)
		states[i] = r.first + to
		extra += r.prefix[to] - r.prefix[from]
		if r.small {
			totals[i] = cells[i].set(laps*r.cycle + extra)
		} else {
			var part big.Int
			z := &cells[i].sum
			z.SetInt64(laps)
			z.Mul(z, part.SetInt64(r.cycle))
			totals[i] = z.Add(z, part.SetInt64(extra))
		}
	}
	return states, totals
}
