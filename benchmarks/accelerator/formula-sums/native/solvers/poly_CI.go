package main

import "math/bits"

const capCI = 1_000_000_000_000_000

// Bit 4*(i+j)+j names x^i*y^j. Keys add under multiplication.
// A constant plus one monomial fits inline, including every affine
// numerator in x. Allocate more space only for a second variable term.
type valueCI struct {
	mask       uint32
	base, term int64
	more       *[16]int64
}

func (p *valueCI) getCI(i int) int64 {
	if p.mask&(1<<i) == 0 {
		return 0
	}
	if i == 0 {
		return p.base
	}
	if p.more == nil {
		return p.term
	}
	return p.more[i]
}

func (p *valueCI) putCI(i int, v int64) bool {
	if v < -capCI || v > capCI {
		return false
	}
	bit := uint32(1) << i
	if v == 0 {
		p.mask &^= bit
		return true
	}
	if i == 0 {
		p.base = v
	} else if p.more != nil {
		p.more[i] = v
	} else if old := p.mask &^ 1; old == 0 || old == bit {
		p.term = v
	} else {
		p.more = new([16]int64)
		p.more[bits.TrailingZeros32(old)] = p.term
		p.more[i] = v
	}
	p.mask |= bit
	return true
}

func (p *valueCI) addCI(q valueCI, sign int64) bool {
	for m := q.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros32(m)
		if !p.putCI(i, p.getCI(i)+sign*q.getCI(i)) {
			return false
		}
	}
	return true
}

// Sign extension from the input words corrects the unsigned product.
func wideCI(x, y int64) (uint64, uint64) {
	h, l := bits.Mul64(uint64(x), uint64(y))
	return h - uint64((x>>63)&y) - uint64((y>>63)&x), l
}

// Each output has at most three contributions of magnitude 10^30.
// Keep both words until cancellation is complete. Neither operand is
// overwritten, so a cubed expression can reuse the original base.
func expandedCI(a, b valueCI) (out valueCI, ok bool) {
	var hi, lo [16]uint64
	var used uint32
	for m := a.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros32(m)
		u := a.getCI(i)
		used |= b.mask << i
		for r := b.mask; r != 0; r &= r - 1 {
			j := bits.TrailingZeros32(r)
			h, l := wideCI(u, b.getCI(j))
			l, c := bits.Add64(lo[i+j], l, 0)
			lo[i+j] = l
			hi[i+j] += h + c
		}
	}
	for ; used != 0; used &= used - 1 {
		k := bits.TrailingZeros32(used)
		v := int64(lo[k])
		if hi[k] != uint64(v>>63) || !out.putCI(k, v) {
			return out, false
		}
	}
	return out, true
}

func timesCI(a, b valueCI) (out valueCI, ok bool) {
	if a.mask == 0 || b.mask == 0 {
		return out, true
	}
	// The highest keys give a unique product. A key sum above 15
	// is exactly the degree violation, even before expanding.
	if bits.Len32(a.mask)+bits.Len32(b.mask) > 17 {
		return out, false
	}
	if a.mask&(a.mask-1) != 0 {
		if b.mask&(b.mask-1) != 0 {
			return expandedCI(a, b)
		}
		a, b = b, a
	}
	// Multiplication by one monomial only shifts and scales.
	i := bits.TrailingZeros32(a.mask)
	u := a.getCI(i)
	for m := b.mask; m != 0; m &= m - 1 {
		j := bits.TrailingZeros32(m)
		h, l := wideCI(u, b.getCI(j))
		if h != uint64(int64(l)>>63) || !out.putCI(i+j, int64(l)) {
			return out, false
		}
	}
	return out, true
}

type readerCI struct {
	t       []string
	args    map[string]int64
	grid    bool
	floors  int
	a, b, d int64
}

func (r *readerCI) takeCI(s string) bool {
	if len(r.t) == 0 || r.t[0] != s {
		return false
	}
	r.t = r.t[1:]
	return true
}

