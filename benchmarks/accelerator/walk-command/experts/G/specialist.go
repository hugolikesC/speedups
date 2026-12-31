// Package expert answers cinema playlist queries with signed timing drift.
package expert

import (
	"math/big"
	"math/bits"
)

const (
	maxRotation = 120
	maxPath     = maxRotation + 5 + 4 // one sponsor break and one welcome
)

// Each consecutive run has at most 120 cards, so even costs of one
// million per card fit in a signed 32-bit suffix sum. Stop is exclusive.
type suffix struct {
	stop  int32
	drift int32
}

func indexRuns(next []int, cost []int64) []suffix {
	runs := make([]suffix, len(next))
	var s suffix
	for i := len(next) - 1; i >= 0; i-- {
		if next[i] != i+1 {
			s = suffix{stop: int32(i + 1)}
		}
		s.drift += int32(cost[i])
		runs[i] = s
	}
	return runs
}

// Drift outside the product covers less than two rotations and both
// leads. Reserve one sign bit and another bit for that adjustment.
func finish(dst *big.Int, extra, lap, count int64) {
	magnitude := lap
	if magnitude < 0 {
		magnitude = -magnitude
	}
	hi, lo := bits.Mul64(uint64(magnitude), uint64(count))
	if hi == 0 && lo < 1<<62 {
		amount := int64(lo)
		if lap < 0 {
			amount = -amount
		}
		dst.SetInt64(amount + extra)
		return
	}
	var tmp big.Int
	dst.SetInt64(lap)
	dst.Mul(dst, tmp.SetInt64(count))
	dst.Add(dst, tmp.SetInt64(extra))
}

func indexed(next []int, runs []suffix, x int, t int64, dst *big.Int) int {
	var total int64
	for {
		run := runs[x]
		left := int64(int(run.stop) - x)
		if t < left {
			x += int(t)
			dst.SetInt64(total + int64(run.drift-runs[x].drift))
			return x
		}
		total += int64(run.drift)
		t -= left
		x = next[run.stop-1]
		head := runs[x]
		if head.stop == run.stop {
			// This jump stays in the run, so x is the rotation head.
			period := int64(int(run.stop) - x)
			end := x + int(t%period)
			finish(dst, total+int64(head.drift-runs[end].drift), int64(head.drift), t/period)
			return end
		}
		// A welcome or sponsor break jumped to an earlier run.
	}
}

// A venue occupies at most 120 + 5 + 4*4 consecutive positions. Within
// that interval the low byte of an ID identifies a card unambiguously.
func sparse(next []int, cost []int64, x int, t int64, dst *big.Int) int {
	var visited [256]uint8
	var path [maxPath]struct {
		state  int
		before int64
	}
	var total int64
	for i := 0; int64(i) < t; i++ {
		key := uint8(x)
		if pos := visited[key]; pos != 0 {
			start := int(pos) - 1
			period := int64(i - start)
			remaining := t - int64(start)
			end := path[start+int(remaining%period)]
			finish(dst, end.before, total-path[start].before, remaining/period)
			return end.state
		}
		visited[key] = uint8(i + 1)
		path[i].state, path[i].before = x, total
		total += cost[x]
		x = next[x]
	}
	dst.SetInt64(total)
	return x
}

// Solve returns the next card and cumulative departure drift for each request.
// The two modes use the same first-repeat bound and require no saved state.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	n := len(queries)
	ends := make([]int, n)
	sums := make([]*big.Int, n)
	values := make([]big.Int, n)
	words := make([]big.Word, n)

	// Index only if the worst-case sparse work exceeds a full linear scan.
	var runs []suffix
	budget := len(next)
	for _, q := range queries {
		if q[1] <= 1 {
			continue
		}
		budget -= int(min(q[1], int64(maxPath)))
		if budget < 0 {
			runs = indexRuns(next, cost)
			break
		}
	}
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		dst := &values[i]
		sums[i] = dst
		if t == 0 {
			ends[i] = x
			continue
		}
		// Supply one private word to each ordinary result. The full slice
		// expression prevents a growing integer from touching its neighbors.
		dst.SetBits(words[i : i+1 : i+1])
		switch {
		case t == 1:
			ends[i] = next[x]
			dst.SetInt64(cost[x])
		case runs == nil:
			ends[i] = sparse(next, cost, x, t, dst)
		default:
			ends[i] = indexed(next, runs, x, t, dst)
		}
	}
	return ends, sums
}
