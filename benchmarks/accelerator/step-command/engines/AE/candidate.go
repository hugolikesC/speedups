package engine

import "math/big"

// Workspace belongs to a single call. Matrices and state columns use
// disjoint input and output buffers, including during squaring.
type affineWork struct {
	input   [17]big.Int
	product big.Int
}

// combine computes one affine row against a matrix or a state column.
// In both cases the implicit last row of the right operand is 0,...,0,1.
func (w *affineWork) combine(out, row, right []big.Int) bool {
	d, width := len(row)-1, len(out)
	for j := 0; j < width-1; j++ {
		out[j].SetInt64(0)
	}
	out[width-1].Set(&row[d])
	for k := 0; k < d; k++ {
		a := &row[k]
		sign := a.Sign()
		if sign == 0 {
			continue
		}
		unit := a.BitLen() == 1
		src := right[k*width : (k+1)*width]
		for j := range src {
			b := &src[j]
			if b.Sign() == 0 {
				continue
			}
			z := &out[j]
			switch {
			case !unit:
				w.product.Mul(a, b)
				z.Add(z, &w.product)
			case sign > 0:
				z.Add(z, b)
			default:
				z.Sub(z, b)
			}
		}
	}
	// Check after cancellation. At most 17 contributions of at most
	// 8192 bits each keep all temporary magnitudes below 2^8197.
	for j := range out {
		if out[j].BitLen() > 4096 {
			return false
		}
	}
	return true
}

func (w *affineWork) step(out []big.Int, left [][]int64, right []big.Int, width int) bool {
	row := w.input[:len(left)+1]
	for i, source := range left {
		for j, value := range source {
			row[j].SetInt64(value)
		}
		if !w.combine(out[i*width:(i+1)*width], row, right) {
			return false
		}
	}
	return true
}

func (w *affineWork) apply(out, left, right []big.Int, width int) bool {
	d := len(out) / width
	stride := d + 1
	for i := 0; i < d; i++ {
		row := left[i*stride : (i+1)*stride]
		if !w.combine(out[i*width:(i+1)*width], row, right) {
			return false
		}
	}
	return true
}

// Advance returns the state after ticks individual updates. A completed
// field or transformation entry over 4096 bits causes a clean refusal.
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	d := len(state)
	current := make([]big.Int, d)
	for i, value := range state {
		current[i].SetInt64(value)
	}

	if ticks > 0 {
		var w affineWork
		next := make([]big.Int, d)
		period := int64(len(schedule))

		// Avoid matrix setup for at most 32 literal updates. Longer
		// schedules use one full-period map and a short final prefix.
		if ticks > 32 {
			rounds := ticks / period
			ticks %= period
			width := d + 1
			size := d * width
			storage := make([]big.Int, 2*size)
			power, scratch := storage[:size:size], storage[size:]

			for i, row := range schedule[0] {
				for j, value := range row {
					power[i*width+j].SetInt64(value)
				}
			}
			for _, step := range schedule[1:] {
				if !w.step(scratch, step, power, width) {
					return nil, false
				}
				power, scratch = scratch, power
			}

			for rounds > 0 {
				if rounds&1 != 0 {
					if !w.apply(next, power, current, 1) {
						return nil, false
					}
					current, next = next, current
				}
				rounds >>= 1
				if rounds != 0 {
					if !w.apply(scratch, power, power, width) {
						return nil, false
					}
					power, scratch = scratch, power
				}
			}
		}

		for i := int64(0); i < ticks; i++ {
			if !w.step(next, schedule[i%period], current, 1) {
				return nil, false
			}
			current, next = next, current
		}
	}
	result := make([]*big.Int, d)
	for i := range current {
		result[i] = &current[i]
	}
	return result, true
}
