// Package engine answers batches of weighted successor queries.
package engine

import (
	"math/big"
	"math/bits"
)

// One magnitude buffer per result, with no shared capacity between answers.
// Even a rotated cycle count covers fewer than 10^15 + 200001 departures.
const halfWords = 64 / bits.UintSize

type amount struct {
	value big.Int
	words [2 * halfWords]big.Word
}

func (a *amount) store(hi, lo uint64, negative bool) *big.Int {
	for j := range halfWords {
		a.words[j] = big.Word(lo >> (j * bits.UintSize))
		a.words[halfWords+j] = big.Word(hi >> (j * bits.UintSize))
	}
	z := a.value.SetBits(a.words[:])
	if negative {
		z.Neg(z)
	}
	return z
}

// total forms part + turns*lap. Both part and lap have magnitude below
// 10^12, so negation is safe. Only the repeated product needs two words.
func (a *amount) total(part, turns, lap int64) *big.Int {
	if turns == 0 || lap == 0 {
		if part < 0 {
			return a.store(0, uint64(-part), true)
		}
		return a.store(0, uint64(part), false)
	}
	negative := lap < 0
	if negative {
		lap, part = -lap, -part
	}
	hi, lo := bits.Mul64(uint64(turns), uint64(lap))
	if part >= 0 {
		low, carry := bits.Add64(lo, uint64(part), 0)
		return a.store(hi+carry, low, negative)
	}
	sub := uint64(-part)
	if hi == 0 && lo < sub {
		return a.store(0, sub-lo, !negative)
	}
	low, borrow := bits.Sub64(lo, sub, 0)
	return a.store(hi-borrow, low, negative)
}

// Links are one-based. An unseen vertex has tag zero. Cycle vertices have
// no reverse-tree parent, so the entry's sibling can link component roots.
type links struct {
	tag, child, sibling, bucket int32
}

type prefix struct {
	vertex int
	sum    int64
}

const smallLimit = 32

// A sparse batch of short trips need not initialize a graph index. Check
// exact vertex IDs on every possible repeat, even if two IDs share a bit.
func shortTrip(next []int, cost []int64, v, steps int) (int, int64) {
	var trail [smallLimit]prefix
	var seen uint64
	var sum int64
	for i := 0; i < steps; i++ {
		bit := uint64(1) << (v & 63)
		if seen&bit != 0 {
			for j := 0; j < i; j++ {
				if trail[j].vertex == v {
					length := i - j
					turns := (steps - j) / length
					target := trail[j+(steps-j)%length]
					return target.vertex, target.sum + int64(turns)*(sum-trail[j].sum)
				}
			}
		}
		seen |= bit
		trail[i] = prefix{v, sum}
		sum += cost[v]
		v = next[v]
	}
	return v, sum
}

type batch struct {
	next    []int
	cost    []int64
	queries [][2]int64
	nodes   []links
	roots   int32
	reached int
	ends    []int
	totals  []*big.Int
	amounts []amount
}

// Follow only new vertices. Meeting this walk's own tag identifies the
// first cycle vertex. Link the new tail backwards, excluding cycle edges.
func (b *batch) discover(start int, tag int32) {
	stop := start
	for b.nodes[stop].tag == 0 {
		b.nodes[stop].tag = tag
		b.reached++
		stop = b.next[stop]
	}
	if b.nodes[stop].tag == tag {
		b.nodes[stop].sibling = b.roots
		b.roots = int32(stop + 1)
	}
	for v := start; v != stop; {
		parent := b.next[v]
		b.nodes[v].sibling = b.nodes[parent].child
		b.nodes[parent].child = int32(v + 1)
		v = parent
	}
}

// Lay out the forward cycle followed by a DFS path growing away from it.
// A path entry sums departures towards the root, excluding the root.
func (b *batch) component(root int, workspace []prefix) {
	var lap int64
	size := 0
	for v := root; ; {
		workspace[size] = prefix{v, lap}
		size++
		lap += b.cost[v]
		v = b.next[v]
		if v == root {
			break
		}
	}
	cycle, path := workspace[:size], workspace[size:]
	for phase, origin := range cycle {
		path[0] = prefix{origin.vertex, 0}
		depth := 0
		for {
			cur := path[depth]
			for head := int(b.nodes[cur.vertex].bucket); head != 0; {
				i := head - 1
				head = b.ends[i] // save link before replacing it with the answer
				t := b.queries[i][1]
				if t <= int64(depth) {
					target := path[depth-int(t)]
					b.ends[i] = target.vertex
					b.totals[i] = b.amounts[i].total(cur.sum-target.sum, 0, 0)
				} else {
					// Rotate the entry to the cycle origin, then subtract
					// the prefix introduced by that change of coordinates.
					k := t - int64(depth) + int64(phase)
					turns := k / int64(size)
					target := cycle[k-turns*int64(size)]
					b.ends[i] = target.vertex
					b.totals[i] = b.amounts[i].total(cur.sum+target.sum-origin.sum, turns, lap)
				}
			}

			// Each edge is removed just before descending. An ancestor
			// reached by backtracking has already answered its bucket.
			for depth >= 0 && b.nodes[path[depth].vertex].child == 0 {
				depth--
			}
			if depth < 0 {
				break
			}
			parent := path[depth]
			child := int(b.nodes[parent.vertex].child) - 1
			b.nodes[parent.vertex].child = b.nodes[child].sibling
			depth++
			path[depth] = prefix{child, parent.sum + b.cost[child]}
		}
	}
}

// Solve returns the destination and exact departure cost of every query.
// All scratch storage is local to this call, including the query buckets.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	b := batch{
		next: next, cost: cost, queries: queries,
		ends:    make([]int, len(queries)),
		totals:  make([]*big.Int, len(queries)),
		amounts: make([]amount, len(queries)),
	}
	for i, query := range queries {
		x, t := int(query[0]), query[1]
		if t == 0 {
			b.ends[i], b.totals[i] = x, &b.amounts[i].value
			continue
		}
		y := next[x]
		if t == 1 {
			b.ends[i], b.totals[i] = y, b.amounts[i].total(cost[x], 0, 0)
			continue
		}
		if y == x {
			b.ends[i], b.totals[i] = x, b.amounts[i].total(0, t, cost[x])
			continue
		}
		z := next[y]
		switch {
		case t == 2:
			b.ends[i], b.totals[i] = z, b.amounts[i].total(cost[x]+cost[y], 0, 0)
		case z == y:
			b.ends[i], b.totals[i] = y, b.amounts[i].total(cost[x], t-1, cost[y])
		case z == x:
			var part int64
			end := x
			if t&1 != 0 {
				end, part = y, cost[x]
			}
			b.ends[i], b.totals[i] = end, b.amounts[i].total(part, t/2, cost[x]+cost[y])
		case t <= smallLimit && len(queries)*smallLimit <= len(next):
			end, part := shortTrip(next, cost, x, int(t))
			b.ends[i], b.totals[i] = end, b.amounts[i].total(part, 0, 0)
		default:
			if b.nodes == nil {
				b.nodes = make([]links, len(next))
			}
			// The destination array doubles as the pending query links.
			b.ends[i] = int(b.nodes[x].bucket)
			b.nodes[x].bucket = int32(i + 1)
			if b.nodes[x].tag == 0 {
				b.discover(x, int32(i+1))
			}
		}
	}
	if b.reached != 0 {
		workspace := make([]prefix, b.reached+1)
		for b.roots != 0 {
			root := int(b.roots) - 1
			b.roots = b.nodes[root].sibling
			b.component(root, workspace)
		}
	}
	return b.ends, b.totals
}
