package engine

import "math/big"

const fieldLimit = 4096

// Exactly one representation is populated. A composed map omits its fixed
// homogeneous bottom row and stores the remaining rows consecutively.
type affineMap struct {
	step   [][]int64
	matrix []big.Int
}

type affineWork struct {
	dim             int
	scalar, product big.Int
}

// apply writes left * src into a disjoint buffer. The implicit bottom row
// of src is a single 1 for a vector, or [0 ... 0 1] for an affine map.
func (w *affineWork) apply(dst, src []big.Int, left affineMap) bool {
	d := w.dim
	width := len(src) / d
	for i := 0; i < d; i++ {
		out := dst[i*width : (i+1)*width]
		for j := 0; j < width-1; j++ {
			out[j].SetInt64(0)
		}
		base := i * (d + 1)
		if left.step != nil {
			out[width-1].SetInt64(left.step[i][d])
		} else {
			out[width-1].Set(&left.matrix[base+d])
		}

		for k := 0; k < d; k++ {
			var factor *big.Int
			if left.step != nil {
				v := left.step[i][k]
				if v == 0 {
					continue
				}
				factor = w.scalar.SetInt64(v)
			} else {
				factor = &left.matrix[base+k]
				if factor.Sign() == 0 {
					continue
				}
			}
			unit := factor.BitLen() == 1
			in := src[k*width : (k+1)*width]
			for j := range in {
				x := &in[j]
				if x.Sign() == 0 {
					continue
				}
				acc := &out[j]
				switch {
				case !unit:
					acc.Add(acc, w.product.Mul(factor, x))
				case factor.Sign() > 0:
					acc.Add(acc, x)
				default:
					acc.Sub(acc, x)
				}
			}
		}
		// Individual products can exceed the cap before cancellation.
		for j := range out {
			if out[j].BitLen() > fieldLimit {
				return false
			}
		}
	}
	return true
}

// Advance repeats the schedule from its first step. It declines if any
// completed state or transformation entry exceeds 4096 magnitude bits.
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	d := len(state)
	w := affineWork{dim: d}
	current := make([]big.Int, d)
	next := make([]big.Int, d)
	for i, x := range state {
		current[i].SetInt64(x)
	}
	period := int64(len(schedule))
	// Bypassing composition costs at most 32 steps. Each such step adds
	// fewer than 25 bits to a magnitude bound that starts at 20 bits.
	if ticks > 2*period && ticks > int64(d) {
		power := make([]big.Int, d*(d+1))
		spare := make([]big.Int, len(power))
		for i, row := range schedule[0] {
			for j, v := range row {
				power[i*(d+1)+j].SetInt64(v)
			}
		}
		for _, step := range schedule[1:] {
			if !w.apply(spare, power, affineMap{step: step}) {
				return nil, false
			}
			power, spare = spare, power
		}
		for periods := ticks / period; periods > 0; periods >>= 1 {
			left := affineMap{matrix: power}
			if periods&1 != 0 {
				if !w.apply(next, current, left) {
					return nil, false
				}
				current, next = next, current
			}
			if periods > 1 {
				if !w.apply(spare, power, left) {
					return nil, false
				}
				power, spare = spare, power
			}
		}
		ticks %= period
	}
	for i := int64(0); i < ticks; i++ {
		if !w.apply(next, current, affineMap{step: schedule[i%period]}) {
			return nil, false
		}
		current, next = next, current
	}

	result := make([]*big.Int, d)
	for i := range current {
		result[i] = &current[i]
	}
	return result, true
}
