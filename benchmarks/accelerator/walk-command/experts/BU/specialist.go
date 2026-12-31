// Package expert forecasts carton departures on pallet and repacking lists.
package expert

import "math/big"

const (
	maxPallet  = 120
	maxStation = maxPallet + 3*12
	window     = maxStation - 1 + maxPallet
)

type segment struct {
	suffix int64
	end    int32 // exclusive
	resume int32
}

// A list advances by one except at its last carton. A short window may
// truncate an unrelated list on the right. No queried path uses that list.
func indexLists(rows []segment, base int, next []int, cost []int64) {
	var row segment
	for i := len(rows) - 1; i >= 0; i-- {
		x := base + i
		if next[x] != x+1 {
			row = segment{end: int32(x + 1), resume: int32(next[x])}
		}
		row.suffix += cost[x]
		rows[i] = row
	}
}

// Walk at most three repacking lists, then account for whole pallets.
func forecast(rows []segment, base, x int, ticks int64, total *big.Int) int {
	var paid int64
	cur := rows[x-base]
	for {
		end := int(cur.end)
		span := int64(end - x)
		if ticks < span {
			x += int(ticks)
			total.SetInt64(paid + cur.suffix - rows[x-base].suffix)
			return x
		}
		ticks -= span
		paid += cur.suffix
		x = int(cur.resume)
		cur = rows[x-base]
		if int(cur.end) == end {
			period := int64(end - x)
			turns := ticks / period
			x += int(ticks % period)
			paid += cur.suffix - rows[x-base].suffix
			// One pallet costs at most 120 million in magnitude. The
			// initial lists and the two partial pallets cost under 276 million.
			if turns <= 75000000000 || cur.suffix == 0 {
				total.SetInt64(turns*cur.suffix + paid)
			} else {
				total.Mul(big.NewInt(turns), big.NewInt(cur.suffix))
				total.Add(total, big.NewInt(paid))
			}
			return x
		}
	}
}

// Solve returns the next carton and signed paper balance for each forecast.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	m := len(queries)
	states := make([]int, m)
	sums := make([]*big.Int, m)
	answers := make([]big.Int, m)
	// Limit each nonzero forecast to a disjoint slice, including its capacity.
	// Leave the word storage unallocated for all-zero horizons.
	var words []big.Word
	size := len(next)
	if m*window < size {
		size = window
	}
	var rows []segment
	base, cached := 0, -1
	for i, query := range queries {
		x, ticks := int(query[0]), query[1]
		total := &answers[i]
		sums[i] = total
		if ticks == 0 {
			states[i] = x
			continue
		}
		if words == nil {
			words = make([]big.Word, 3*m)
		}
		total.SetBits(words[3*i : 3*i+3 : 3*i+3])
		if ticks == 1 {
			states[i] = next[x]
			total.SetInt64(cost[x])
			continue
		}
		if rows == nil {
			rows = make([]segment, size)
		}
		if cached < 0 || (size < len(next) && cached != x) {
			// Reachable cartons lie at most 155 places behind the start
			// and at most 119 ahead. Reuse the window for a saved position.
			base = min(max(0, x-(maxStation-1)), len(next)-size)
			indexLists(rows, base, next, cost)
			cached = x
		}
		states[i] = forecast(rows, base, x, ticks, total)
	}
	return states, sums
}
