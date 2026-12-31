package engine

import "math/big"

// A block is either a d by (d+1) affine map or a d by 1 state column.
// After promotion small still records the shape, but only large is current.
type block struct {
	small []int64
	large []big.Int
	wide  bool
}

func newBlock(size int) *block {
	return &block{small: make([]int64, size)}
}

func (b *block) load(step [][]int64) {
	b.wide = false
	for i, row := range step {
		copy(b.small[i*len(row):], row)
	}
}

func (b *block) space() []big.Int {
	if b.large == nil {
		b.large = make([]big.Int, len(b.small))
	}
	return b.large
}

func (b *block) exact() []big.Int {
	if !b.wide {
		v := b.space()
		for i, x := range b.small {
			v[i].SetInt64(x)
		}
		b.wide = true
	}
	return b.large
}

func (b *block) result() []*big.Int {
	values := b.exact()
	out := make([]*big.Int, len(values))
	for i := range values {
		out[i] = &values[i]
	}
	return out
}

// The last implicit row of right is all zeros followed by one, even
// for a state. The left offset therefore goes into the last column.
func narrowProduct(out, left, right []int64, d, width int) bool {
	const limit int64 = (1 << 63) - 1
	peak, bias := int64(1), int64(0)
	for _, v := range right {
		peak = max(peak, v, -v)
	}
	for i := d; i < len(left); i += d + 1 {
		bias = max(bias, left[i], -left[i])
	}
	// Every partial sum has magnitude <= bias + d * bound * peak.
	// The symmetric limit also keeps negation safe in the next call.
	bound := (limit - bias) / int64(d) / peak
	clear(out)
	for i := 0; i < d; i++ {
		a := left[i*(d+1) : (i+1)*(d+1)]
		row := out[i*width : (i+1)*width]
		row[width-1] = a[d]
		for k, c := range a[:d] {
			if c == 0 {
				continue
			}
			if c < -bound || c > bound {
				return false
			}
			if width == 1 {
				row[0] += c * right[k]
				continue
			}
			for j, v := range right[k*width : (k+1)*width] {
				row[j] += c * v
			}
		}
	}
	return true
}

// Check only completed entries. Large terms in a dot product can cancel.
func wideProduct(out, left, right []big.Int, d, width int) bool {
	var term, first, second big.Int
	sum, next := &first, &second
	for i := 0; i < d; i++ {
		a := left[i*(d+1) : (i+1)*(d+1)]
		for j := 0; j < width; j++ {
			if j == width-1 {
				sum.Set(&a[d])
			} else {
				sum.SetInt64(0)
			}
			for k := 0; k < d; k++ {
				x, y := &a[k], &right[k*width+j]
				if x.Sign() == 0 || y.Sign() == 0 {
					continue
				}
				term.Mul(x, y)
				next.Add(sum, &term)
				sum, next = next, sum
			}
			if sum.BitLen() > 4096 {
				return false
			}
			out[i*width+j].Set(sum)
		}
	}
	return true
}

// dst is distinct from both inputs. Squaring may share the two inputs.
func (dst *block) product(left, right *block, d int) bool {
	width := len(right.small) / d
	if !left.wide && !right.wide && narrowProduct(dst.small, left.small, right.small, d, width) {
		dst.wide = false
		return true
	}
	dst.wide = true
	return wideProduct(dst.space(), left.exact(), right.exact(), d, width)
}

// Independent translations, resets and reflections have a closed form.
// With a narrow period, even the largest translation fits in 114 bits.
func separate(state, power *block, count int64) bool {
	if state.wide || power.wide {
		return false
	}
	d := len(state.small)
	for i := range state.small {
		for j, v := range power.small[i*(d+1) : i*(d+1)+d] {
			if v != 0 && (i != j || v < -1 || v > 1) {
				return false
			}
		}
	}
	var times, start, offset, total big.Int
	times.SetInt64(count)
	out := state.space()
	for i, v := range state.small {
		row := power.small[i*(d+1):]
		start.SetInt64(v)
		offset.SetInt64(row[d])
		switch {
		case row[i] == 0:
			out[i].Set(&offset)
		case row[i] == 1:
			total.Mul(&offset, &times)
			out[i].Add(&start, &total)
		case count&1 != 0:
			out[i].Sub(&offset, &start)
		default:
			out[i].Set(&start)
		}
	}
	state.wide = true
	return true
}

// Advance returns the exact state after ticks individual simultaneous steps.
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	d := len(state)
	size := d * (d + 1)
	period := int64(len(schedule))
	x := newBlock(d)
	if ticks == 1 {
		// A single step has magnitude at most 16 * 10^12 + 10^6.
		for i, row := range schedule[0] {
			value := row[d]
			for j, v := range state {
				value += row[j] * v
			}
			x.small[i] = value
		}
		return x.result(), true
	}
	copy(x.small, state)
	if ticks == 0 {
		return x.result(), true
	}
	step, tmp := newBlock(size), newBlock(d)
	if ticks >= 2*period {
		count := ticks / period
		ticks %= period
		power, scratch := newBlock(size), newBlock(size)
		power.load(schedule[0])
		for _, raw := range schedule[1:] {
			step.load(raw)
			if !scratch.product(step, power, d) {
				return nil, false
			}
			power, scratch = scratch, power
		}
		for ; count > 0; count >>= 1 {
			// A swap with offsets becomes two translations after squaring.
			if count >= 4 && separate(x, power, count) {
				break
			}
			if count&1 != 0 {
				if !tmp.product(power, x, d) {
					return nil, false
				}
				x, tmp = tmp, x
			}
			if count > 1 {
				if !scratch.product(power, power, d) {
					return nil, false
				}
				power, scratch = scratch, power
			}
		}
	}
	// At most 31 direct steps, including a short run without a period build.
	for i := int64(0); i < ticks; i++ {
		step.load(schedule[i%period])
		if !tmp.product(step, x, d) {
			return nil, false
		}
		x, tmp = tmp, x
	}
	return x.result(), true
}
