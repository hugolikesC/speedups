// Package expert totals signed spacing adjustments on circular bulletins.
package expert

import (
	"math/big"
	"math/bits"
)

// Give every result its own word storage, including on 32-bit builds.
type pixels struct {
	number big.Int
	space  [64 / bits.UintSize]big.Word
}

func (p *pixels) set(x int64) *big.Int {
	if x == 0 {
		return &p.number
	}
	negative := x < 0
	if negative {
		x = -x
	}
	for i := range p.space {
		p.space[i] = big.Word(uint64(x) >> (bits.UintSize * i))
	}
	p.number.SetBits(p.space[:])
	if negative {
		p.number.Neg(&p.number)
	}
	return &p.number
}

// Generated lines have absolute adjustment at most 135. Keep a wide
// final product available for larger weights on the same graph shape.
func (p *pixels) finish(part, laps, delta, length int64) *big.Int {
	limit := 135 * length
	if laps == 0 || (-limit <= delta && delta <= limit) {
		return p.set(part + laps*delta)
	}
	var factor big.Int
	p.number.SetInt64(delta)
	p.number.Mul(&p.number, factor.SetInt64(laps))
	return p.number.Add(&p.number, factor.SetInt64(part))
}

// Each word has at most one circular run of predecessor words. Both the
// run cursor and the query head use one-based indices with zero for empty.
type directory struct {
	cursor int32
	head   int32
}

type stop struct {
	word   int
	adjust int64
}

type bulletin struct {
	next    []int
	cost    []int64
	queries [][2]int64
	index   []directory
	ends    []int
	totals  []*big.Int
	values  []pixels
}

// Consume one predecessor and retain just the next position in its run.
// A constant successor map is handled directly before building the index.
func (b *bulletin) take(word int) int {
	prev := int(b.index[word].cursor) - 1
	if prev < 0 {
		return -1
	}
	following := prev + 1
	if following == len(b.next) {
		following = 0
	}
	if b.next[following] == word {
		b.index[word].cursor = int32(following + 1)
	} else {
		b.index[word].cursor = 0
	}
	return prev
}

// The path at depth d stores the d departures to this entry minus the
// cycle prefix before the entry. Subtracting two entries cancels the shift.
func (b *bulletin) branch(ring, path []stop, rotation, blocked int, lap int64) {
	start := ring[rotation]
	path[0] = stop{start.word, -start.adjust}
	length := int64(len(ring))
	depth := 0
	for {
		here := path[depth]
		head := b.index[here.word].head
		if head < 0 {
			head = ^head
		}
		for head != 0 {
			i := int(head) - 1
			head = int32(b.ends[i])
			ticks := b.queries[i][1]
			if ticks <= int64(depth) {
				end := path[depth-int(ticks)]
				b.ends[i] = end.word
				b.totals[i] = b.values[i].set(here.adjust - end.adjust)
			} else {
				position := ticks - int64(depth) + int64(rotation)
				turns := position / length
				end := ring[position-turns*length]
				b.ends[i] = end.word
				b.totals[i] = b.values[i].finish(here.adjust+end.adjust, turns, lap, length)
			}
		}

		// Descend only into trees. The preceding ring word is the sole
		// cycle edge into this branch and has its own traversal.
		for {
			child := b.take(path[depth].word)
			if child == blocked {
				continue
			}
			if child >= 0 {
				path[depth+1] = stop{child, path[depth].adjust + b.cost[child]}
				depth++
				break
			}
			if depth == 0 {
				return
			}
			depth--
		}
	}
}

func (b *bulletin) cover(start int, scratch []stop) {
	// No previous component can contain an unanswered request. Mark
	// words on this walk reversibly by complementing their query heads.
	v := start
	for b.index[v].head >= 0 {
		b.index[v].head = ^b.index[v].head
		v = b.next[v]
	}
	entry := v
	var lap int64
	length := 0
	for {
		scratch[length] = stop{v, lap}
		length++
		lap += b.cost[v]
		v = b.next[v]
		if v == entry {
			break
		}
	}
	ring, path := scratch[:length], scratch[length:]
	previous := ring[length-1].word
	for rotation, item := range ring {
		b.branch(ring, path, rotation, previous, lap)
		previous = item.word
	}
}

// Solve assumes the circular order of line ends given by maximal fitting
// lines. Neither the widths nor the bulletin's column measure are required.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	// Even a line of four-pixel words with minimum gaps advances at
	// most 46 words. A walk of n/46 lines cannot repeat before its
	// last departure. Limit the sum of these short walks to n steps.
	short := int64(len(next) / max(46, len(queries)))
	b := bulletin{
		next: next, cost: cost, queries: queries,
		ends:   make([]int, len(queries)),
		totals: make([]*big.Int, len(queries)),
		values: make([]pixels, len(queries)),
	}
	for i, query := range queries {
		word, count := int(query[0]), query[1]
		if count == 0 {
			b.ends[i], b.totals[i] = word, &b.values[i].number
			continue
		}
		after := next[word]
		if count == 1 {
			b.ends[i], b.totals[i] = after, b.values[i].set(cost[word])
			continue
		}
		second := next[after]
		switch {
		case count == 2:
			b.ends[i], b.totals[i] = second, b.values[i].set(cost[word]+cost[after])
		case after == second:
			b.ends[i] = after
			b.totals[i] = b.values[i].finish(cost[word], count-1, cost[after], 1)
		case second == word:
			// Two alternating lines may form a whole component.
			var extra int64
			b.ends[i] = word
			if count&1 != 0 {
				b.ends[i], extra = after, cost[word]
			}
			b.totals[i] = b.values[i].finish(extra, count/2, cost[word]+cost[after], 2)
		case count <= short:
			adjust := cost[word] + cost[after]
			word = second
			for left := count - 2; left > 0; left-- {
				adjust += cost[word]
				word = next[word]
			}
			b.ends[i], b.totals[i] = word, b.values[i].set(adjust)
		default:
			if b.index == nil {
				b.index = make([]directory, len(next))
			}
			// The destination is free to store a link until this query is answered.
			b.ends[i] = int(b.index[word].head)
			b.index[word].head = int32(i + 1)
		}
	}
	if b.index != nil {
		last := next[len(next)-1]
		for i, end := range next {
			if end != last {
				b.index[end].cursor = int32(i + 1)
				last = end
			}
		}
		scratch := make([]stop, len(next)+1)
		for i, query := range queries {
			if b.totals[i] == nil {
				b.cover(int(query[0]), scratch)
			}
		}
	}
	return b.ends, b.totals
}
