package expert

import (
	"math/big"
	"math/bits"
)

// A run is a maximal sequence of consecutive sensors. Its final departure
// either closes this circuit or joins an earlier run in the same sorter.
type run struct {
	end    int
	enter  int64 // x + steps at the first circuit sensor
	origin int64 // subtract from x + steps to obtain a linear circuit position
	base   int
	period int64
	lap    int64
	safe   int64
}

type sensor struct {
	id        int
	potential int64
}

type layout struct {
	next  []int
	cost  []int64
	pages []*[256]sensor
	runs  []run
}

func (g *layout) cell(x int) *sensor {
	p := g.pages[x>>8]
	if p == nil {
		p = new([256]sensor)
		g.pages[x>>8] = p
	}
	return &p[x&255]
}

// Every nonclosing edge adds its cost to the potential. The closing edge
// adds its cost minus one complete lap. Feeder recursion strictly decreases
// the run index and never leaves the current sorter.
func (g *layout) build(x int) {
	start, end := x, x+1
	for start > 0 && g.next[start-1] == start {
		start--
	}
	for g.next[end-1] == end {
		end++
	}
	target := g.next[end-1]
	if target == start {
		id := len(g.runs)
		var lap int64
		for v := start; v < end; v++ {
			*g.cell(v) = sensor{id, lap}
			lap += g.cost[v]
		}
		magnitude := lap
		if magnitude < 0 {
			magnitude = -magnitude
		}
		limit := int64(9_000_000_000_000_000_000) / max(1, magnitude)
		g.runs = append(g.runs, run{
			end: end, enter: int64(start), origin: int64(start), base: start,
			period: int64(end - start), lap: lap, safe: limit,
		})
		return
	}

	join := g.cell(target)
	if join.id == 0 {
		g.build(target)
	}
	r := g.runs[join.id]
	// Crossing this junction changes x + steps by target - end.
	shift := int64(end - target)
	r.end = end
	r.enter = max(int64(end), r.enter+shift)
	r.origin += shift
	id := len(g.runs)
	p := join.potential
	for v := end - 1; v >= start; v-- {
		p -= g.cost[v]
		*g.cell(v) = sensor{id, p}
	}
	g.runs = append(g.runs, r)
}

// Solve returns one state and an independently mutable signed delay per request.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	states := make([]int, len(queries))
	values := make([]big.Int, len(queries))
	sums := make([]*big.Int, len(queries))
	const words = 64 / bits.UintSize
	var backing []big.Word
	var g layout
	var a, b big.Int

	for i, q := range queries {
		x, t := int(q[0]), q[1]
		z := &values[i]
		sums[i] = z
		if t == 0 {
			states[i] = x
			continue
		}
		var result int64
		if t == 1 {
			states[i], result = next[x], cost[x]
		} else if t == 2 {
			y := next[x]
			if y == x {
				states[i], result = x, 2*cost[x]
			} else {
				states[i], result = next[y], cost[x]+cost[y]
			}
		} else {
			if g.pages == nil {
				g.next, g.cost = next, cost
				g.pages = make([]*[256]sensor, (len(next)+255)/256)
				// The zero ID denotes an unbuilt run.
				g.runs = make([]run, 1, min(len(next)/4+3, 2*len(queries)+4))
			}
			from := g.cell(x)
			if from.id == 0 {
				g.build(x)
			}
			r := g.runs[from.id]
			pos := int64(x) + t
			var dest int
			var wraps int64
			switch {
			case pos < int64(r.end):
				dest = int(pos)
			case pos >= r.enter:
				position := pos - r.origin
				wraps = position / r.period
				dest = r.base + int(position-wraps*r.period)
			default:
				// The parcel stops in a feeder. Skip complete lines only.
				dest = int(pos)
				for dest >= r.end {
					y := next[r.end-1]
					dest -= r.end - y
					r = g.runs[g.cell(y).id]
				}
			}
			states[i] = dest
			result = g.cell(dest).potential - from.potential
			if wraps > r.safe {
				z.Mul(a.SetInt64(wraps), b.SetInt64(r.lap))
				z.Add(z, a.SetInt64(result))
				continue
			}
			result += wraps * r.lap
		}
		if result != 0 {
			if backing == nil {
				backing = make([]big.Word, len(queries)*words)
			}
			// Restrict capacity too, so later writes cannot reach a neighbor.
			off := i * words
			z.SetBits(backing[off : off : off+words])
			z.SetInt64(result)
		}
	}
	return states, sums
}
