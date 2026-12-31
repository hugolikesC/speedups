// Package engine advances counters through periodic affine updates.
package engine

import (
	"math/big"
	"math/bits"
	"slices"
)

// A block is a row-major affine map, or a column of state values.
// Once allocated, wide is authoritative and small is never read again.
type bhBlock struct {
	small      []int64
	wide       []big.Int
	linearBits int
	allBits    int
}

func bhNew(size int) *bhBlock {
	return &bhBlock{small: make([]int64, size)}
}

func (b *bhBlock) load(rows [][]int64) {
	at := 0
	for _, row := range rows {
		if b.wide == nil {
			copy(b.small[at:], row)
		} else {
			for j, value := range row {
				b.wide[at+j].SetInt64(value)
			}
		}
		at += len(row)
	}
	b.linearBits, b.allBits = 20, 20
}

func (b *bhBlock) promote() {
	if b.wide == nil {
		b.wide = make([]big.Int, len(b.small))
		for i, x := range b.small {
			b.wide[i].SetInt64(x)
		}
	}
}

// The bound on the compact path excludes the most negative int64.
func bhMagnitude(v int64) uint64 {
	if v < 0 {
		return uint64(-v)
	}
	return uint64(v)
}

// Form left(right) in a separate buffer. The last column is the
// translation when composing maps, or the sole column for a state.
func bhProduct(dst, left, right *bhBlock, d, width int) bool {
	stride := d + 1
	if left.wide == nil && right.wide == nil && dst.wide == nil &&
		left.linearBits+right.allBits <= 58 && left.allBits <= 62 {
		// Each of at most sixteen products has magnitude below 2^58.
		// Including the translation, every partial sum is below 2^63.
		var linear, final uint64
		for i := 0; i < d; i++ {
			a := left.small[i*stride : (i+1)*stride]
			row := dst.small[i*width : (i+1)*width]
			clear(row)
			row[width-1] = a[d]
			for j, scale := range a[:d] {
				if scale == 0 {
					continue
				}
				for k, entry := range right.small[j*width : (j+1)*width] {
					row[k] += scale * entry
				}
			}
			for _, v := range row[:width-1] {
				linear |= bhMagnitude(v)
			}
			final |= bhMagnitude(row[width-1])
		}
		dst.linearBits = bits.Len64(linear)
		dst.allBits = bits.Len64(linear | final)
		return true
	}

	left.promote()
	right.promote()
	if dst.wide == nil {
		dst.wide = make([]big.Int, len(dst.small))
	}
	var product big.Int
	for i := 0; i < d; i++ {
		a := left.wide[i*stride : (i+1)*stride]
		row := dst.wide[i*width : (i+1)*width]
		for k := 0; k < width-1; k++ {
			row[k].SetInt64(0)
		}
		row[width-1].Set(&a[d])
		for j := 0; j < d; j++ {
			scale := &a[j]
			sign := scale.Sign()
			if sign == 0 {
				continue
			}
			unit := scale.BitLen() == 1
			src := right.wide[j*width : (j+1)*width]
			for k := range src {
				v, z := &src[k], &row[k]
				if v.Sign() == 0 {
					continue
				}
				switch {
				case unit && sign > 0:
					z.Add(z, v)
				case unit:
					z.Sub(z, v)
				case z.Sign() == 0:
					z.Mul(scale, v)
				default:
					product.Mul(scale, v)
					z.Add(z, &product)
				}
			}
		}
		// Products can be wider than the completed entry after cancellation.
		for k := range row {
			if row[k].BitLen() > 4096 {
				return false
			}
		}
	}
	return true
}

// Advance returns the state after ticks individual steps, starting at
// schedule[0]. The boolean reports whether all completed entries fit.
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	d := len(state)
	if ticks <= 1 {
		result := make([]*big.Int, d)
		for i, x := range state {
			if ticks == 1 {
				row := schedule[0][i]
				x = row[d]
				// At most 16 products of 20-bit inputs and a 20-bit offset.
				for j, v := range state {
					x += row[j] * v
				}
			}
			result[i] = big.NewInt(x)
		}
		return result, true
	}

	current, next := bhNew(d), bhNew(d)
	copy(current.small, state)
	current.allBits = 20
	size := d * (d + 1)
	step := bhNew(size)
	period := int64(len(schedule))
	rounds := ticks / period
	if rounds > 1 && ticks > int64(2*d) {
		power, scratch := bhNew(size), bhNew(size)
		power.load(schedule[0])
		for _, raw := range schedule[1:] {
			step.load(raw)
			if !bhProduct(scratch, step, power, d, d+1) {
				return nil, false
			}
			power, scratch = scratch, power
		}
		for rounds != 0 {
			if rounds&1 != 0 {
				if !bhProduct(next, power, current, d, 1) {
					return nil, false
				}
				current, next = next, current
			}
			rounds >>= 1
			if rounds == 0 {
				break
			}
			if !bhProduct(scratch, power, power, d, d+1) {
				return nil, false
			}
			// If P squared equals P, all remaining positive exponents
			// apply exactly this same map once.
			if power.wide == nil && scratch.wide == nil && slices.Equal(power.small, scratch.small) {
				rounds = 1
			}
			power, scratch = scratch, power
		}
		ticks %= period
	}
	// At most 32 literal steps, including the short-run shortcut.
	for i := int64(0); i < ticks; i++ {
		step.load(schedule[i%period])
		if !bhProduct(next, step, current, d, 1) {
			return nil, false
		}
		current, next = next, current
	}

	result := make([]*big.Int, d)
	current.promote()
	for i := range result {
		result[i] = &current.wide[i]
	}
	return result, true
}
