package engine

import (
	"math/big"
	"math/bits"
)

// A grid holds either a homogeneous affine matrix or a single state
// column. Only entries marked by the masks are live. The last row always
// contains a single 1 at the end, even when other cells are recycled.
type grid struct {
	width       int
	cells       []big.Int
	row, col    [17]uint32
	spare, term big.Int
}

func newGrid(d, width int) *grid {
	g := &grid{width: width, cells: make([]big.Int, (d+1)*width)}
	g.cells[len(g.cells)-1].SetInt64(1)
	g.reset(d)
	return g
}

func (g *grid) reset(d int) {
	g.row, g.col = [17]uint32{}, [17]uint32{}
	g.row[d] = 1 << (g.width - 1)
	g.col[g.width-1] = 1 << d
}

func (g *grid) put(i, j int, value int64) {
	if value != 0 {
		g.cells[i*g.width+j].SetInt64(value)
		g.row[i] |= 1 << j
		g.col[j] |= 1 << i
	}
}

func (g *grid) load(step [][]int64) {
	g.reset(len(step))
	for i, row := range step {
		for j, value := range row {
			g.put(i, j, value)
		}
	}
}

// product writes a*b into a distinct grid. Inputs may be the same grid.
// Accumulators alternate so no arithmetic receiver is an input operand.
func (out *grid) product(a, b *grid) bool {
	n, w := a.width, b.width
	out.reset(n - 1)
	for i := 0; i < n-1; i++ {
		var cols uint32
		for r := a.row[i]; r != 0; r &= r - 1 {
			cols |= b.row[bits.TrailingZeros32(r)]
		}
		for ; cols != 0; cols &= cols - 1 {
			j := bits.TrailingZeros32(cols)
			common := a.row[i] & b.col[j] // nonempty by construction
			sum, next := &out.cells[i*w+j], &out.spare
			// Choose a starting buffer that leaves the last sum in out.
			if bits.OnesCount32(common)&1 == 0 {
				sum, next = next, sum
			}
			k := bits.TrailingZeros32(common)
			sum.Mul(&a.cells[i*n+k], &b.cells[k*w+j])
			for rest := common & (common - 1); rest != 0; rest &= rest - 1 {
				k = bits.TrailingZeros32(rest)
				x, y := &a.cells[i*n+k], &b.cells[k*w+j]
				if x.BitLen() == 1 {
					if x.Sign() > 0 {
						next.Add(sum, y)
					} else {
						next.Sub(sum, y)
					}
				} else {
					out.term.Mul(x, y)
					next.Add(sum, &out.term)
				}
				sum, next = next, sum
			}
			// Large terms can cancel. Test only the completed dot product.
			if sum.BitLen() > 4096 {
				return false
			}
			if sum.Sign() != 0 {
				out.row[i] |= 1 << j
				out.col[j] |= 1 << i
			}
		}
	}
	return true
}

// Try at most 32 literal steps. Before each one, every input magnitude
// is at most 5e11, so even 16 products plus the offset fit in int64.
func shortRun(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	var x, y [16]int64
	d := len(state)
	current, next := x[:d], y[:d]
	copy(current, state)
	for t := int64(0); t < ticks; t++ {
		for i, row := range schedule[t%int64(len(schedule))] {
			total := row[d]
			for j, factor := range row[:d] {
				total += factor * current[j]
			}
			if t+1 < ticks && (total < -500_000_000_000 || total > 500_000_000_000) {
				return nil
			}
			next[i] = total
		}
		current, next = next, current
	}
	result := make([]*big.Int, d)
	for i, v := range current {
		result[i] = big.NewInt(v)
	}
	return result
}

// Advance applies exactly ticks individual steps, starting at schedule[0].
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	if ticks <= 32 {
		if result := shortRun(state, schedule, ticks); result != nil {
			return result, true
		}
	}
	d := len(state)
	v, next := newGrid(d, 1), newGrid(d, 1)
	for i, x := range state {
		v.put(i, 0, x)
	}
	period := int64(len(schedule))
	power := newGrid(d, d+1)
	if count := ticks / period; count > 0 {
		power.load(schedule[0])
		work := newGrid(d, d+1)
		if period > 1 {
			step := newGrid(d, d+1)
			for _, rows := range schedule[1:] {
				step.load(rows)
				if !work.product(step, power) {
					return nil, false
				}
				power, work = work, power
			}
		}
		for {
			if count&1 != 0 {
				if !next.product(power, v) {
					return nil, false
				}
				v, next = next, v
			}
			count >>= 1
			if count == 0 {
				break
			}
			if !work.product(power, power) {
				return nil, false
			}
			power, work = work, power
		}
	}
	for _, rows := range schedule[:ticks%period] {
		power.load(rows)
		if !next.product(power, v) {
			return nil, false
		}
		v, next = next, v
	}
	result := make([]*big.Int, d)
	for i := range result {
		if v.row[i] == 0 {
			v.cells[i].SetInt64(0)
		}
		result[i] = &v.cells[i]
	}
	return result, true
}
