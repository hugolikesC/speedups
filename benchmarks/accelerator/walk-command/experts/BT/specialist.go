// Package expert seeks through sprite sheets with contiguous frame runs.
package expert

import "math/big"

// The entry includes the departure that jumps to a cycle frame.
// A run has at most 16 frames, each moving at most 45 units.
type suffix struct {
	ticks int16
	delta int16
}

func indexSheet(next []int, cost []int64) []suffix {
	index := make([]suffix, len(next))
	var run suffix
	for x := len(next) - 1; x >= 0; x-- {
		if next[x] != x+1 {
			run = suffix{}
		}
		run.ticks++
		run.delta += int16(cost[x])
		index[x] = run
	}
	return index
}

func indexed(next []int, index []suffix, x int, t int64) (int, int64) {
	run := index[x]
	if t < int64(run.ticks) {
		end := x + int(t)
		return end, int64(run.delta - index[end].delta)
	}
	enter := next[x+int(run.ticks)-1]
	// From either foot position the next jump is to the cycle base.
	entry := index[enter]
	base := next[enter+int(entry.ticks)-1]
	cycle := index[base]
	shifted := t - int64(run.ticks) + int64(enter-base)
	turns := shifted / int64(cycle.ticks)
	end := base + int(shifted-turns*int64(cycle.ticks))
	rest := int64(run.delta) + int64(entry.delta) - int64(index[end].delta)
	return end, rest + turns*int64(cycle.delta)
}

// Read at most one clip and one cycle. If the seek starts inside a cycle,
// use its already known end when the scan returns to the starting frame.
func sparse(next []int, cost []int64, x int, t int64) (int, int64) {
	var distance int64
	last := x
	for {
		distance += cost[last]
		t--
		if t == 0 {
			return next[last], distance
		}
		if next[last] != last+1 {
			break
		}
		last++
	}
	enter := next[last]
	end := enter
	for end < x && next[end] == end+1 {
		end++
	}
	if end == x {
		end = last
	}
	base := next[end]
	period := end - base + 1
	phase := enter - base
	target := int((int64(phase) + t) % int64(period))

	// The endpoints have opposite sway. The sway prefix at phase k is
	// triangular, including the flat middle tick of an odd final cycle.
	speed := (cost[base] + cost[end]) / 2
	sway := cost[base] - speed
	change := min(target, period-target) - min(phase, period-phase)
	return base + target, distance + t*speed + int64(change)*sway
}

// Solve returns independent displacements measured in sixteenths of a pixel.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	results := make([]*big.Int, len(queries))
	values := make([]big.Int, len(queries))
	words := make([]big.Word, len(queries))
	var index []suffix
	// A bounded scan can inspect at most 12+16 distinct frames per request.
	useIndex := len(queries)*28 > len(next)
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		var delta int64
		switch {
		case t == 0:
			states[i] = x
		case t == 1:
			states[i], delta = next[x], cost[x]
		case !useIndex:
			states[i], delta = sparse(next, cost, x, t)
		default:
			if index == nil {
				index = indexSheet(next, cost)
			}
			states[i], delta = indexed(next, index, x, t)
		}
		// Each value has a separate capacity-limited word. If more words
		// are needed on a narrow architecture, math/big grows it privately.
		results[i] = values[i].SetBits(words[i : i+1 : i+1]).SetInt64(delta)
	}
	return states, results
}
