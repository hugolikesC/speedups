package engine

import "math/big"

const amLimit = 4096

// All buffers belong to one invocation. Neither temporary ever holds a
// shallow copy of a matrix or state entry.
type amScratch struct {
	d       int
	scalar  big.Int
	product big.Int
}

// out and src are disjoint. Accumulate a scaled row without altering any
// multiplicand. The unit cases avoid a big multiplication for simple moves.
func (w *amScratch) addRow(out, src []big.Int, scale *big.Int) {
	if scale.BitLen() == 1 {
		if scale.Sign() > 0 {
			for j := range src {
				if src[j].Sign() != 0 {
					out[j].Add(&out[j], &src[j])
				}
			}
		} else {
			for j := range src {
				if src[j].Sign() != 0 {
					out[j].Sub(&out[j], &src[j])
				}
			}
		}
		return
	}
	for j := range src {
		if src[j].Sign() != 0 {
			w.product.Mul(scale, &src[j])
			out[j].Add(&out[j], &w.product)
		}
	}
}

// Apply the left transform (a raw step or an existing power) to src.
// A vector has width one, a composite has width d+1. In both cases the
// omitted homogeneous row has a single 1 in its last column.
func (w *amScratch) apply(out, src []big.Int, width int, raw [][]int64, power []big.Int) bool {
	d := w.d
	for i := 0; i < d; i++ {
		row := out[i*width : (i+1)*width]
		for j := 0; j < width-1; j++ {
			row[j].SetInt64(0)
		}
		if raw != nil {
			left := raw[i]
			row[width-1].SetInt64(left[d])
			for k, a := range left[:d] {
				if a != 0 {
					w.addRow(row, src[k*width:(k+1)*width], w.scalar.SetInt64(a))
				}
			}
		} else {
			left := power[i*(d+1) : (i+1)*(d+1)]
			row[width-1].Set(&left[d])
			for k := 0; k < d; k++ {
				if left[k].Sign() != 0 {
					w.addRow(row, src[k*width:(k+1)*width], &left[k])
				}
			}
		}
		// A partial sum can be much larger than the finished entry.
		for j := range row {
			if row[j].BitLen() > amLimit {
				return false
			}
		}
	}
	return true
}

// A permutation or sign change can become a pure translation on squaring.
// At most 50 further bits are needed to scale by all remaining periods.
// For entries with less headroom, use ordinary checked powers instead.
func amCanTranslate(power []big.Int, d int) bool {
	for i := 0; i < d; i++ {
		row := power[i*(d+1) : (i+1)*(d+1)]
		if !row[i].IsInt64() || row[i].Int64() != 1 || row[d].BitLen() > amLimit-50 {
			return false
		}
		for j := 0; j < d; j++ {
			if j != i && row[j].Sign() != 0 {
				return false
			}
		}
	}
	return true
}

// Advance returns a fresh vector after exactly ticks individual steps.
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	d := len(state)
	if ticks <= 1 {
		answer := make([]*big.Int, d)
		for i, value := range state {
			if ticks == 1 {
				// Absolute sum at most 16 * 10^12 + 10^6.
				row := schedule[0][i]
				value = row[d]
				for j, a := range row[:d] {
					value += a * state[j]
				}
			}
			answer[i] = big.NewInt(value)
		}
		return answer, true
	}

	w := amScratch{d: d}
	current, next := make([]big.Int, d), make([]big.Int, d)
	for i, value := range state {
		current[i].SetInt64(value)
	}
	length := int64(len(schedule))
	periods, residual := ticks/length, ticks%length
	if periods < 2 {
		// Less than two periods is at most 31 individual steps.
		residual = ticks
	} else {
		width := d + 1
		size := d * width
		storage := make([]big.Int, 2*size)
		power, spare := storage[:size:size], storage[size:]
		for i, row := range schedule[0] {
			for j, x := range row {
				power[i*width+j].SetInt64(x)
			}
		}
		for _, step := range schedule[1:] {
			if !w.apply(spare, power, width, step, nil) {
				return nil, false
			}
			power, spare = spare, power
		}

		for periods > 0 {
			if periods >= 4 && amCanTranslate(power, d) {
				w.scalar.SetInt64(periods)
				for i := range current {
					w.product.Mul(&power[i*width+d], &w.scalar)
					next[i].Add(&current[i], &w.product)
					if next[i].BitLen() > amLimit {
						return nil, false
					}
				}
				current, next = next, current
				break
			}
			if periods&1 != 0 {
				if !w.apply(next, current, 1, nil, power) {
					return nil, false
				}
				current, next = next, current
			}
			periods >>= 1
			if periods == 0 {
				break
			}
			// Square only a power that will be needed by a remaining bit.
			if !w.apply(spare, power, width, nil, power) {
				return nil, false
			}
			power, spare = spare, power
		}
	}
	for i := int64(0); i < residual; i++ {
		if !w.apply(next, current, 1, schedule[i%length], nil) {
			return nil, false
		}
		current, next = next, current
	}
	answer := make([]*big.Int, d)
	for i := range current {
		answer[i] = &current[i]
	}
	return answer, true
}
