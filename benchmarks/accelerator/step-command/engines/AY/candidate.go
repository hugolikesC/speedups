package engine

import "math/big"

const maxBitsAY = 4096

// A flat d by d+1 matrix, with its translation in the last column.
type affineAY []big.Int

func (a affineAY) load(step [][]int64) {
	for i, row := range step {
		for j, x := range row {
			a[i*len(row)+j].SetInt64(x)
		}
	}
}

// Apply a to a vector (width 1) or compose it on the left of another
// affine map (width d+1). Differences after the first use no translation.
// The destination has separate storage from both factors.
func (a affineAY) apply(dst, right []big.Int, width int, translate bool) bool {
	d := len(dst) / width
	var product big.Int
	for i := range d {
		row := a[i*(d+1) : (i+1)*(d+1)]
		out := dst[i*width : (i+1)*width]
		for j := range out {
			out[j].SetInt64(0)
		}
		if translate {
			out[width-1].Set(&row[d])
		}
		for k := range d {
			c := &row[k]
			if c.Sign() == 0 {
				continue
			}
			values := right[k*width : (k+1)*width]
			unit := c.BitLen() == 1
			for j := range values {
				v := &values[j]
				if v.Sign() == 0 {
					continue
				}
				y := &out[j]
				switch {
				case unit && c.Sign() > 0:
					y.Add(y, v)
				case unit:
					y.Sub(y, v)
				case y.Sign() == 0:
					y.Mul(c, v)
				default:
					y.Add(y, product.Mul(c, v))
				}
			}
		}
		// Partial sums can exceed the limit and still cancel.
		for j := range out {
			if out[j].BitLen() > maxBitsAY {
				return false
			}
		}
	}
	return true
}

// For long runs take one or two periods first, then stride by two.
// If T(x) = Ax + b, successive differences of the strided sequence
// obey delta[k+1] = (A*A - I) delta[k] for k >= 1.
// A nil result abandons only this shortcut, leaving x and T untouched.
func (a affineAY) differences(x []big.Int, periods int64) []big.Int {
	d := len(x)
	mid, cur := make([]big.Int, d), make([]big.Int, d)
	if periods%2 == 0 {
		if !a.apply(mid, x, 1, true) {
			return nil
		}
		x = mid
	}
	if !a.apply(cur, x, 1, true) {
		return nil
	}
	strides := (periods - 1) / 2
	next, total := make([]big.Int, d), make([]big.Int, d)
	for i := range cur {
		total[i].Set(&cur[i])
	}
	var coeff, factor, term big.Int
	coeff.SetInt64(1)
	for order := int64(1); order <= int64(d)+1; order++ {
		shift := order == 1
		if !a.apply(mid, cur, 1, shift) || !a.apply(next, mid, 1, shift) {
			return nil
		}
		zero := true
		for i := range next {
			next[i].Sub(&next[i], &cur[i])
			if next[i].BitLen() > maxBitsAY {
				return nil
			}
			if next[i].Sign() != 0 {
				zero = false
			}
		}
		if zero {
			return total
		}
		if order > int64(d) {
			return nil
		}
		// C(strides, order) from the preceding coefficient.
		coeff.Mul(&coeff, factor.SetInt64(strides-order+1))
		coeff.Quo(&coeff, factor.SetInt64(order))
		for i := range total {
			total[i].Add(&total[i], term.Mul(&coeff, &next[i]))
			if total[i].BitLen() > maxBitsAY {
				return nil
			}
		}
		cur, next = next, cur
	}
	return nil
}

// Advance returns the simultaneous state after exactly ticks individual steps.
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	d := len(state)
	x := make([]big.Int, d)
	for i, v := range state {
		x[i].SetInt64(v)
	}
	p := int64(len(schedule))
	count, tail := ticks/p, ticks%p
	work := make([]big.Int, d)
	step := make(affineAY, d*(d+1))
	if count < 2 {
		// At most 31 literal steps from the small initial values.
		tail = ticks
	} else {
		power, buf := make(affineAY, len(step)), make(affineAY, len(step))
		power.load(schedule[0])
		for _, s := range schedule[1:] {
			step.load(s)
			if !step.apply(buf, power, d+1, true) {
				return nil, false
			}
			power, buf = buf, power
		}
		if count >= 64 {
			if answer := power.differences(x, count); answer != nil {
				x, count = answer, 0
			}
		}
		for count > 0 {
			if count&1 != 0 {
				if !power.apply(work, x, 1, true) {
					return nil, false
				}
				x, work = work, x
			}
			count >>= 1
			if count != 0 {
				if !power.apply(buf, power, d+1, true) {
					return nil, false
				}
				power, buf = buf, power
			}
		}
	}
	for i := int64(0); i < tail; i++ {
		step.load(schedule[i%p])
		if !step.apply(work, x, 1, true) {
			return nil, false
		}
		x, work = work, x
	}
	result := make([]*big.Int, d)
	for i := range x {
		result[i] = &x[i]
	}
	return result, true
}
