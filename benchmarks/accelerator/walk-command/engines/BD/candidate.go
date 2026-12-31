package engine

import (
	"math/big"
	"math/bits"
)

// Each result owns its own words, even if several results are equal.
// Bind the words only after the backing array is in its final location.
type amountBD struct {
	value big.Int
	words [128 / bits.UintSize]big.Word
}

func (a *amountBD) put(hi, lo uint64, negative bool) {
	w := a.words[:]
	if bits.UintSize == 64 {
		w[0], w[1] = big.Word(lo), big.Word(hi)
	} else {
		for i, part := range [2]uint64{lo, hi} {
			w[2*i], w[2*i+1] = big.Word(uint32(part)), big.Word(part>>32)
		}
	}
	a.value.SetBits(w)
	if negative {
		a.value.Neg(&a.value)
	}
}

func (a *amountBD) small(v int64) {
	if v < 0 {
		a.put(0, uint64(-v), true)
	} else {
		a.put(0, uint64(v), false)
	}
}

// base contains only the stem and the incomplete final turn.
func (a *amountBD) finish(base, turns, rate, ticks int64) {
	const safeTicks = (1<<63 - 1) / 1_000_000
	if ticks <= safeTicks || rate == 0 || turns == 0 {
		a.small(base + turns*rate)
		return
	}
	negative := rate < 0
	if negative {
		rate, base = -rate, -base
	}
	hi, lo := bits.Mul64(uint64(turns), uint64(rate))
	if base >= 0 {
		var carry uint64
		lo, carry = bits.Add64(lo, uint64(base), 0)
		hi += carry
	} else if sub := uint64(-base); hi == 0 && lo < sub {
		lo = sub - lo
		negative = !negative
	} else {
		var borrow uint64
		lo, borrow = bits.Sub64(lo, sub, 0)
		hi -= borrow
	}
	a.put(hi, lo, negative)
}

type pointBD struct {
	state int
	sum   int64
}

// Only a small fixed number of departures may be attempted here.
// A mask collision causes a bounded exact comparison, never a false cycle.
func shortBD(next []int, cost []int64, x int, ticks int64, path []pointBD, out *amountBD) (int, bool) {
	var mask uint64
	var sum int64
	for i := 0; ; i++ {
		if int64(i) == ticks {
			out.small(sum)
			return x, true
		}
		bit := uint64(1) << (uint(x) & 63)
		if mask&bit != 0 {
			for j := i - 1; j >= 0; j-- {
				if path[j].state == x {
					period := int64(i - j)
					left := ticks - int64(j)
					turns := left / period
					end := path[j+int(left-turns*period)]
					out.finish(end.sum, turns, sum-path[j].sum, ticks)
					return end.state, true
				}
			}
		}
		if i == len(path) {
			return 0, false
		}
		mask |= bit
		path[i] = pointBD{x, sum}
		sum += cost[x]
		x = next[x]
	}
}

// Positive links are one-based. A negative head marks a discovered vertex
// with no pending requests. A cycle representative uses sibling for roots.
type vertexBD struct {
	head, child, sibling int32
}

// Solve returns state and departure total at each requested horizon.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	ends := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	cells := make([]amountBD, len(queries))
	var tiny [16]pointBD
	var graph []vertexBD
	var roots int32
	reached := 0
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		a := &cells[i]
		sums[i] = &a.value
		switch {
		case t == 0:
			ends[i] = x
			continue
		case t == 1:
			ends[i] = next[x]
			a.small(cost[x])
			continue
		case next[x] == x:
			ends[i] = x
			a.finish(0, t, cost[x], t)
			continue
		case t <= int64(len(tiny)) || (graph == nil && len(queries) <= 8):
			if end, ok := shortBD(next, cost, x, t, tiny[:], a); ok {
				ends[i] = end
				continue
			}
		}

		if graph == nil {
			graph = make([]vertexBD, len(next))
		}
		// Stop at a previously indexed component or the first repeated
		// state of this walk. Link only the newly discovered tree edges.
		tag := -int32(i + 1)
		v := x
		for graph[v].head == 0 {
			graph[v].head = tag
			reached++
			v = next[v]
		}
		if graph[v].head == tag {
			graph[v].sibling = roots
			roots = int32(v + 1)
		}
		for u := x; u != v; u = next[u] {
			p := next[u]
			graph[u].sibling = graph[p].child
			graph[p].child = int32(u + 1)
		}
		// Use the answer slot as a link until its answer is known.
		ends[i] = int(graph[x].head)
		graph[x].head = int32(i + 1)
	}
	if graph == nil {
		return ends, sums
	}

	// A cycle and a reverse path share just their anchor, stored twice.
	scratch := make([]pointBD, reached+1)
	for roots != 0 {
		root := int(roots) - 1
		roots = graph[root].sibling
		size := 0
		var total int64
		for v := root; ; {
			scratch[size] = pointBD{v, total}
			size++
			total += cost[v]
			v = next[v]
			if v == root {
				break
			}
		}
		cycle, path := scratch[:size], scratch[size:]
		for k, anchor := range cycle {
			depth := 0
			path[0] = pointBD{anchor.state, 0}
			for {
				cur := path[depth]
				for link := int(graph[cur.state].head); link > 0; {
					i := link - 1
					link = ends[i]
					t := queries[i][1]
					if t <= int64(depth) {
						end := path[depth-int(t)]
						ends[i] = end.state
						cells[i].small(cur.sum - end.sum)
						continue
					}
					left := t - int64(depth)
					turns := left / int64(size)
					j := k + int(left-turns*int64(size))
					base := cur.sum - anchor.sum
					if j >= size {
						j -= size
						base += total
					}
					end := cycle[j]
					ends[i] = end.state
					cells[i].finish(base+end.sum, turns, total, t)
				}
				// Pop exhausted ancestors, then consume one child link.
				for depth >= 0 && graph[path[depth].state].child == 0 {
					depth--
				}
				if depth < 0 {
					break
				}
				parent := path[depth]
				child := int(graph[parent.state].child) - 1
				graph[parent.state].child = graph[child].sibling
				depth++
				path[depth] = pointBD{child, parent.sum + cost[child]}
			}
		}
	}
	return ends, sums
}
