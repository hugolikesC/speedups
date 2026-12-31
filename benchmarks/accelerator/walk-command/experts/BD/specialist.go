// Package expert answers departure-cost queries for aisle cleaning patrols.
package expert

import "math/big"

// Fields indexed by state give its zone, phase and signed cost from phase
// zero. The zone's first state also holds the period and full patrol cost.
// The independent visit field is indexed by zone start plus patrol phase.
type waypoint struct {
	zone   int32
	prefix int32
	visit  int32
	tour   int32
	phase  int16
	period int16
}

func indexRoutes(next []int, cost []int64) []waypoint {
	table := make([]waypoint, len(next))
	for base := 0; base < len(next); {
		// A spill run goes forward by one until it returns below its
		// first ID. A fresh patrol cannot point outside its own ID span.
		end := base
		for next[end] == end+1 {
			end++
		}
		if next[end] < base {
			// The gate itself is a one-state run into the patrol. Work
			// backward so that every successor already has a label.
			for v := end; v >= base; v-- {
				dest := &table[next[v]]
				table[v].zone = dest.zone
				table[v].phase = dest.phase - 1
				table[v].prefix = dest.prefix - int32(cost[v])
			}
			base = end + 1
			continue
		}

		// The alternating aisles form one cycle over consecutive IDs.
		// Even with an absorbed remainder, a zone has at most 192+23
		// states, so every prefix has magnitude at most 215 million.
		var sum int32
		v, length := base, 0
		for {
			table[v].zone = int32(base)
			table[v].phase = int16(length)
			table[v].prefix = sum
			table[base+length].visit = int32(v)
			sum += int32(cost[v])
			length++
			v = next[v]
			if v == base {
				break
			}
		}
		table[base].tour = sum
		table[base].period = int16(length)
		base += length
	}
	return table
}

// Each answer can start with its own two words. math/big can grow these
// for exceptionally large totals on machines with 32-bit native words.
type answer struct {
	sum   big.Int
	words [2]big.Word
}

// Solve returns the next command and signed milliseconds in query order.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	results := make([]answer, len(queries))
	var table []waypoint
	var scratch big.Int
	for i, query := range queries {
		x, steps := int(query[0]), query[1]
		sum := results[i].sum.SetBits(results[i].words[:0])
		totals[i] = sum
		switch steps {
		case 0:
			states[i] = x
			continue
		case 1:
			states[i] = next[x]
			sum.SetInt64(cost[x])
			continue
		}
		if table == nil {
			table = indexRoutes(next, cost)
		}
		start := &table[x]
		base := int(start.zone)
		root := &table[base]
		pos := int64(start.phase) + steps
		length := int64(root.period)
		if pos < 0 {
			// Phase -1 is the shared gate, immediately after the cycle
			// in ID order. Earlier phases are consecutive spill commands.
			if pos == -1 {
				states[i] = base + int(length)
			} else {
				states[i] = x + int(steps)
			}
			sum.SetInt64(int64(table[states[i]].prefix) - int64(start.prefix))
			continue
		}

		turns := pos / length
		end := int(table[base+int(pos-turns*length)].visit)
		states[i] = end
		correction := int64(table[end].prefix) - int64(start.prefix)
		tour := int64(root.tour)
		// turns*length <= 10^15+214. At most 9000 per step on average
		// leaves room for a prefix correction of at most 430 million.
		limit := 9000 * length
		if turns == 0 || (-limit <= tour && tour <= limit) {
			sum.SetInt64(turns*tour + correction)
		} else {
			sum.SetInt64(turns)
			sum.Mul(sum, scratch.SetInt64(tour))
			sum.Add(sum, scratch.SetInt64(correction))
		}
	}
	return states, totals
}
