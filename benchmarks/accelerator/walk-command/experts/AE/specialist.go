// Package expert settles merchant marker moves on harbor boards.
package expert

import "math/big"

// A proposed board has at most 80 tiles and may absorb at most 11 more.
const maxBoard = 91

// A run is a maximal stretch of consecutive tile numbers connected by
// forward arrows. Record the signed distance through its last departure.
// Negative distances mark the board's only cycle. Every other run hands
// the marker to a strictly earlier run on the same board.
func indexRun(next []int, cost []int64, x, base int, spans []int8, sums []int64) {
	first, last := x, x
	for first > 0 && next[first-1] == first {
		first--
	}
	for next[last] == last+1 {
		last++
	}
	stride := int8(1)
	if next[last] == first {
		stride = -1
	}
	var distance int8
	var sum int64
	for j := last; j >= first; j-- {
		distance += stride
		sum += cost[j]
		spans[j-base] = distance
		sums[j-base] = sum
	}
}

// Each partial path consists of at most one board and one extra lap.
// This bound permits a single machine-word calculation for ordinary coin
// values, including every lap in the supplied family of boards.
const safeLap = ((1 << 63) - 1 - 2*maxBoard*1_000_000) / 1_000_000_000_000_000

func settle(z *big.Int, partial, laps, rate int64) {
	if laps == 0 || (rate >= -safeLap && rate <= safeLap) {
		z.SetInt64(partial + laps*rate)
		return
	}
	var term big.Int
	z.SetInt64(laps)
	z.Mul(z, term.SetInt64(rate))
	z.Add(z, term.SetInt64(partial))
}

// Solve returns the final tiles and signed departure totals in query order.
// It assumes the channel layout of the harbor generator.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	m := len(queries)
	states := make([]int, m)
	amounts := make([]*big.Int, m)
	if m == 0 {
		return states, amounts
	}

	// A sparse batch visits at most m*maxBoard tiles. Reuse a scratch
	// window covering every possible board around the current start.
	size := len(next)
	sparse := m*maxBoard < size
	if sparse {
		size = min(size, 2*maxBoard-1)
	}
	spans := make([]int8, size)
	sums := make([]int64, size)
	base := 0

	// Disjoint single-word capacities allow independent results to grow.
	numbers := make([]big.Int, m)
	words := make([]big.Word, m)
	for i, q := range queries {
		x, steps := int(q[0]), q[1]
		if sparse {
			base = max(0, x-maxBoard+1)
			clear(spans)
		}
		var partial, laps, rate int64
		for steps > 0 {
			at := x - base
			if spans[at] == 0 {
				indexRun(next, cost, x, base, spans, sums)
			}
			width := int(spans[at])
			circular := width < 0
			if circular {
				width = -width
			}
			partial += sums[at]
			if steps < int64(width) {
				x += int(steps)
				partial -= sums[x-base]
				break
			}

			steps -= int64(width)
			end := x + width
			x = next[end-1]
			if circular {
				period := int64(end - x)
				laps = steps / period
				rate = sums[x-base]
				x += int(steps % period)
				partial += rate - sums[x-base]
				break
			}
		}
		states[i] = x
		z := &numbers[i]
		z.SetBits(words[i : i : i+1])
		settle(z, partial, laps, rate)
		amounts[i] = z
	}
	return states, amounts
}
