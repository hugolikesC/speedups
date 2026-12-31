// Package engine follows weighted successor links for a batch of starts.
package engine

import (
	"math/big"
	"math/bits"
)

// Every result owns its integer and its backing words. SetBits takes
// little-endian words and may retain them.
type result struct {
	value big.Int
	words [128 / bits.UintSize]big.Word
}

func (r *result) store(high, low uint64, negative bool) *big.Int {
	w := r.words[:]
	if bits.UintSize == 64 {
		w[0], w[1] = big.Word(low), big.Word(high)
	} else {
		w[0], w[1] = big.Word(low), big.Word(low>>32)
		w[2], w[3] = big.Word(high), big.Word(high>>32)
	}
	z := r.value.SetBits(w)
	if negative {
		z.Neg(z)
	}
	return z
}

// The small signed values used here are sums of at most two simple paths.
func (r *result) small(v int64) *big.Int {
	if v < 0 {
		return r.store(0, uint64(-v), true)
	}
	return r.store(0, uint64(v), false)
}

// Return base + laps*rate. Both the multiplication and the final addition
// may need two words. Orient the base relative to the product's sign.
func (r *result) total(base, laps, rate int64) *big.Int {
	if laps == 0 || rate == 0 {
		return r.small(base)
	}
	negative := rate < 0
	if negative {
		rate, base = -rate, -base
	}
	hi, lo := bits.Mul64(uint64(laps), uint64(rate))
	if base >= 0 {
		var carry uint64
		lo, carry = bits.Add64(lo, uint64(base), 0)
		hi += carry
	} else if hi == 0 && lo < uint64(-base) {
		lo = uint64(-base) - lo
		negative = !negative
	} else {
		var borrow uint64
		lo, borrow = bits.Sub64(lo, uint64(-base), 0)
		hi -= borrow
	}
	return r.store(hi, lo, negative)
}

type point struct {
	state int
	sum   int64
}

// path[i] is the state and prefix cost before departure i. The end
// point is either the requested horizon or the first repeated state.
type orbit struct {
	path  []point
	end   point
	entry int
}

const localLimit = 64

func trace(next []int, cost []int64, x int, limit int64, buf *[localLimit]point) orbit {
	path := buf[:0]
	var slots [2 * localLimit]uint8
	var pos []int32
	var sum int64
	entry := -1
walk:
	for int64(len(path)) < limit {
		if pos == nil {
			// At most half full. Compare the actual state on every hit.
			slot := (x ^ (x >> 7)) & (len(slots) - 1)
			for slots[slot] != 0 {
				i := int(slots[slot]) - 1
				if path[i].state == x {
					entry = i
					break walk
				}
				slot = (slot + 1) & (len(slots) - 1)
			}
			if len(path) == cap(path) {
				// Pay for a direct address table only on a long orbit.
				pos = make([]int32, len(next))
				large := make([]point, len(path), int(min(int64(len(next)), limit)))
				copy(large, path)
				path = large
				for i, p := range path {
					pos[p.state] = int32(i + 1)
				}
			} else {
				slots[slot] = uint8(len(path) + 1)
			}
		} else if pos[x] != 0 {
			entry = int(pos[x]) - 1
			break
		}
		if pos != nil {
			pos[x] = int32(len(path) + 1)
		}
		path = append(path, point{x, sum})
		sum += cost[x]
		x = next[x]
	}
	return orbit{path, point{x, sum}, entry}
}

func (o orbit) at(t int64, dst *result) (int, *big.Int) {
	if t < int64(len(o.path)) {
		p := o.path[t]
		return p.state, dst.small(p.sum)
	}
	if t == int64(len(o.path)) {
		return o.end.state, dst.small(o.end.sum)
	}
	span := int64(len(o.path) - o.entry)
	beyond := t - int64(o.entry)
	p := o.path[o.entry+int(beyond%span)]
	return p.state, dst.total(p.sum, beyond/span, o.end.sum-o.path[o.entry].sum)
}

