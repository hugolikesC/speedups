package engine

import (
	"math/big"
	"math/bits"
)

const (
	maxWidth = 17 // 16 fields plus the homogeneous coordinate
	cutoff   = 1 << 29
	maxBits  = 4096
)

// A completed value is immutable. A wide value has word zero and may
// be shared by several rows. A narrow value has absolute value < 2^29.
type value struct {
	word int64
	wide *big.Int
}

func integer(x int64) value {
	if x > -cutoff && x < cutoff {
		return value{word: x}
	}
	return value{wide: big.NewInt(x)}
}

// A sum owns its wide accumulator until finish transfers ownership.
// Even 17 narrow products sum to less than 17*2^58 < 2^63 in magnitude.
type sum struct {
	word int64
	wide *big.Int
}

func (s *sum) product(x, y value, tmp *big.Int) {
	if x.wide == nil && y.wide == nil {
		s.word += x.word * y.word
		return
	}
	if x.wide == nil {
		x, y = y, x
	}
	if y.wide == nil && y.word == 0 {
		return
	}
	if s.wide == nil {
		s.wide = new(big.Int)
	}
	switch {
	case y.wide != nil:
		s.wide.Add(s.wide, tmp.Mul(x.wide, y.wide))
	case y.word == 1:
		s.wide.Add(s.wide, x.wide)
	case y.word == -1:
		s.wide.Sub(s.wide, x.wide)
	default:
		tmp.SetInt64(y.word)
		s.wide.Add(s.wide, tmp.Mul(tmp, x.wide))
	}
}

func (s *sum) finish(tmp *big.Int) (value, bool) {
	w, z := s.word, s.wide
	*s = sum{}
	if z == nil {
		return integer(w), true
	}
	if w != 0 {
		z.Add(z, tmp.SetInt64(w))
	}
	size := z.BitLen()
	if size > maxBits {
		return value{}, false
	}
	if size <= 29 {
		return value{word: z.Int64()}, true
	}
	return value{wide: z}, true
}

type vector [maxWidth]value

type row struct {
	mask uint32
	v    vector
}

func load(dst []row, step [][]int64) {
	d := len(step)
	for i, input := range step {
		r := &dst[i]
		*r = row{}
		for j, x := range input {
			if x != 0 {
				r.v[j].word = x
				r.mask |= 1 << j
			}
		}
	}
	dst[d] = row{mask: 1 << d}
	dst[d].v[d].word = 1
}

// Compute left after right into separate storage. The last row is the
// fixed unit coordinate. Every completed row has zeros outside its mask.
func compose(dst, left, right []row, tmp *big.Int) bool {
	constant := uint32(1) << (len(left) - 1)
	var totals [maxWidth]sum
	for i := range left {
		r := &left[i]
		if r.mask == 0 || r.mask == constant {
			dst[i] = *r
			continue
		}
		if r.mask&(r.mask-1) == 0 {
			j := bits.TrailingZeros32(r.mask)
			if r.v[j].word == 1 {
				dst[i] = right[j]
				continue
			}
		}

		var touched uint32
		for active := r.mask; active != 0; active &= active - 1 {
			j := bits.TrailingZeros32(active)
			b := &right[j]
			touched |= b.mask
			for m := b.mask; m != 0; m &= m - 1 {
				k := bits.TrailingZeros32(m)
				totals[k].product(r.v[j], b.v[k], tmp)
			}
		}
		out := &dst[i]
		*out = row{}
		for m := touched; m != 0; m &= m - 1 {
			k := bits.TrailingZeros32(m)
			v, ok := totals[k].finish(tmp)
			if !ok {
				return false
			}
			if v.word != 0 || v.wide != nil {
				out.v[k] = v
				out.mask |= 1 << k
			}
		}
	}
	return true
}

func apply(dst, src *vector, matrix []row, tmp *big.Int) bool {
	for i := 0; i < len(matrix)-1; i++ {
		r := &matrix[i]
		var total sum
		for m := r.mask; m != 0; m &= m - 1 {
			j := bits.TrailingZeros32(m)
			total.product(r.v[j], src[j], tmp)
		}
		v, ok := total.finish(tmp)
		if !ok {
			return false
		}
		dst[i] = v
	}
	return true
}

