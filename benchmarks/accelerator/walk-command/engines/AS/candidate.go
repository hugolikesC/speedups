package engine

import (
	"math/big"
	"math/bits"
)

// One bounded backing array per returned integer. The high 64-bit limb
// of a magnitude below 2^70 needs only six bits, even on 32-bit Go.
type answerCell struct {
	z     big.Int
	words [1 + 64/bits.UintSize]big.Word
}

// Store signed tail + rounds*lap once per answer. Small direct sums have
// at most 64 costs. Indexed tails and cycle sums are bounded by 4*10^11.
func (a *answerCell) set(tail, rounds, lap int64) {
	var hi, lo uint64
	neg := false
	if rounds == 0 || lap == 0 {
		if tail == 0 {
			return
		}
		neg = tail < 0
		if neg {
			tail = -tail
		}
		lo = uint64(tail)
	} else {
		neg = lap < 0
		if neg {
			lap = -lap
			tail = -tail
		}
		hi, lo = bits.Mul64(uint64(rounds), uint64(lap))
		if tail >= 0 {
			var carry uint64
			lo, carry = bits.Add64(lo, uint64(tail), 0)
			hi += carry
		} else if hi == 0 && lo < uint64(-tail) {
			lo = uint64(-tail) - lo
			neg = !neg
		} else {
			var borrow uint64
			lo, borrow = bits.Sub64(lo, uint64(-tail), 0)
			hi -= borrow
		}
	}
	a.words[0] = big.Word(lo)
	if bits.UintSize == 64 {
		a.words[1] = big.Word(hi)
	} else {
		a.words[1] = big.Word(lo >> 32)
		a.words[len(a.words)-1] = big.Word(hi)
	}
	a.z.SetBits(a.words[:])
	if neg {
		a.z.Neg(&a.z)
	}
}

// All links are one-based. owner identifies the first walk to reach
// the vertex. Only non-cycle edges enter the reverse child lists.
type routeNode struct {
	owner, child, sibling, request int32
}

type position struct {
	vertex int
	sum    int64
}

// Three distinct vertices are already known. For a sparse short query,
// use a bounded local path in place of an index over all input states.
func shortPath(next []int, cost []int64, x, y, z, steps int) (int, int64) {
	var path [64]position
	path[0] = position{x, 0}
	path[1] = position{y, cost[x]}
	path[2] = position{z, cost[x] + cost[y]}
	sum := path[2].sum + cost[z]
	u := next[z]
	for i := 3; i < steps; i++ {
		for j := 0; j < i; j++ {
			if path[j].vertex == u {
				length := i - j
				laps := (steps - j) / length
				dest := path[j+(steps-j)%length]
				return dest.vertex, dest.sum + int64(laps)*(sum-path[j].sum)
			}
		}
		path[i] = position{u, sum}
		sum += cost[u]
		u = next[u]
	}
	return u, sum
}

// Solve indexes only the successor components needed by unresolved queries.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	cells := make([]answerCell, len(queries))
	var nodes []routeNode
	var roots []int
	used := 0
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		totals[i] = &cells[i].z
		if t == 0 {
			states[i] = x
			continue
		}
		y := next[x]
		if t == 1 {
			states[i] = y
			cells[i].set(cost[x], 0, 0)
			continue
		}
		if y == x {
			states[i] = x
			cells[i].set(0, t, cost[x])
			continue
		}
		z := next[y]
		if t == 2 {
			states[i] = z
			cells[i].set(cost[x]+cost[y], 0, 0)
			continue
		}
		if z == y {
			states[i] = y
			cells[i].set(cost[x], t-1, cost[y])
			continue
		}
		if z == x {
			states[i] = x
			var tail int64
			if t&1 != 0 {
				states[i] = y
				tail = cost[x]
			}
			cells[i].set(tail, t/2, cost[x]+cost[y])
			continue
		}
		if t == 3 {
			states[i] = next[z]
			cells[i].set(cost[x]+cost[y]+cost[z], 0, 0)
			continue
		}

		// Each local trace costs at most t*t comparisons. Their aggregate
		// budget is at most len(next), even if every request takes this path.
		if nodes == nil && t <= 64 && t*t*int64(len(queries)) <= int64(len(next)) {
			dest, sum := shortPath(next, cost, x, y, z, int(t))
			states[i] = dest
			cells[i].set(sum, 0, 0)
			continue
		}
		if nodes == nil {
			nodes = make([]routeNode, len(next))
		}
		// The output slot temporarily links requests with a common start.
		id := int32(i + 1)
		states[i] = int(nodes[x].request)
		nodes[x].request = id
		if nodes[x].owner != 0 {
			continue
		}

		stop := x
		for nodes[stop].owner == 0 {
			nodes[stop].owner = id
			used++
			stop = next[stop]
		}
		if nodes[stop].owner == id {
			roots = append(roots, stop)
		}
		// stop is either the first vertex of a new cycle or the first
		// previously indexed vertex. All strictly earlier edges are tree edges.
		for v := x; v != stop; v = next[v] {
			parent := next[v]
			nodes[v].sibling = nodes[parent].child
			nodes[parent].child = int32(v + 1)
		}
	}
	if used == 0 {
		return states, totals
	}

	buffer := make([]position, used+1)
	for _, root := range roots {
		// Prefix sums follow departures on one traversal of this cycle.
		size := 0
		var lap int64
		for v := root; ; {
			buffer[size] = position{v, lap}
			size++
			lap += cost[v]
			v = next[v]
			if v == root {
				break
			}
		}
		cycle, path := buffer[:size], buffer[size:]
		for base, entry := range cycle {
			u := entry.vertex
			if nodes[u].request == 0 && nodes[u].child == 0 {
				continue
			}
			depth := 0
			path[0] = position{u, 0}
		walk:
			for {
				prefix := path[depth].sum
				for link := int(nodes[u].request); link != 0; {
					i := link - 1
					link = states[i]
					steps := queries[i][1]
					if steps <= int64(depth) {
						dest := path[depth-int(steps)]
						states[i] = dest.vertex
						cells[i].set(prefix-dest.sum, 0, 0)
					} else {
						pos := steps - int64(depth) + int64(base)
						rounds := pos / int64(size)
						dest := cycle[pos-rounds*int64(size)]
						states[i] = dest.vertex
						cells[i].set(prefix+dest.sum-entry.sum, rounds, lap)
					}
				}

				// Walk down one edge, or ascend until a sibling is available.
				// The parent pointer is already present in the input.
				link := nodes[u].child
				for link == 0 {
					if depth == 0 {
						break walk
					}
					link = nodes[u].sibling
					u = next[u]
					depth--
				}
				u = int(link) - 1
				path[depth+1] = position{u, path[depth].sum + cost[u]}
				depth++
			}
		}
	}
	return states, totals
}