// One-based links leave zero available as the end of a list.
type links struct {
	stamp   int32
	child   int32
	sibling int32
	request int32
}

// Build incoming edges only for reachable vertices. A walk entering its
// own stamp discovers a cycle. An earlier stamp means the tail is indexed.
func batch(next []int, cost []int64, queries [][2]int64, ends []int, sums []*big.Int, values []result) {
	nodes := make([]links, len(next))
	var roots []int
	reached := 0
	for i, q := range queries {
		if sums[i] != nil {
			continue
		}
		v := int(q[0])
		stamp := int32(i + 1)
		// Until this request is answered, its destination stores a list link.
		ends[i] = int(nodes[v].request)
		nodes[v].request = stamp
		for nodes[v].stamp == 0 {
			nodes[v].stamp = stamp
			reached++
			parent := next[v]
			nodes[v].sibling = nodes[parent].child
			nodes[parent].child = int32(v + 1)
			v = parent
		}
		if nodes[v].stamp == stamp {
			roots = append(roots, v)
		}
	}

	// One workspace holds a component's forward cycle and one incoming
	// path. Only the tree root is represented twice.
	buf := make([]point, reached+1)
	for _, root := range roots {
		ring := buf[:0]
		var lap int64
		for v := root; ; {
			ring = append(ring, point{v, lap})
			lap += cost[v]
			v = next[v]
			if v == root {
				break
			}
		}
		size := len(ring)
		previous := ring[size-1].state
		for phase, start := range ring {
			stack := buf[size : size+1]
			stack[0] = point{start.state, 0}
			for len(stack) > 0 {
				depth := len(stack) - 1
				at := stack[depth]
				bucket := &nodes[at.state]
				for link := int(bucket.request); link != 0; {
					i := link - 1
					link = ends[i]
					t := queries[i][1]
					if t <= int64(depth) {
						dst := stack[depth-int(t)]
						ends[i] = dst.state
						sums[i] = values[i].small(at.sum - dst.sum)
					} else {
						// Measure the cycle endpoint from phase zero. Subtract
						// the unused prefix to start at this tree's own phase.
						offset := t - int64(depth) + int64(phase)
						dst := ring[offset%int64(size)]
						ends[i] = dst.state
						sums[i] = values[i].total(at.sum+dst.sum-start.sum, offset/int64(size), lap)
					}
				}
				bucket.request = 0
				if bucket.child == 0 {
					stack = stack[:depth]
					continue
				}
				child := int(bucket.child) - 1
				bucket.child = nodes[child].sibling
				if child != previous {
					stack = append(stack, point{child, at.sum + cost[child]})
				}
			}
			previous = start.state
		}
	}
}

// Solve reports each endpoint and its exact sum of departure costs.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	ends := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	values := make([]result, len(queries))
	var local [localLimit]point
	first := -1
	var longest int64
	mixed := false
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		switch {
		case t == 0:
			ends[i], sums[i] = x, values[i].small(0)
		case t == 1:
			ends[i], sums[i] = next[x], values[i].small(cost[x])
		case next[x] == x:
			ends[i], sums[i] = x, values[i].total(0, t, cost[x])
		case t <= 8:
			o := trace(next, cost, x, t, &local)
			ends[i], sums[i] = o.at(t, &values[i])
		default:
			if first < 0 {
				first = x
			} else if first != x {
				mixed = true
			}
			longest = max(longest, t)
		}
	}
	if mixed && longest <= localLimit && len(queries) <= len(next)/localLimit {
		// Even the maximum total number of local departures is at most n.
		for i, q := range queries {
			if sums[i] == nil {
				o := trace(next, cost, int(q[0]), q[1], &local)
				ends[i], sums[i] = o.at(q[1], &values[i])
			}
		}
	} else if mixed {
		batch(next, cost, queries, ends, sums, values)
	} else if first >= 0 {
		o := trace(next, cost, first, longest, &local)
		for i, q := range queries {
			if sums[i] == nil {
				ends[i], sums[i] = o.at(q[1], &values[i])
			}
		}
	}
	return ends, sums
}
