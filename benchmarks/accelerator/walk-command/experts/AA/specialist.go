package expert

import "math/big"

// The register contains at most 36+90 markers in a section, with up to
// nine extra markers absorbed from the end of the register.
const maxSection = 36 + 90 + 9
const window = 2*maxSection - 1

// Reserve room for two incomplete traversals, then bound the lap
// product either by the number of laps or by their total step count.
const maxSegmentCost = maxSection * 1_000_000
const lapBudget = (1<<63 - 1) - 2*maxSegmentCost
const safeLaps = lapBudget / maxSegmentCost
const safeRate = lapBudget / 1_000_000_000_000_000

type segment struct {
	end int32 // exclusive, in global marker numbers
	sum int32 // departures through the transfer at end-1
}

func indexSegments(index []segment, base int, next []int, cost []int64) {
	end := base + len(index)
	var total int64
	for i := len(index) - 1; i >= 0; i-- {
		marker := base + i
		if next[marker] != marker+1 {
			end = marker + 1
			total = 0
		}
		total += cost[marker]
		// Even with arbitrary valid costs a segment spans at most 135
		// markers and its absolute sum is at most 135 million.
		index[i] = segment{int32(end), int32(total)}
	}
}

func replay(index []segment, base int, next []int, x int, steps int64, result *big.Int) int {
	var drift int64
	for {
		part := index[x-base]
		end := int(part.end)
		left := int64(end - x)
		if steps < left {
			y := x + int(steps)
			result.SetInt64(drift + int64(part.sum) - int64(index[y-base].sum))
			return y
		}
		drift += int64(part.sum)
		steps -= left
		x = next[end-1]
		head := index[x-base]
		if head.end != part.end {
			// An arm enters the feeder, or the feeder enters the belt.
			continue
		}

		// Only a belt transfers back to the start of the same segment.
		length := int64(end - x)
		laps := steps / length
		y := x + int(steps%length)
		lap := int64(head.sum)
		drift += lap - int64(index[y-base].sum)
		// At most 10^15 steps belong to full laps. The two partial
		// traversals together cost at most 270 million in magnitude.
		if laps <= safeLaps || (-safeRate*length <= lap && lap <= safeRate*length) {
			result.SetInt64(drift + laps*lap)
		} else {
			result.Mul(big.NewInt(laps), big.NewInt(lap))
			result.Add(result, big.NewInt(drift))
		}
		return y
	}
}

// Solve replays independent inspections on the consecutive conveyor register.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	ends := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	if len(queries) == 0 {
		return ends, sums
	}
	values := make([]big.Int, len(queries))
	// A local window contains the entire section of its centre marker.
	// Use it only when the combined window budget fits one full scan.
	sparse := len(queries) <= len(next)/window
	var local [window]segment
	var index []segment
	base, centre := 0, -1
	for i, query := range queries {
		x, steps := int(query[0]), query[1]
		sums[i] = &values[i]
		if steps == 0 {
			ends[i] = x
			continue
		}
		if steps == 1 {
			ends[i] = next[x]
			sums[i].SetInt64(cost[x])
			continue
		}
		if sparse {
			if x != centre {
				centre = x
				base = max(0, x-maxSection+1)
				index = local[:min(len(next), x+maxSection)-base]
				indexSegments(index, base, next, cost)
			}
		} else if index == nil {
			index = make([]segment, len(next))
			indexSegments(index, base, next, cost)
		}
		ends[i] = replay(index, base, next, x, steps, sums[i])
	}
	return ends, sums
}
