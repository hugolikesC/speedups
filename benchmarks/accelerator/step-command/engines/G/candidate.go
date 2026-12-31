// Package engine advances exact affine schedules with bounded binary powers.
package engine

import (
	"math/big"
	"math/bits"
	"slices"
)

const (
	maxSide  = 17 // sixteen fields and a homogeneous coordinate
	maxWidth = 4096
)

// A matrix has n columns, a state has just one. Each has n rows.
// A nonempty wide slice holds exact integers. An empty slice allows
// machine arithmetic while retaining any storage for later promotion.
type grid struct {
	width          int
	words          []int64
	wide           []big.Int
	mask           [maxSide]uint32
	rowMax, colMax [maxSide]uint64
}

func newGrid(n, width int) *grid {
	return &grid{width: width, words: make([]int64, n*width)}
}

func (g *grid) indexWords() {
	g.wide = g.wide[:0]
	g.colMax = [maxSide]uint64{}
	for i, start := 0, 0; start < len(g.words); i, start = i+1, start+g.width {
		var mask uint32
		var peak uint64
		for j, value := range g.words[start : start+g.width] {
			if value == 0 {
				continue
			}
			// The word path only produces magnitudes below 2^63.
			if value < 0 {
				value = -value
			}
			magnitude := uint64(value)
			mask |= 1 << j
			peak = max(peak, magnitude)
			g.colMax[j] = max(g.colMax[j], magnitude)
		}
		g.mask[i], g.rowMax[i] = mask, peak
	}
}

// Only literal input steps are loaded here. Their last row is always
// [0, ..., 0, 1], making simultaneous offsets part of ordinary products.
func (g *grid) load(step [][]int64) {
	for i, row := range step {
		copy(g.words[i*g.width:], row)
	}
	g.words[len(g.words)-1] = 1
	g.indexWords()
}

// For any dot product, sum_k max_i |a[i,k]| max_j |b[k,j]| bounds
// each product and every partial sum, even when signs vary.
func fitsWords(a, b *grid) bool {
	if len(a.wide) != 0 || len(b.wide) != 0 {
		return false
	}
	budget := uint64(1<<63 - 1)
	for k := 0; k < a.width; k++ {
		hi, lo := bits.Mul64(a.colMax[k], b.rowMax[k])
		if hi != 0 || lo > budget {
			return false
		}
		budget -= lo
	}
	return true
}

func wordProduct(out, a, b *grid) {
	n, w := a.width, b.width
	clear(out.words)
	for i := 0; i < n; i++ {
		row := out.words[i*w : (i+1)*w]
		for active := a.mask[i]; active != 0; active &= active - 1 {
			k := bits.TrailingZeros32(active)
			factor := a.words[i*n+k]
			if w == 1 {
				row[0] += factor * b.words[k]
				continue
			}
			source := b.words[k*w : (k+1)*w]
			occupied := b.mask[k]
			if bits.OnesCount32(occupied)*2 >= w {
				for j, x := range source {
					row[j] += factor * x
				}
			} else {
				for occupied != 0 {
					j := bits.TrailingZeros32(occupied)
					row[j] += factor * source[j]
					occupied &= occupied - 1
				}
			}
		}
	}
	out.indexWords()
}

// The returned integer is read-only for the caller.
func (g *grid) read(index int, scratch *big.Int) *big.Int {
	if len(g.wide) != 0 {
		return &g.wide[index]
	}
	return scratch.SetInt64(g.words[index])
}

// out never aliases either input. A single temporary can grow beyond
// 4096 bits during cancellation, but no partial sum exceeds 8197 bits.
func wideProduct(out, a, b *grid) bool {
	if out.wide == nil {
		out.wide = make([]big.Int, len(out.words))
	} else {
		out.wide = out.wide[:len(out.words)]
	}
	var left, right, term big.Int
	n, w := a.width, b.width
	narrow := true
	for i := 0; i < n; i++ {
		row := out.wide[i*w : (i+1)*w]
		for j := range row {
			row[j].SetInt64(0)
		}
		for active := a.mask[i]; active != 0; active &= active - 1 {
			k := bits.TrailingZeros32(active)
			x := a.read(i*n+k, &left)
			for occupied := b.mask[k]; occupied != 0; occupied &= occupied - 1 {
				j := bits.TrailingZeros32(occupied)
				y := b.read(k*w+j, &right)
				cell := &row[j]
				if cell.Sign() == 0 {
					cell.Mul(x, y)
				} else {
					term.Mul(x, y)
					cell.Add(cell, &term)
				}
			}
		}
		var mask uint32
		for j := range row {
			width := row[j].BitLen()
			if width > maxWidth {
				return false
			}
			if width > 63 {
				narrow = false
			}
			if width != 0 {
				mask |= 1 << j
			}
		}
		out.mask[i] = mask
	}
	// A reset or exact cancellation may make later word products safe.
	if narrow {
		for i := range out.wide {
			out.words[i] = out.wide[i].Int64()
		}
		out.indexWords()
	}
	return true
}

func product(out, a, b *grid) bool {
	if fitsWords(a, b) {
		wordProduct(out, a, b)
		return true
	}
	return wideProduct(out, a, b)
}

// Advance applies exactly ticks steps, restarting the schedule each period.
// A false result reports an oversized completed state or transformation.
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	d := len(state)
	if ticks <= 1 {
		// One literal step costs at most 16*10^12 + 10^6 in magnitude.
		answer := make([]*big.Int, d)
		for i, x := range state {
			if ticks == 1 {
				row := schedule[0][i]
				x = row[d]
				for j, v := range state {
					x += row[j] * v
				}
			}
			answer[i] = big.NewInt(x)
		}
		return answer, true
	}

	n := d + 1
	v, next := newGrid(n, 1), newGrid(n, 1)
	copy(v.words, state)
	v.words[d] = 1
	v.indexWords()
	period := int64(len(schedule))
	count, tail := ticks/period, ticks%period
	// A one-step schedule needs neither later stages nor a residual.
	var literal *grid
	if period > 1 {
		literal = newGrid(n, n)
	}
	if count < 2 {
		// At most 31 literal steps. Even dense inputs stay below 800 bits.
		tail = ticks
	} else {
		power, tmp := newGrid(n, n), newGrid(n, n)
		power.load(schedule[0])
		for _, step := range schedule[1:] {
			literal.load(step)
			if !product(tmp, literal, power) {
				return nil, false
			}
			power, tmp = tmp, power
		}
		for {
			if count&1 != 0 {
				if !product(next, power, v) {
					return nil, false
				}
				v, next = next, v
			}
			count >>= 1
			if count == 0 {
				break
			}
			if !product(tmp, power, power) {
				return nil, false
			}
			// An idempotent power absorbs every remaining positive count.
			if len(tmp.wide) == 0 && len(power.wide) == 0 && slices.Equal(tmp.words, power.words) {
				count = 1
			}
			power, tmp = tmp, power
		}
	}

	for i := int64(0); i < tail; i++ {
		literal.load(schedule[i%period])
		if !product(next, literal, v) {
			return nil, false
		}
		v, next = next, v
	}
	result := make([]*big.Int, d)
	for i := range result {
		if len(v.wide) == 0 {
			result[i] = big.NewInt(v.words[i])
		} else {
			result[i] = new(big.Int).Set(&v.wide[i])
		}
	}
	return result, true
}
