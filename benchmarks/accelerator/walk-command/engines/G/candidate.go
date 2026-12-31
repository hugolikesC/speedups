// Package engine answers batches of signed deterministic workflow queries.
package engine

import (
	"math/big"
	"math/bits"
)

// Each answer has its own two words on 64-bit targets. SetBits shares
// only that private array. Neither the big.Int nor its words are copied.
type amount struct {
	value big.Int
	words [2]big.Word
}

// Write extra + laps*price. Only the final product can be wide.
// Both price and extra have magnitude at most 4*10^11.
func (z *amount) set(extra, laps, price int64) {
	if bits.UintSize != 64 {
		z.value.Mul(big.NewInt(laps), big.NewInt(price))
		z.value.Add(&z.value, big.NewInt(extra))
		return
	}
	negative := price < 0
	if negative {
		price, extra = -price, -extra
	}
	hi, lo := bits.Mul64(uint64(laps), uint64(price))
	if extra >= 0 {
		var carry uint64
		lo, carry = bits.Add64(lo, uint64(extra), 0)
		hi += carry
	} else if hi == 0 && lo < uint64(-extra) {
		// The residual reverses the sign of the complete laps.
		lo = uint64(-extra) - lo
		negative = !negative
	} else {
		var borrow uint64
		lo, borrow = bits.Sub64(lo, uint64(-extra), 0)
		hi -= borrow
	}
	z.words[0], z.words[1] = big.Word(lo), big.Word(hi)
	z.value.SetBits(z.words[:])
	if negative {
		z.value.Neg(&z.value)
	}
}

// Links use one-based indices with zero meaning absent. Positive marks
// identify discovery walks. A negative mark gives the length of a ring.
type links struct {
	mark, child, sibling, request int32
}

type point struct {
	state int
	sum   int64
}

type batch struct {
	nodes   []links
	cost    []int64
	queries [][2]int64
	earlier []int32
	final   []int
	totals  []amount
}

// A sparse batch may fit entirely in tiny paths. Cap every probe even
// if the requested time is enormous. Only exact state matches close a cycle.
func (b *batch) probe(next []int, id, x int, ticks int64) bool {
	var trail [16]point
	var sum int64
	var mask uint64
	for i := 0; ; i++ {
		if int64(i) == ticks {
			b.final[id] = x
			b.totals[id].set(sum, 0, 0)
			return true
		}
		flag := uint64(1) << (x & 63)
		if mask&flag != 0 {
			for j, entry := range trail[:i] {
				if entry.state == x {
					left, length := ticks-int64(j), int64(i-j)
					end := trail[int64(j)+left%length]
					b.final[id] = end.state
					b.totals[id].set(end.sum, left/length, sum-entry.sum)
					return true
				}
			}
		}
		if i == len(trail) {
			return false
		}
		mask |= flag
		trail[i] = point{x, sum}
		sum += b.cost[x]
		x = next[x]
	}
}

// Reverse a fresh chain as we discover it. Stop as soon as a state has
// already been indexed. Joining an older chain takes one list insertion.
func (b *batch) discover(next []int, x int, tag int32, rings []point) []point {
	var previous int32
	for b.nodes[x].mark == 0 {
		b.nodes[x].mark = tag
		b.nodes[x].child = previous
		previous = int32(x + 1)
		x = next[x]
	}
	if b.nodes[x].mark != tag {
		b.nodes[previous-1].sibling = b.nodes[x].child
		b.nodes[x].child = previous
		return rings
	}

	// On a new ring, only its entry has an incoming tree. Remove the
	// other reverse links and store one forward prefix per ring vertex.
	start := len(rings)
	var sum int64
	for v := x; ; {
		rings = append(rings, point{v, sum})
		sum += b.cost[v]
		v = next[v]
		if v == x {
			break
		}
		b.nodes[v].child = 0
	}
	b.nodes[x].mark = -int32(len(rings) - start)
	return rings
}

// At depth d, path[d].sum is the cost of d departures up to the
// ring entry. The tree traversal consumes only the private child lists.
func (b *batch) answerRing(ring, path []point) {
	length := int64(len(ring))
	last := ring[len(ring)-1]
	lap := last.sum + b.cost[last.state]
	for offset, entry := range ring {
		root := &b.nodes[entry.state]
		if root.request == 0 && root.child == 0 {
			continue
		}
		path = append(path[:0], point{entry.state, 0})
		for len(path) > 0 {
			d := len(path) - 1
			here := path[d]
			node := &b.nodes[here.state]
			if node.child != 0 {
				v := int(node.child - 1)
				node.child = b.nodes[v].sibling
				path = append(path, point{v, here.sum + b.cost[v]})
				continue
			}
			for ref := node.request; ref != 0; {
				id := int(ref - 1)
				ticks := b.queries[id][1]
				if ticks <= int64(d) {
					end := path[d-int(ticks)]
					b.final[id] = end.state
					b.totals[id].set(here.sum-end.sum, 0, 0)
				} else {
					// Extend the forward prefix past the end of the ring.
					pos := int64(offset) + ticks - int64(d)
					end := ring[pos%length]
					b.final[id] = end.state
					b.totals[id].set(here.sum+end.sum-entry.sum, pos/length, lap)
				}
				ref = b.earlier[id]
			}
			path = path[:d]
		}
	}
}

// Solve returns the final state and the signed total of all departures,
// in request order. Inputs are read only and there is no persistent index.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	count := len(queries)
	b := batch{
		cost: cost, queries: queries,
		final: make([]int, count), totals: make([]amount, count),
	}
	sums := make([]*big.Int, count)
	var rings []point
	sparse := 16*count <= len(next)
	for i, query := range queries {
		x, t := int(query[0]), query[1]
		sums[i] = &b.totals[i].value
		switch {
		case t == 0:
			b.final[i] = x
			continue
		case next[x] == x:
			b.final[i] = x
			b.totals[i].set(0, t, cost[x])
			continue
		case t == 1:
			b.final[i] = next[x]
			b.totals[i].set(cost[x], 0, 0)
			continue
		case t == 2:
			y := next[x]
			b.final[i] = next[y]
			b.totals[i].set(cost[x]+cost[y], 0, 0)
			continue
		}
		if sparse && b.nodes == nil && b.probe(next, i, x, t) {
			continue
		}
		if b.nodes == nil {
			b.nodes = make([]links, len(next))
			b.earlier = make([]int32, count)
			// The rings and one tree path together need at most n+1 slots.
			rings = make([]point, 0, len(next)+1)
		}
		tag := int32(i + 1)
		b.earlier[i] = b.nodes[x].request
		b.nodes[x].request = tag
		if b.nodes[x].mark == 0 {
			rings = b.discover(next, x, tag, rings)
		}
	}

	path := rings[len(rings):]
	for len(rings) > 0 {
		k := -int(b.nodes[rings[0].state].mark)
		b.answerRing(rings[:k], path)
		rings = rings[k:]
	}
	return b.final, sums
}
