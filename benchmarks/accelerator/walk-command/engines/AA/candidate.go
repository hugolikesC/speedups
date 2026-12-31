package engine

import "math/big"

// A negative tag encodes a position on the unfinished walk. A positive
// tag identifies a cycle. Slot is the offset of the first cycle vertex.
type vertex struct {
	potential   int64
	tag, slot   int32
	depth, jump int32
}

type cycle struct {
	start, size int32
	cost        int64
}

type pathIndex struct {
	next     []int
	cost     []int64
	vertices []vertex
	order    []int32
	cycles   []cycle
	probe    int64
}

// An isolated short query needs no graph-sized scratch space. On a
// repeat, use the already observed prefix and one copy of the cycle.
func shortProbe(next []int, cost []int64, x, ticks int) (int, int64) {
	var path [8]int
	var prefix [8]int64
	var total int64
	for i := 0; i < ticks; i++ {
		for j := 0; j < i; j++ {
			if path[j] == x {
				turns := (ticks - j) / (i - j)
				end := j + (ticks-j)%(i-j)
				return path[end], prefix[end] + int64(turns)*(total-prefix[j])
			}
		}
		path[i], prefix[i] = x, total
		total += cost[x]
		x = next[x]
	}
	return x, total
}

// discover permanently indexes a walk up to its first merge or repeat.
// A short probe can finish the query before either event. Across the
// batch, at most len(next) provisional positions can be discarded.
func (g *pathIndex) discover(x int, ticks int64) (int, int64, bool) {
	start := len(g.order)
	limit := -1
	if ticks <= g.probe {
		limit = start + int(ticks)
	}
	for g.vertices[x].tag == 0 {
		g.vertices[x].tag = -1 - int32(len(g.order))
		g.order = append(g.order, int32(x))
		x = g.next[x]
		if len(g.order) == limit {
			var total int64
			for _, v := range g.order[start:] {
				total += g.cost[v]
				g.vertices[v].tag = 0
			}
			g.order = g.order[:start]
			return x, total, true
		}
	}

	stop := len(g.order)
	if tag := g.vertices[x].tag; tag < 0 {
		stop = int(-1 - tag)
		id := int32(len(g.cycles) + 1)
		var sum int64
		for pos, v := range g.order[stop:] {
			g.vertices[v] = vertex{potential: -sum, tag: id, slot: int32(pos), jump: v}
			sum += g.cost[v]
		}
		g.cycles = append(g.cycles, cycle{int32(stop), int32(len(g.order) - stop), sum})
	}

	// Prepend each tail vertex to its successor's chain of jump blocks.
	// Two equal leading blocks merge with the new edge into one block.
	parent := int32(x)
	for i := stop - 1; i >= start; i-- {
		v := g.order[i]
		p := g.vertices[parent]
		mid := g.vertices[p.jump]
		jump := parent
		if p.depth-mid.depth == mid.depth-g.vertices[mid.jump].depth {
			jump = mid.jump
		}
		g.vertices[v] = vertex{
			potential: g.cost[v] + p.potential, tag: p.tag, slot: p.slot,
			depth: p.depth + 1, jump: jump,
		}
		parent = v
	}
	return 0, 0, false
}

// Each potential covers at most 200000 distinct charges. Leave room
// for either sign of their difference before multiplying in int64.
func setTotal(dst *big.Int, offset, turns, unit int64) {
	if turns == 0 || unit == 0 {
		dst.SetInt64(offset)
		return
	}
	magnitude := unit
	if magnitude < 0 {
		magnitude = -magnitude
	}
	const room int64 = (1 << 63) - 1 - 400_000_000_000
	if turns <= room/magnitude {
		dst.SetInt64(offset + turns*unit)
		return
	}
	dst.Mul(big.NewInt(turns), big.NewInt(unit))
	if offset != 0 {
		dst.Add(dst, big.NewInt(offset))
	}
}

func (g *pathIndex) answer(x int, ticks int64, dst *big.Int) int {
	from := g.vertices[x]
	remaining := ticks - int64(from.depth)
	if remaining < 0 {
		goal := int32(-remaining)
		for g.vertices[x].depth > goal {
			j := g.vertices[x].jump
			if g.vertices[j].depth >= goal {
				x = int(j)
			} else {
				x = g.next[x]
			}
		}
		dst.SetInt64(from.potential - g.vertices[x].potential)
		return x
	}
	lap := g.cycles[from.tag-1]
	phase := remaining + int64(from.slot)
	turns := phase / int64(lap.size)
	pos := phase - turns*int64(lap.size)
	end := g.order[lap.start+int32(pos)]
	setTotal(dst, from.potential-g.vertices[end].potential, turns, lap.cost)
	return int(end)
}

// Solve returns independent signed totals and end vertices in query order.
func Solve(next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	ends := make([]int, len(queries))
	totals := make([]*big.Int, len(queries))
	if len(queries) == 0 {
		return ends, totals
	}
	values := make([]big.Int, len(queries))
	// Disjoint capacity-limited backing slices for the common small totals.
	words := make([]big.Word, len(queries))
	g := pathIndex{next: next, cost: cost, probe: int64(len(next) / len(queries))}
	for i, q := range queries {
		x, t := int(q[0]), q[1]
		dst := &values[i]
		totals[i] = dst
		if t == 0 {
			ends[i] = x
			continue
		}
		dst.SetBits(words[i : i : i+1])
		y := next[x]
		switch {
		case t == 1:
			ends[i] = y
			dst.SetInt64(cost[x])
		case y == x:
			ends[i] = x
			setTotal(dst, 0, t, cost[x])
		case t == 2:
			ends[i] = next[y]
			dst.SetInt64(cost[x] + cost[y])
		case g.vertices == nil && t <= 8 && t <= g.probe:
			end, total := shortProbe(next, cost, x, int(t))
			ends[i] = end
			dst.SetInt64(total)
		default:
			if g.vertices == nil {
				g.vertices = make([]vertex, len(next))
				g.order = make([]int32, 0, len(next))
			}
			if g.vertices[x].tag == 0 {
				if end, total, done := g.discover(x, t); done {
					ends[i] = end
					dst.SetInt64(total)
					continue
				}
			}
			ends[i] = g.answer(x, t, dst)
		}
	}
	return ends, totals
}
