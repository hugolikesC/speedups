// Package engine advances a periodically repeated schedule of affine steps.
package engine

import (
	"math/big"
	"math/bits"
)

const maxBits = 4096

// addMul computes s+a*b in signed double width. The high word must
// extend the low word's sign for the result to fit a signed machine word.
func addMul(s, a, b int64) (int64, bool) {
	if a == 1 {
		v := s + b
		return v, (s^v)&(b^v) >= 0
	}
	if a == -1 {
		v := s - b
		return v, (s^b)&(s^v) >= 0
	}
	hi, lo := bits.Mul64(uint64(a), uint64(b))
	hi -= uint64(a>>63) & uint64(b)
	hi -= uint64(b>>63) & uint64(a)
	lo, carry := bits.Add64(lo, uint64(s), 0)
	hi += uint64(s>>63) + carry
	return int64(lo), hi == uint64(int64(lo)>>63)
}

// Try a bounded number of steps with two short local buffers.
func shortRun(state []int64, schedule [][][]int64, ticks int) ([]*big.Int, bool) {
	var a, b [16]int64
	d := len(state)
	x, y := a[:d], b[:d]
	copy(x, state)
	for t := 0; t < ticks; t++ {
		for i, row := range schedule[t%len(schedule)] {
			sum := row[d]
			if t == 0 {
				// At most 16 products of magnitude 10^12 plus 10^6.
				for j, v := range x {
					sum += row[j] * v
				}
			} else {
				for j, v := range x {
					if row[j] != 0 {
						var ok bool
						sum, ok = addMul(sum, row[j], v)
						if !ok {
							return nil, false
						}
					}
				}
			}
			y[i] = sum
		}
		x, y = y, x
	}
	out := make([]*big.Int, d)
	for i, value := range x {
		out[i] = big.NewInt(value)
	}
	return out, true
}

// Only non-machine-sized entries need a big integer after a dot product.
// Large values are read-only once the destination block is complete.
type number struct {
	word int64
	wide *big.Int
}

type scratch struct {
	left, right, product big.Int
	sum                  *big.Int
}

func (tmp *scratch) accumulate(dst *number, a, b number) {
	if dst.wide == nil && a.wide == nil && b.wide == nil {
		if v, ok := addMul(dst.word, a.word, b.word); ok {
			dst.word = v
			return
		}
	}
	if dst.wide == nil {
		dst.wide = new(big.Int).SetInt64(dst.word)
		dst.word = 0
	}
	x, y := a.wide, b.wide
	if x == nil {
		x = tmp.left.SetInt64(a.word)
	}
	if y == nil {
		y = tmp.right.SetInt64(b.word)
	}
	// Rotate two receivers so the sum never overwrites either operand.
	if tmp.sum == nil {
		tmp.sum = new(big.Int)
	}
	tmp.sum.Add(dst.wide, tmp.product.Mul(x, y))
	dst.wide, tmp.sum = tmp.sum, dst.wide
}

// A state is a one-column block. An affine map has d+1 columns.
// Both end with an implicit operation preserving the constant one.
type block struct {
	width int
	cell  []number
	used  [17]uint32
}

func newBlock(d, width int) *block {
	b := &block{width: width, cell: make([]number, (d+1)*width)}
	b.cell[len(b.cell)-1].word = 1
	b.used[d] = 1 << (width - 1)
	return b
}

func (b *block) load(step [][]int64) {
	for i, row := range step {
		var mask uint32
		for j, v := range row {
			b.cell[i*b.width+j] = number{word: v}
			if v != 0 {
				mask |= 1 << j
			}
		}
		b.used[i] = mask
	}
}

// If every row resets a field or adds a fixed displacement to itself,
// collapse all remaining copies to one map. Only scale word-sized offsets,
// so the resulting entries have at most 63+50 bits of magnitude.
func (tmp *scratch) foldCounters(b *block, count int64) bool {
	d := b.width - 1
	linear := (uint32(1) << d) - 1
	for i := 0; i < d; i++ {
		mask := b.used[i] & linear
		if mask == 0 {
			continue
		}
		row := i * b.width
		if mask != 1<<i || b.cell[row+i].word != 1 || b.cell[row+d].wide != nil {
			return false
		}
	}
	for i := 0; i < d; i++ {
		if b.used[i]&linear != 0 && b.used[i]&(1<<d) != 0 {
			k := i*b.width + d
			var scaled number
			tmp.accumulate(&scaled, b.cell[k], number{word: count})
			b.cell[k] = scaled
		}
	}
	return true
}

// Write left*right into separate storage. Only nonzero entries contribute.
// The limit applies to complete entries because larger products can cancel.
func (tmp *scratch) multiply(dst, left, right *block) bool {
	d, w := left.width-1, right.width
	clear(dst.cell[:d*w])
	for i := 0; i < d; i++ {
		out := dst.cell[i*w : (i+1)*w]
		var touched uint32
		for terms := left.used[i]; terms != 0; terms &= terms - 1 {
			k := bits.TrailingZeros32(terms)
			a := left.cell[i*left.width+k]
			touched |= right.used[k]
			for cols := right.used[k]; cols != 0; cols &= cols - 1 {
				j := bits.TrailingZeros32(cols)
				tmp.accumulate(&out[j], a, right.cell[k*w+j])
			}
		}
		var mask uint32
		for cols := touched; cols != 0; cols &= cols - 1 {
			j := bits.TrailingZeros32(cols)
			v := &out[j]
			if v.wide != nil {
				if v.wide.BitLen() > maxBits {
					return false
				}
				if v.wide.IsInt64() {
					v.word = v.wide.Int64()
					v.wide = nil
				}
			}
			if v.word != 0 || v.wide != nil {
				mask |= 1 << j
			}
		}
		dst.used[i] = mask
	}
	return true
}

// Advance returns the state after ticks individual steps, declining when
// a completed transformation or state exceeds 4096 bits in magnitude.
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	if ticks <= 16 {
		if out, ok := shortRun(state, schedule, int(ticks)); ok {
			return out, true
		}
	}

	d := len(state)
	x, y := newBlock(d, 1), newBlock(d, 1)
	for i, v := range state {
		x.cell[i].word = v
		if v != 0 {
			x.used[i] = 1
		}
	}
	var tmp scratch
	size := int64(len(schedule))
	periods, rest := ticks/size, int(ticks%size)
	power := newBlock(d, d+1)
	if periods != 0 {
		power.load(schedule[0])
		work := newBlock(d, d+1)
		if len(schedule) > 1 {
			factor := newBlock(d, d+1)
			for _, step := range schedule[1:] {
				factor.load(step)
				if !tmp.multiply(work, factor, power) {
					return nil, false
				}
				power, work = work, power
			}
		}
		for {
			if periods > 1 && tmp.foldCounters(power, periods) {
				periods = 1
			}
			if periods&1 != 0 {
				if !tmp.multiply(y, power, x) {
					return nil, false
				}
				x, y = y, x
			}
			periods >>= 1
			if periods == 0 {
				break
			}
			if !tmp.multiply(work, power, power) {
				return nil, false
			}
			power, work = work, power
		}
	}
	for _, step := range schedule[:rest] {
		power.load(step)
		if !tmp.multiply(y, power, x) {
			return nil, false
		}
		x, y = y, x
	}
	out := make([]*big.Int, d)
	for i := range out {
		v := x.cell[i]
		if v.wide == nil {
			out[i] = big.NewInt(v.word)
		} else {
			out[i] = new(big.Int).Set(v.wide)
		}
	}
	return out, true
}
