package engine

import (
	"math/big"
	"math/bits"
)

// State and query links use one-based indices, reserving zero for empty lists.
type vertex struct {
	child   int32
	link    int32
	pending int32
}

type point struct {
	state int
	sum   int64
}

type arithmetic struct {
	a, b big.Int
}

// A lifted cycle index can add less than one extra lap to the product.
// With at most 200000 states its magnitude is at most (steps+200000)*10^6.
// The remaining signed correction has magnitude at most 4*10^11.
func (s *arithmetic) finish(z *big.Int, steps, base, turns, lap int64) {
	if turns == 0 || lap == 0 {
		z.SetInt64(base)
	} else if steps <= 9_000_000_000_000 {
		z.SetInt64(base + turns*lap)
	} else {
		z.Mul(s.a.SetInt64(turns), s.b.SetInt64(lap))
		if base != 0 {
			z.Add(z, s.a.SetInt64(base))
		}
	}
}

// Trace a fixed number of states without allocating graph-sized tables.
// A shared bit prompts an exact comparison. It never proves a repeat.
const probeSize = 16

func (s *arithmetic) probe(next []int, cost []int64, v int, steps int64, z *big.Int) (int, bool) {
	var past [probeSize]point
	var mask uint64
	var sum int64
	for i := 0; ; i++ {
		if int64(i) == steps {
			z.SetInt64(sum)
			return v, true
		}
		bit := uint64(1) << (v & 63)
		if mask&bit != 0 {
			for j := 0; j < i; j++ {
				if past[j].state == v {
					length := int64(i - j)
					k := steps - int64(j)
					turns := k / length
					target := past[j+int(k-turns*length)]
					s.finish(z, steps, target.sum, turns, sum-past[j].sum)
					return target.state, true
				}
			}
		}
		if i == probeSize {
			return 0, false
		}
		past[i] = point{v, sum}
		mask |= bit
		sum += cost[v]
		v = next[v]
	}
}

// Discover a path only as far as the first known state. During the walk
// link is minus one minus the encoded predecessor. On completion it holds
// one plus the encoded next sibling, or next cycle for a representative.
func discover(next []int, graph []vertex, v int, roots int32) (int32, int) {
	var previous int32
	count := 0
	for graph[v].link == 0 {
		graph[v].link = -1 - previous
		previous = int32(v + 1)
		count++
		v = next[v]
	}
	if graph[v].link < 0 {
		// Unwind the cycle separately so its edges never become tree edges.
		for {
			u := int(previous - 1)
			previous = -1 - graph[u].link
			graph[u].link = 1
			if u == v {
				break
			}
		}
		graph[v].link = 1 + roots
		roots = int32(v + 1)
	}
	for previous != 0 {
		u := int(previous - 1)
		previous = -1 - graph[u].link
		graph[u].link = 1 + graph[v].child
		graph[v].child = int32(u + 1)
		v = u
	}
	return roots, count
}

// Solve returns the destination and signed departure total for every query.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	values := make([]big.Int, len(queries))
	// Disjoint full slices let each result grow within its own capacity.
	// The extra word is for a possible carry in a final big.Int addition.
	const stride = (70+bits.UintSize-1)/bits.UintSize + 1
	var storage []big.Word
	var graph []vertex
	var links []int32
	var roots int32
	var calc arithmetic
	reached := 0
	for i, q := range queries {
		z := &values[i]
		sums[i] = z
		v, t := int(q[0]), q[1]
		if t == 0 {
			states[i] = v
			continue
		}
		if storage == nil {
			storage = make([]big.Word, stride*len(queries))
		}
		off := i * stride
		z.SetBits(storage[off : off : off+stride])
		w := next[v]
		switch {
		case t == 1:
			states[i] = w
			z.SetInt64(cost[v])
		case w == v:
			states[i] = v
			calc.finish(z, t, 0, t, cost[v])
		case t == 2:
			states[i] = next[w]
			z.SetInt64(cost[v] + cost[w])
		case next[w] == w:
			states[i] = w
			calc.finish(z, t, cost[v], t-1, cost[w])
		case next[w] == v:
			states[i] = v
			var extra int64
			if t&1 != 0 {
				states[i] = w
				extra = cost[v]
			}
			calc.finish(z, t, extra, t/2, cost[v]+cost[w])
		default:
			// Already discovered starts can share the reverse traversal.
			short := t <= probeSize && (graph == nil || graph[v].link == 0)
			if short || (graph == nil && len(queries)*probeSize <= len(next)) {
				if state, ok := calc.probe(next, cost, v, t, z); ok {
					states[i] = state
					continue
				}
			}
			if graph == nil {
				graph = make([]vertex, len(next))
				links = make([]int32, len(queries))
			}
			if graph[v].link == 0 {
				var added int
				roots, added = discover(next, graph, v, roots)
				reached += added
			}
			links[i] = graph[v].pending
			graph[v].pending = int32(i + 1)
		}
	}
	if reached == 0 {
		return states, sums
	}

	// The first m slots store a cycle in successor order, with negated
	// prefix sums. The remaining slots hold the current reverse tree path,
	// beginning with a copy of its cycle vertex.
	path := make([]point, reached+1)
	for roots != 0 {
		root := int(roots - 1)
		roots = graph[root].link - 1
		m := 0
		var lap int64
		for v := root; ; {
			path[m] = point{v, -lap}
			m++
			lap += cost[v]
			v = next[v]
			if v == root {
				break
			}
		}
		for offset := 0; offset < m; offset++ {
			origin := path[offset]
			if graph[origin.state].pending == 0 && graph[origin.state].child == 0 {
				continue
			}
			path[m] = origin
			for top := m; top >= m; {
				here := path[top]
				item := &graph[here.state]
				for tag := item.pending; tag != 0; {
					i := int(tag - 1)
					tag = links[i]
					t := queries[i][1]
					remaining := t - int64(top-m)
					if remaining <= 0 {
						dest := path[top-int(t)]
						states[i] = dest.state
						sums[i].SetInt64(here.sum - dest.sum)
					} else {
						// Count wraps from the cycle representative. The
						// stored negative prefix corrects for the offset.
						k := int64(offset) + remaining
						turns := k / int64(m)
						dest := path[k-turns*int64(m)]
						states[i] = dest.state
						calc.finish(sums[i], t, here.sum-dest.sum, turns, lap)
					}
				}
				item.pending = 0
				if item.child == 0 {
					top--
					continue
				}
				child := int(item.child - 1)
				item.child = graph[child].link - 1
				top++
				path[top] = point{child, here.sum + cost[child]}
			}
		}
	}
	return states, sums
}
