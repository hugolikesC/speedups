// Package engine answers batches of signed deterministic workflow queries.
package engine

import (
	"math/big"
	"math/bits"
)

// Each answer owns its words, including spare capacity for a zero or small sum.
// The magnitude needs at most 70 bits, hence two 64-bit or three 32-bit words.
type amount struct {
	value big.Int
	words [1 + 64/bits.UintSize]big.Word
}

// Set a fresh result to base + turns*lap. Only this final product can be wide.
// The bounded path sums can be negated without overflowing int64.
func (z *amount) set(base, turns, lap int64) {
	negative := lap < 0
	if negative {
		lap, base = -lap, -base
	}
	hi, lo := bits.Mul64(uint64(turns), uint64(lap))
	if base >= 0 {
		var carry uint64
		lo, carry = bits.Add64(lo, uint64(base), 0)
		hi += carry
	} else {
		sub := uint64(-base)
		if hi == 0 && lo < sub {
			lo = sub - lo
			negative = !negative
		} else {
			var borrow uint64
			lo, borrow = bits.Sub64(lo, sub, 0)
			hi -= borrow
		}
	}
	if hi == 0 && lo == 0 {
		return
	}
	w := z.words[:]
	w[0] = big.Word(lo)
	if bits.UintSize == 64 {
		w[1] = big.Word(hi)
	} else {
		w[1], w[2] = big.Word(lo>>32), big.Word(hi)
	}
	z.value.SetBits(w)
	if negative {
		z.value.Neg(&z.value)
	}
}

// Links are one-based with zero denoting the end of a list. Cycle vertices
// have no parent in the forest, so a representative can link the cycle list.
type vertex struct {
	stamp, child, sibling, job int32
}

type point struct {
	node int
	sum  int64
}

// Solve returns the state and sum of departure costs after each requested walk.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	end := make([]int, len(queries))
	sums := make([]*big.Int, len(queries))
	pool := make([]amount, len(queries))
	var forest []vertex
	var roots int32
	reached := 0

	for i, q := range queries {
		x, ticks := int(q[0]), q[1]
		sums[i] = &pool[i].value
		if ticks == 0 {
			end[i] = x
			continue
		}
		y := next[x]
		if ticks == 1 {
			end[i] = y
			pool[i].set(cost[x], 0, 0)
			continue
		}
		if y == x {
			end[i] = x
			pool[i].set(0, ticks, cost[x])
			continue
		}
		z := next[y]
		if ticks == 2 {
			end[i] = z
			pool[i].set(cost[x]+cost[y], 0, 0)
			continue
		}
		if z == y {
			end[i] = y
			pool[i].set(cost[x], ticks-1, cost[y])
			continue
		}
		if z == x {
			end[i] = x
			var odd int64
			if ticks&1 != 0 {
				end[i], odd = y, cost[x]
			}
			pool[i].set(odd, ticks/2, cost[x]+cost[y])
			continue
		}

		if forest == nil {
			forest = make([]vertex, len(next))
		}
		id := int32(i + 1)
		// Use each unfinished result slot as the next link at this start.
		end[i] = int(forest[x].job)
		forest[x].job = id
		if forest[x].stamp != 0 {
			continue
		}

		// A new walk hits an older component or repeats its own first
		// cycle vertex. Reverse only the edges before that first hit.
		v := x
		for forest[v].stamp == 0 {
			forest[v].stamp = id
			reached++
			v = next[v]
		}
		if forest[v].stamp == id {
			forest[v].sibling = roots
			roots = int32(v + 1)
		}
		for x != v {
			parent := next[x]
			forest[x].sibling = forest[parent].child
			forest[parent].child = int32(x + 1)
			x = parent
		}
	}

	if reached == 0 {
		return end, sums
	}

	// A cycle and a single path above one of its roots fit together.
	// The path holds an extra copy of its depth-zero root.
	scratch := make([]point, reached+1)
	for roots != 0 {
		root := int(roots) - 1
		roots = forest[root].sibling
		cycle := scratch[:0]
		var lap int64
		for v := root; ; {
			cycle = append(cycle, point{v, lap})
			lap += cost[v]
			v = next[v]
			if v == root {
				break
			}
		}

		period := int64(len(cycle))
		path := scratch[len(cycle):]
		for phase, anchor := range cycle {
			// Subtract the cycle phase prefix once. Path differences cancel it.
			path[0] = point{anchor.node, -anchor.sum}
			depth := 0
			for {
				current := path[depth]
				for link := int(forest[current.node].job); link != 0; {
					i := link - 1
					link = end[i]
					left := queries[i][1] - int64(depth)
					if left <= 0 {
						// A request stopping in the incoming tree ends at depth minus ticks.
						target := path[int(-left)]
						end[i] = target.node
						pool[i].set(current.sum-target.sum, 0, 0)
					} else {
						offset := left + int64(phase)
						turns := offset / period
						target := cycle[offset-turns*period]
						end[i] = target.node
						pool[i].set(current.sum+target.sum, turns, lap)
					}
				}

				// The child list is consumed in place, so backtracking needs
				// no per-node iterator or recursive call.
				for depth >= 0 && forest[path[depth].node].child == 0 {
					depth--
				}
				if depth < 0 {
					break
				}
				parent := path[depth]
				child := int(forest[parent.node].child) - 1
				forest[parent.node].child = forest[child].sibling
				depth++
				path[depth] = point{child, parent.sum + cost[child]}
			}
		}
	}
	return end, sums
}
