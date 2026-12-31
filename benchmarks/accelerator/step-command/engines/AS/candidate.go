// Package engine advances simultaneous affine updates over integer state.
package engine

import (
	"math/big"
	"math/bits"
)

// Small magnitudes never exceed MaxInt64. Once promoted, a cell keeps
// exclusive ownership of its big.Int even if its next value is small.
type cell struct {
	small int64
	large *big.Int
}

func (z *cell) put(v int64) {
	if z.large == nil {
		z.small = v
	} else {
		z.large.SetInt64(v)
	}
}

func (z *cell) copyFrom(v *cell) {
	if v.large == nil {
		z.put(v.small)
		return
	}
	if z.large == nil {
		z.large = new(big.Int)
	}
	z.large.Set(v.large)
}

func (z *cell) integer(tmp *big.Int) *big.Int {
	if z.large != nil {
		return z.large
	}
	return tmp.SetInt64(z.small)
}

func (z *cell) zero() bool {
	if z.large != nil {
		return z.large.Sign() == 0
	}
	return z.small == 0
}

func (z *cell) fits() bool {
	return z.large == nil || z.large.BitLen() <= 4096
}

func magnitude(v int64) uint64 {
	if v < 0 {
		return uint64(-v)
	}
	return uint64(v)
}

type scratch struct{ left, right, product big.Int }

func (z *cell) addMul(x, y *cell, w *scratch) {
	if z.large == nil && x.large == nil && y.large == nil {
		hi, lo := bits.Mul64(magnitude(x.small), magnitude(y.small))
		if hi == 0 && lo <= uint64(1<<63-1)-magnitude(z.small) {
			z.small += x.small * y.small
			return
		}
	}
	if z.large == nil {
		z.large = big.NewInt(z.small)
	}
	w.product.Mul(x.integer(&w.left), y.integer(&w.right))
	z.large.Add(z.large, &w.product)
}

type vector [16]cell
type row struct {
	mask   uint16
	linear vector
	offset cell
}
type matrix [16]row

// Cells outside the mask may contain stale data from a previous product.
func (r *row) load(data []int64) {
	d := len(data) - 1
	r.mask = 0
	r.offset.put(data[d])
	for j, x := range data[:d] {
		if x != 0 {
			r.mask |= 1 << j
			r.linear[j].put(x)
		}
	}
}

func (r *row) apply(dst *cell, state *vector, w *scratch) bool {
	dst.copyFrom(&r.offset)
	for m := r.mask; m != 0; m &= m - 1 {
		j := bits.TrailingZeros16(m)
		dst.addMul(&r.linear[j], &state[j], w)
	}
	return dst.fits()
}

// Write a after b into a separate buffer. Only check completed entries,
// since oversized partial sums may cancel later in the same dot product.
func (dst *row) compose(a *row, b *matrix, w *scratch) bool {
	dst.mask = 0
	dst.offset.copyFrom(&a.offset)
	for m := a.mask; m != 0; m &= m - 1 {
		k := bits.TrailingZeros16(m)
		f, r := &a.linear[k], &b[k]
		if !r.offset.zero() {
			dst.offset.addMul(f, &r.offset, w)
		}
		for n := r.mask; n != 0; n &= n - 1 {
			j := bits.TrailingZeros16(n)
			bit := uint16(1) << j
			if dst.mask&bit == 0 {
				dst.linear[j].put(0)
				dst.mask |= bit
			}
			dst.linear[j].addMul(f, &r.linear[j], w)
		}
	}
	if !dst.offset.fits() {
		return false
	}
	for m := dst.mask; m != 0; m &= m - 1 {
		j := bits.TrailingZeros16(m)
		if !dst.linear[j].fits() {
			return false
		}
		if dst.linear[j].zero() {
			dst.mask &^= 1 << j
		}
	}
	return true
}

// Independent resets and translations can be repeated in a single pass.
// A small offset times at most 10^15 periods fits in 113 magnitude bits.
func (a *matrix) simple(d int) bool {
	for i := 0; i < d; i++ {
		r := &a[i]
		if r.mask == 0 {
			continue
		}
		if r.mask != 1<<i || r.linear[i].large != nil || r.linear[i].small != 1 || r.offset.large != nil {
			return false
		}
	}
	return true
}

func periods(v, next *vector, schedule [][][]int64, n int64, w *scratch) (*vector, *vector) {
	var first, second matrix
	power, tmp := &first, &second
	d := len(schedule[0])
	for i, data := range schedule[0] {
		power[i].load(data)
	}
	var left row
	for _, step := range schedule[1:] {
		for i, data := range step {
			left.load(data)
			if !tmp[i].compose(&left, power, w) {
				return nil, nil
			}
		}
		power, tmp = tmp, power
	}

	for {
		if power.simple(d) {
			count := cell{small: n}
			for i := 0; i < d; i++ {
				r := &power[i]
				if r.mask == 0 {
					v[i].copyFrom(&r.offset)
				} else {
					v[i].addMul(&r.offset, &count, w)
					if !v[i].fits() {
						return nil, nil
					}
				}
			}
			return v, next
		}
		if n&1 != 0 {
			for i := 0; i < d; i++ {
				if !power[i].apply(&next[i], v, w) {
					return nil, nil
				}
			}
			next, v = v, next
		}
		n >>= 1
		if n == 0 {
			return v, next
		}
		for i := 0; i < d; i++ {
			if !tmp[i].compose(&power[i], power, w) {
				return nil, nil
			}
		}
		power, tmp = tmp, power
	}
}

// Advance returns exact fresh results, or nil and false if a completed
// transformation or state exceeds 4096 magnitude bits.
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	var x, y vector
	var w scratch
	v, next := &x, &y
	for i, value := range state {
		v[i].small = value
	}
	length := int64(len(schedule))
	if ticks >= 2*length {
		v, next = periods(v, next, schedule, ticks/length, &w)
		if v == nil {
			return nil, false
		}
		ticks %= length
	}
	// Fewer than two periods remain, at most 31 steps.
	var raw row
	for k := int64(0); k < ticks; k++ {
		for i, data := range schedule[k%length] {
			raw.load(data)
			if !raw.apply(&next[i], v, &w) {
				return nil, false
			}
		}
		v, next = next, v
	}
	result := make([]*big.Int, len(state))
	for i := range result {
		if v[i].large != nil {
			result[i] = v[i].large
		} else {
			result[i] = big.NewInt(v[i].small)
		}
	}
	return result, true
}