func (r *readerCI) nextCI() string {
	if len(r.t) == 0 {
		return ""
	}
	s := r.t[0]
	r.t = r.t[1:]
	return s
}

// Only a single token may appear inside divisor/exponent parentheses.
func (r *readerCI) singleCI() string {
	start := len(r.t)
	for r.takeCI("(") {
	}
	pairs := start - len(r.t)
	s := r.nextCI()
	for ; pairs > 0; pairs-- {
		if !r.takeCI(")") {
			return ""
		}
	}
	return s
}

func (r *readerCI) numberCI(s string) (int64, bool) {
	if s == "" {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := r.args[s]
		return v, ok && v >= -capCI && v <= capCI
	}
	if len(s) > 16 || len(s) > 1 && s[0] == '0' {
		return 0, false
	}
	var v int64
	for i := 0; i < len(s); i++ {
		x := s[i] - '0'
		if x > 9 {
			return 0, false
		}
		v = v*10 + int64(x)
	}
	return v, v <= capCI
}

func (r *readerCI) factorCI() (p valueCI, ok bool) {
	s := r.nextCI()
	neg := false
	for s == "-" || s == "+" {
		neg = neg != (s == "-")
		s = r.nextCI()
	}
	switch s {
	case "(":
		p, ok = r.exprCI()
		if !ok || !r.takeCI(")") {
			return p, false
		}
	case "x":
		p.mask, p.term = 1<<4, 1
	case "y":
		if !r.grid {
			return p, false
		}
		p.mask, p.term = 1<<5, 1
	default:
		v, valid := r.numberCI(s)
		if !valid || !p.putCI(0, v) {
			return p, false
		}
	}
	if r.takeCI("**") {
		e := r.singleCI()
		if e != "2" && e != "3" {
			return p, false
		}
		square, valid := timesCI(p, p)
		if !valid {
			return p, false
		}
		if e == "3" {
			p, ok = timesCI(square, p)
			if !ok {
				return p, false
			}
		} else {
			p = square
		}
	}
	if neg && p.more == nil {
		p.base, p.term = -p.base, -p.term
	} else if neg {
		for m := p.mask; m != 0; m &= m - 1 {
			i := bits.TrailingZeros32(m)
			p.putCI(i, -p.getCI(i))
		}
	}
	return p, true
}

func (r *readerCI) exprCI() (sum valueCI, ok bool) {
	sign := int64(1)
	for {
		prior := r.floors
		p, valid := r.factorCI()
		if !valid {
			return sum, false
		}
		for {
			if r.takeCI("*") {
				q, valid := r.factorCI()
				if !valid {
					return sum, false
				}
				p, ok = timesCI(p, q)
				if !ok {
					return sum, false
				}
			} else if r.takeCI("//") {
				// All floors seen since this product started belong
				// to its left operand, even if their terms vanished.
				if r.grid || prior != r.floors || p.mask&^(1|1<<4) != 0 {
					return sum, false
				}
				d, valid := r.numberCI(r.singleCI())
				a, b := p.getCI(4), p.getCI(0)
				if !valid || d <= 0 || r.d != 0 && (r.a != a || r.b != b || r.d != d) {
					return sum, false
				}
				r.a, r.b, r.d = a, b, d
				r.floors++
				p = valueCI{mask: 1 << 5, term: 1}
			} else {
				break
			}
		}
		if sum.mask == 0 && sign > 0 {
			sum = p
		} else if !sum.addCI(p, sign) {
			return sum, false
		}
		if r.takeCI("+") {
			sign = 1
		} else if r.takeCI("-") {
			sign = -1
		} else {
			return sum, true
		}
	}
}

func polyCI(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	r := readerCI{t: tokens, args: params, grid: grid}
	p, ok := r.exprCI()
	if !ok || len(r.t) != 0 {
		return Poly{}, false
	}
	out := Poly{A: r.a, B: r.b, D: r.d}
	for m := p.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros32(m)
		k := i >> 2
		out.C[k*(k+1)/2+(i&3)] = p.getCI(i)
	}
	return out, true
}
