// Package expert counts the minimum bytes needed for parent directory steps.
package expert

import (
	"math/big"
	"slices"
)

// Each slot starts as a frequency and becomes the sum of positive
// differences from that slot to all indexed depths. Indexing the origins
// instead of the targets uses (-target) - (-origin) = origin - target.
func narrowGaps(probes, indexed []Row, sign int64) (int64, bool) {
	const width = 64
	var gaps [width]int64
	base := sign*indexed[0][2] - width/2
	for i := range indexed {
		d := sign*indexed[i][2] - base
		if uint64(d) >= width {
			return 0, false
		}
		gaps[d]++
	}

	// Moving one level deeper adds one step for every depth just
	// reached or passed. After the loop cost is the value at width.
	var count, cost int64
	for i := range gaps {
		frequency := gaps[i]
		gaps[i] = cost
		count += frequency
		cost += count
	}
	var steps int64
	for i := range probes {
		d := sign*probes[i][2] - base
		if uint64(d) < width {
			steps += gaps[d]
		} else if d >= width {
			steps += cost + (d-width)*count
		}
	}
	return steps, true
}

// The low bit orders origins before targets at equal depth. A signed
// right shift recovers the depth even for a negative, odd target event.
func orderedGaps(left, right []Row) int64 {
	events := make([]int32, len(left)+len(right))
	for i := range left {
		events[i] = int32(2 * left[i][2])
	}
	for i := range right {
		events[len(left)+i] = int32(2*right[i][2] + 1)
	}
	slices.Sort(events)
	var count, depthSum, steps int64
	for _, event := range events {
		depth := int64(event >> 1)
		if event&1 == 0 {
			steps += depth*count - depthSum
		} else {
			count++
			depthSum += depth
		}
	}
	return steps
}

// Solve charges three bytes per upward step for every ordered pair
// whose origin in left is deeper than its target in right.
func Solve(left, right []Row) *big.Int {
	if len(left) == 0 || len(right) == 0 {
		return new(big.Int)
	}
	if len(left)*len(right) <= 64 {
		var steps int64
		for i := range left {
			for j := range right {
				if d := left[i][2] - right[j][2]; d > 0 {
					steps += d
				}
			}
		}
		return big.NewInt(3 * steps)
	}

	// Try the smaller side first. Only the indexed side has to fit.
	probes, indexed, sign := left, right, int64(1)
	if len(left) < len(right) {
		probes, indexed, sign = right, left, -1
	}
	if steps, ok := narrowGaps(probes, indexed, sign); ok {
		return big.NewInt(3 * steps)
	}
	if steps, ok := narrowGaps(indexed, probes, -sign); ok {
		return big.NewInt(3 * steps)
	}
	return big.NewInt(3 * orderedGaps(left, right))
}
