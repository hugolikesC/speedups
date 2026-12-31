// Package expert compares timetables with contiguous tours and pickup runs.
package expert

import "math/big"

const (
	maxPeriod = 14 * 5
	maxPath   = maxPeriod + 3 + 6
)

// phase is the tour offset or the negative distance to the hub.
// balance is the cost to the hub on pickups, or the negated cost from
// the hub on the tour. run counts departures to the next backward edge.
type block struct {
	balance, lapSum, hub int32
	phase, period, run   int8
	wide                 bool
}

// At most 10^15 + 69 departures contribute to the product, leaving
// ample int64 headroom for two balances when the mean is within 9000.
func wideTour(lapSum int32, period int) bool {
	limit := int32(period) * 9000
	return lapSum < -limit || lapSum > limit
}

func storeTotal(dst *big.Int, offset int32, turns int64, lapSum int32, wide bool) {
	if !wide || turns == 0 {
		dst.SetInt64(int64(offset) + turns*int64(lapSum))
		return
	}
	dst.Mul(big.NewInt(turns), big.NewInt(int64(lapSum)))
	if offset != 0 {
		dst.Add(dst, big.NewInt(int64(offset)))
	}
}

// Every forward run ends at the start of itself or an earlier run.
// Tours come first, then the shared approach, then the hotel runs.
func indexBlocks(next []int, cost []int64) []block {
	table := make([]block, len(next))
	first := 0
	var sum int32
	for last, to := range next {
		sum += int32(cost[last])
		if to == last+1 {
			continue
		}
		var b block
		if to == first {
			// Start the reverse fill just beyond the last tour leg.
			span := last + 1 - first
			b = block{
				balance: -sum, lapSum: sum, hub: int32(first),
				phase: int8(span), period: int8(span), wide: wideTour(sum, span),
			}
		} else {
			b = table[to]
			b.run = 0
		}
		for i := last; i >= first; i-- {
			b.run++
			b.phase--
			b.balance += int32(cost[i])
			table[i] = b
		}
		first = last + 1
		sum = 0
	}
	return table
}

func indexedTrip(next []int, table []block, x int, t int64, dst *big.Int) int {
	b := table[x]
	phase := t + int64(b.phase)
	if phase < 0 {
		// Still outside the tour. At most one jump to the approach.
		end := x + int(t)
		if int(t) >= int(b.run) {
			end = next[x+int(b.run)-1] + int(t) - int(b.run)
		}
		dst.SetInt64(int64(b.balance - table[end].balance))
		return end
	}
	period := int64(b.period)
	turns := phase / period
	end := int(b.hub) + int(phase-turns*period)
	storeTotal(dst, b.balance-table[end].balance, turns, b.lapSum, b.wide)
	return end
}

// A sparse batch can skip the graph-sized table. A repeating tour
// is first revisited at the original start or at the last landing.
func sparseTrip(next []int, cost []int64, x int, t int64, dst *big.Int) int {
	var path, prefix [maxPath]int32
	start, landing, entry := x, x, 0
	var sum int32
	for steps := 0; ; {
		path[steps], prefix[steps] = int32(x), sum
		sum += int32(cost[x])
		to := next[x]
		steps++
		if int64(steps) == t {
			dst.SetInt64(int64(sum))
			return to
		}
		if to == start || to == landing {
			if to == start {
				entry = 0
			}
			period := steps - entry
			lapSum := sum - prefix[entry]
			span := t - int64(entry)
			turns := span / int64(period)
			pos := entry + int(span-turns*int64(period))
			storeTotal(dst, prefix[pos], turns, lapSum, wideTour(lapSum, period))
			return int(path[pos])
		}
		if to < x {
			landing, entry = to, steps
		}
		x = to
	}
}

// Solve returns the next block and the exact change in scheduled seconds.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	ends := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	// Each integer owns a separate word for the usual small result.
	type answer struct {
		value big.Int
		word  [1]big.Word
	}
	answers := make([]answer, len(queries))
	var table []block
	sparse := len(queries)*maxPath <= len(next)
	// All tours have at least five legs unless the entire input is smaller.
	short := int64(min(5, len(next)))
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		dst := &answers[i].value
		totals[i] = dst
		if t == 0 {
			ends[i] = x
			continue
		}
		dst.SetBits(answers[i].word[:0])
		switch {
		case t <= short:
			var sum int64
			for ; t > 0; t-- {
				sum += cost[x]
				x = next[x]
			}
			ends[i] = x
			dst.SetInt64(sum)
		case sparse:
			ends[i] = sparseTrip(next, cost, x, t, dst)
		default:
			if table == nil {
				table = indexBlocks(next, cost)
			}
			ends[i] = indexedTrip(next, table, x, t, dst)
		}
	}
	return ends, totals
}
