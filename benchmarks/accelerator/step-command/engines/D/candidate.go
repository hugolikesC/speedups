package engine

import "math/big"

const affineEntryBits = 4096

// Work space belongs to one Advance call. A raw row has at most 16
// coefficients and a translation.
type affineWork struct {
	small       [17]big.Int
	term, spare big.Int
}

// apply writes left(right) into disjoint storage. The left operand is
// either a raw schedule step or a flat power. The right operand is a
// state column (width 1) or a flat affine map (width d+1). Both have
// an implicit last row with a single 1 in the final column.
func (w *affineWork) apply(dst, right []big.Int, width int, raw [][]int64, power []big.Int) bool {
	d := len(right) / width
	var active [16]int
	for i := range d {
		var row []big.Int
		if raw != nil {
			row = w.small[:d+1]
			for j, v := range raw[i] {
				row[j].SetInt64(v)
			}
		} else {
			row = power[i*(d+1) : (i+1)*(d+1)]
		}
		count := 0
		for k := range d {
			if row[k].Sign() != 0 {
				active[count] = k
				count++
			}
		}
		// Signed copies and shifts need only one arithmetic operation on
		// the final column. The other columns preserve their bit lengths.
		if count == 1 && row[active[0]].BitLen() == 1 {
			k := active[0]
			src := right[k*width : (k+1)*width]
			out := dst[i*width : (i+1)*width]
			last := width - 1
			if row[k].Sign() > 0 {
				for j := range last {
					out[j].Set(&src[j])
				}
				out[last].Add(&row[d], &src[last])
			} else {
				for j := range last {
					out[j].Neg(&src[j])
				}
				out[last].Sub(&row[d], &src[last])
			}
			if out[last].BitLen() > affineEntryBits {
				return false
			}
			continue
		}
		for j := range width {
			cell := &dst[i*width+j]
			acc, next := cell, &w.spare
			if j == width-1 {
				acc.Set(&row[d])
			} else {
				acc.SetInt64(0)
			}
			for _, k := range active[:count] {
				x := &right[k*width+j]
				if x.Sign() == 0 {
					continue
				}
				a := &row[k]
				if a.BitLen() == 1 {
					if a.Sign() > 0 {
						next.Add(acc, x)
					} else {
						next.Sub(acc, x)
					}
				} else {
					w.term.Mul(a, x)
					next.Add(acc, &w.term)
				}
				acc, next = next, acc
			}
			// Individual products may cancel. Only a finished entry is
			// subject to the limit. Even a partial sum fits in 8197 bits.
			if acc.BitLen() > affineEntryBits {
				return false
			}
			if acc != cell {
				cell.Set(acc)
			}
		}
	}
	return true
}

// Advance starts with schedule[0] and counts individual steps.
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	d := len(state)
	v := make([]big.Int, d)
	for i, value := range state {
		if ticks == 1 {
			// The absolute sum is at most 16*10^12 + 10^6.
			row := schedule[0][i]
			value = row[d]
			for j, x := range state {
				value += row[j] * x
			}
		}
		v[i].SetInt64(value)
	}
	if ticks > 1 {
		var work affineWork
		buf := make([]big.Int, d)
		period := int64(len(schedule))
		rest := ticks
		// Cap direct work at 64 steps. Even worst-case growth on this
		// path is below 20 + 64*25 bits per field and cannot hit the cap.
		if ticks > min(int64(64), int64(max(2, d))*period) {
			width := d + 1
			p := make([]big.Int, d*width)
			q := make([]big.Int, d*width)
			for i, row := range schedule[0] {
				for j, x := range row {
					p[i*width+j].SetInt64(x)
				}
			}
			for _, step := range schedule[1:] {
				if !work.apply(q, p, width, step, nil) {
					return nil, false
				}
				p, q = q, p
			}

			periods := ticks / period
			rest = ticks % period
			for {
				if periods&1 != 0 {
					if !work.apply(buf, v, 1, nil, p) {
						return nil, false
					}
					v, buf = buf, v
				}
				periods >>= 1
				if periods == 0 {
					break
				}
				if !work.apply(q, p, width, nil, p) {
					return nil, false
				}
				p, q = q, p
			}
		}
		for i := range rest {
			if !work.apply(buf, v, 1, schedule[i%period], nil) {
				return nil, false
			}
			v, buf = buf, v
		}
	}
	answer := make([]*big.Int, d)
	for i := range v {
		answer[i] = &v[i]
	}
	return answer, true
}