// The residual schedule and short jobs need no converted matrices.
func single(dst, src *vector, step [][]int64, tmp *big.Int) bool {
	d := len(step)
	for i, r := range step {
		total := sum{word: r[d]}
		for j, c := range r[:d] {
			if c != 0 {
				total.product(value{word: c}, src[j], tmp)
			}
		}
		v, ok := total.finish(tmp)
		if !ok {
			return false
		}
		dst[i] = v
	}
	return true
}

func independent(period []row, times int64) bool {
	d := len(period) - 1
	for i := 0; i < d; i++ {
		r := &period[i]
		a, b := r.v[i], r.v[d]
		if r.mask&^(1<<d|1<<i) != 0 || a.wide != nil || a.word < -1 || a.word > 1 {
			return false
		}
		// All skipped translations must fit, even if the final state
		// cancels a large displacement. A narrow offset needs at most
		// 29 + 50 bits. Fall back to squaring if the wide bound is loose.
		if a.word == 1 && b.wide != nil && b.wide.BitLen()+bits.Len64(uint64(times)) > maxBits {
			return false
		}
	}
	return true
}

// A reset is final after one application. A reflection is an involution.
// A translation adds the same offset once per complete period.
func repeatIndependent(x *vector, period []row, times int64, tmp *big.Int) bool {
	d := len(period) - 1
	multiplier := integer(times)
	for i := 0; i < d; i++ {
		a, b := period[i].v[i], period[i].v[d]
		var total sum
		switch a.word {
		case 0:
			x[i] = b
			continue
		case -1:
			if times&1 == 0 {
				continue
			}
			total.product(x[i], a, tmp)
			total.product(b, value{word: 1}, tmp)
		case 1:
			if b.word == 0 && b.wide == nil {
				continue
			}
			total.product(x[i], a, tmp)
			total.product(b, multiplier, tmp)
		}
		v, ok := total.finish(tmp)
		if !ok {
			return false
		}
		x[i] = v
	}
	return true
}

// Advance executes exactly ticks steps. Inputs follow the validated affine
// schedule contract. Growth is checked after each completed dot product.
func Advance(state []int64, schedule [][][]int64, ticks int64) ([]*big.Int, bool) {
	d := len(state)
	x, y := new(vector), new(vector)
	for i, v := range state {
		x[i].word = v
	}
	x[d].word, y[d].word = 1, 1
	var tmp big.Int
	width := int64(len(schedule))
	if ticks > 32 {
		rounds := ticks / width
		ticks -= rounds * width
		p := make([]row, d+1)
		var buf []row
		load(p, schedule[0])
		if width > 1 {
			buf = make([]row, d+1)
			next := make([]row, d+1)
			for _, step := range schedule[1:] {
				load(next, step)
				if !compose(buf, next, p, &tmp) {
					return nil, false
				}
				p, buf = buf, p
			}
		}
		for {
			// A permutation may first become independent after squaring.
			if rounds > 1 && independent(p, rounds) {
				if !repeatIndependent(x, p, rounds, &tmp) {
					return nil, false
				}
				break
			}
			if rounds&1 != 0 {
				if !apply(y, x, p, &tmp) {
					return nil, false
				}
				x, y = y, x
			}
			rounds >>= 1
			if rounds == 0 {
				break
			}
			if buf == nil {
				buf = make([]row, d+1)
			}
			if !compose(buf, p, p, &tmp) {
				return nil, false
			}
			p, buf = buf, p
		}
	}

	for i := int64(0); i < ticks; i++ {
		if !single(y, x, schedule[i%width], &tmp) {
			return nil, false
		}
		x, y = y, x
	}
	result := make([]*big.Int, d)
	for i, v := range x[:d] {
		if v.wide == nil {
			result[i] = big.NewInt(v.word)
		} else {
			result[i] = new(big.Int).Set(v.wide)
		}
	}
	return result, true
}
