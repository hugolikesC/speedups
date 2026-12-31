// Package engine answers batches of walks on a graph with one successor per state.
package engine

import "math/big"

// Links are one-based, leaving zero for an empty list. Both input counts fit
// in int32. The sibling slot of a root links to the next root instead.
type vertex struct {
	order, child, sibling, pending int32
}

type point struct {
	state int
	sum   int64
}

// Each result owns its digits, even for duplicate requests. The private array
// gives big.Int space for a 70-bit answer without a separate small allocation.
type resultCell struct {
	number big.Int
	words  [3]big.Word
}

type wideScratch struct {
	laps, rate, product big.Int
}

func (w *wideScratch) store(out *big.Int, steps, base, laps, rate, length int64) {
	// The two terms cover disjoint portions of the same walk. Their combined
	// absolute cost is at most steps * 1e6, even when they have opposite signs.
	const smallSteps = (1<<63 - 1) / 1_000_000
	// A small net cost per lap also suffices on the longest walks. The lap
	// contribution is then at most 9e18 and the two short pieces at most 4e11.
	if steps <= smallSteps || (-9000*length <= rate && rate <= 9000*length) {
		out.SetInt64(base + laps*rate)
		return
	}
	w.laps.SetInt64(laps)
	w.rate.SetInt64(rate)
	w.product.Mul(&w.laps, &w.rate)
	out.SetInt64(base)
	out.Add(out, &w.product)
}

// Solve returns the state and signed departure total after each requested walk.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	m := len(queries)
	ends := make([]int, m)
	sums := make([]*big.Int, m)
	cells := make([]resultCell, m)
	var wide wideScratch
	var nodes []vertex
	var links []int32
	var reached, longest, roots int32

	for i, query := range queries {
		sums[i] = cells[i].number.SetBits(cells[i].words[:0])
		v, steps := int(query[0]), query[1]
		switch {
		case steps == 0:
			ends[i] = v
			continue
		case steps == 1:
			ends[i] = next[v]
			sums[i].SetInt64(cost[v])
			continue
		case next[v] == v:
			ends[i] = v
			wide.store(sums[i], steps, 0, steps, cost[v], 1)
			continue
		case steps == 2:
			ends[i] = next[next[v]]
			sums[i].SetInt64(cost[v] + cost[next[v]])
			continue
		}

		if nodes == nil {
			nodes = make([]vertex, len(next))
			links = make([]int32, m)
		}
		links[i] = nodes[v].pending
		nodes[v].pending = int32(i + 1)
		if nodes[v].order != 0 {
			continue
		}

		// Visit new successors only. A label above the old high-water mark
		// belongs to this walk. Cut the edge that would close its cycle.
		prior := reached
		for {
			reached++
			nodes[v].order = reached
			u := next[v]
			if nodes[u].order > prior {
				longest = max(longest, reached-nodes[u].order+1)
				nodes[v].sibling = roots
				roots = int32(v + 1)
				break
			}
			nodes[v].sibling = nodes[u].child
			nodes[u].child = int32(v + 1)
			if nodes[u].order != 0 {
				break
			}
			v = u
		}
	}
	if roots == 0 {
		return ends, sums
	}

	space := make([]point, reached+longest)
	path, ring := space[:reached], space[reached:]
components:
	for roots != 0 {
		root := int(roots - 1)
		roots = nodes[root].sibling
		length := int64(nodes[root].order - nodes[next[root]].order + 1)
		// ring[j] records the destination and cost of j steps from the cut.
		var lapCost int64
		v := root
		for j := int64(0); j < length; j++ {
			ring[j] = point{v, lapCost}
			lapCost += cost[v]
			v = next[v]
		}

		// path[d] is d steps from root, with its cost to root excluding root.
		depth := 0
		path[0] = point{root, 0}
		for {
			current := path[depth]
			for h := nodes[current.state].pending; h != 0; {
				i := int(h - 1)
				h = links[i]
				steps := queries[i][1]
				if steps <= int64(depth) {
					target := path[depth-int(steps)]
					ends[i] = target.state
					sums[i].SetInt64(current.sum - target.sum)
					continue
				}
				rest := steps - int64(depth)
				laps := rest / length
				target := ring[rest-laps*length]
				ends[i] = target.state
				wide.store(sums[i], steps, current.sum+target.sum, laps, lapCost, length)
			}

			// Consume each reverse edge exactly once. Backtrack over parents
			// whose last child has already been visited.
			for nodes[current.state].child == 0 {
				if depth == 0 {
					continue components
				}
				depth--
				current = path[depth]
			}
			child := int(nodes[current.state].child - 1)
			nodes[current.state].child = nodes[child].sibling
			depth++
			path[depth] = point{child, current.sum + cost[child]}
		}
	}
	return ends, sums
}
