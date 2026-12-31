// Package expert totals moves through consecutive stencil punch programs.
package expert

import "math/big"

// A run ends just before a jump to the datum or the final registration mark.
type run struct {
	end int   // exclusive
	sum int64 // all departures from this state to the end of its run
}

func indexRuns(next []int, cost []int64) []run {
	runs := make([]run, len(next))
	var tail run
	for x := len(next) - 1; x >= 0; x-- {
		if next[x] != x+1 {
			tail = run{end: x + 1}
		}
		tail.sum += cost[x]
		runs[x] = tail
	}
	return runs
}

// Give each result its own initial limbs. Larger values can grow normally.
type answer struct {
	value big.Int
	words [2]big.Word
}

// Solve handles the repeating punch route and both optional approaches.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	cells := make([]answer, len(queries))
	var runs []run
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		z := &cells[i].value
		totals[i] = z
		if t == 0 {
			states[i] = x
			continue
		}
		if runs == nil {
			runs = indexRuns(next, cost)
		}
		z.SetBits(cells[i].words[:])
		first := runs[x]
		distance := int64(first.end - x)
		if t < distance {
			x += int(t)
			states[i] = x
			z.SetInt64(first.sum - runs[x].sum)
			continue
		}

		// A restart lands on the last mark. Every other run lands at home.
		partial := first.sum
		t -= distance
		x = next[first.end-1]
		if t > 0 && next[x] < x {
			partial += cost[x]
			x = next[x]
			t--
		}
		if t == 0 {
			states[i] = x
			z.SetInt64(partial)
			continue
		}

		// At the datum, each full lap is an entire consecutive run.
		lap := runs[x]
		length := int64(lap.end - x)
		turns := t / length
		x += int(t % length)
		states[i] = x
		partial += lap.sum - runs[x].sum
		if turns == 0 || lap.sum == 0 {
			z.SetInt64(partial)
		} else {
			z.Mul(big.NewInt(turns), big.NewInt(lap.sum))
			z.Add(z, big.NewInt(partial))
		}
	}
	return states, totals
}
