package main

import "math/bits"

const limitD int64 = 1_000_000_000_000_000

// The mask records exactly the nonzero entries, in increasing total
// degree. Floor dependencies live in the parser, independent of zeros.
type termsD struct {
	c    [10]int64
	mask uint16
}

func (p *termsD) addD(q *termsD, subtract bool) bool {
	p.mask |= q.mask
	for m := q.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		v := q.c[i]
		if subtract {
			v = -v
		}
		v += p.c[i] // magnitude at most twice the limit
		if v < -limitD || v > limitD {
			return false
		}
		p.c[i] = v
		if v == 0 {
			p.mask &^= 1 << i
		}
	}
	return true
}

func (p *termsD) scaleD(k int64) bool {
	if k == 1 {
		return true
	}
	if k == 0 {
		*p = termsD{}
		return true
	}
	bound := limitD / k
	if bound < 0 {
		bound = -bound
	}
	for m := p.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		v := p.c[i]
		if v < -bound || v > bound {
			return false
		}
		p.c[i] = v * k
	}
	return true
}

// Each output coefficient needs at most three products, so 128 signed
// bits suffice. Correct the unsigned high word for each negative operand.
type wideD struct{ lo, hi uint64 }

func (w *wideD) accumulateD(a, b int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(b))
	hi -= uint64((a>>63)&b) + uint64((b>>63)&a)
	var carry uint64
	w.lo, carry = bits.Add64(w.lo, lo, 0)
	w.hi += hi + carry
}

func (p *termsD) multiplyD(q *termsD) bool {
	if p.mask == 0 {
		return true
	}
	if q.mask <= 1 {
		return p.scaleD(q.c[0])
	}
	if p.mask == 1 {
		k := p.c[0]
		*p = *q
		return p.scaleD(k)
	}
	// Leading homogeneous parts of nonzero integer polynomials
	// have nonzero product. One operand must be affine.
	if p.mask >= 64 || q.mask >= 64 || (p.mask >= 8 && q.mask >= 8) {
		return false
	}
	a, b := p, q
	if q.mask >= 8 || p.mask == 2 || p.mask == 4 {
		a, b = q, p
	}
	// Destination of each monomial times x. Times y goes one further.
	xslot := [6]int{1, 3, 4, 6, 7, 8}
	if b.mask == 2 || b.mask == 4 {
		j := bits.TrailingZeros16(b.mask)
		var out termsD
		for m := a.mask; m != 0; m &= m - 1 {
			i := bits.TrailingZeros16(m)
			k := xslot[i] + j - 1
			out.c[k] = a.c[i]
			out.mask |= 1 << k
		}
		k := b.c[j]
		*p = out
		return p.scaleD(k)
	}

	var sum [10]wideD
	var used uint16
	for m := a.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		for s := b.mask; s != 0; s &= s - 1 {
			j := bits.TrailingZeros16(s)
			k := i
			if j != 0 {
				k = xslot[i] + j - 1
			}
			sum[k].accumulateD(a.c[i], b.c[j])
			used |= 1 << k
		}
	}
	// Delay the range check until all like terms have combined.
	*p = termsD{}
	for m := used; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		v := int64(sum[i].lo)
		if sum[i].hi != uint64(v>>63) || v < -limitD || v > limitD {
			return false
		}
		if v != 0 {
			p.c[i] = v
			p.mask |= 1 << i
		}
	}
	return true
}

type readerD struct {
	t           []string
	params      map[string]int64
	grid        bool
	pos, floors int
	a, b, d     int64
}

func (r *readerD) numberD(s string) (int64, bool) {
	if s == "" {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := r.params[s]
		return v, ok && v >= -limitD && v <= limitD
	}
	if len(s) > 16 || (len(s) > 1 && s[0] == '0') {
		return 0, false
	}
	var v int64
	for i := 0; i < len(s); i++ {
		digit := s[i] - '0'
		if digit > 9 {
			return 0, false
		}
		v = 10*v + int64(digit)
	}
	return v, v <= limitD
}

// Divisors and exponents accept parentheses around one token only.
func (r *readerD) singleD() string {
	start := r.pos
	for r.pos < len(r.t) && r.t[r.pos] == "(" {
		r.pos++
	}
	if r.pos == len(r.t) {
		return ""
	}
	depth := r.pos - start
	s := r.t[r.pos]
	r.pos++
	for ; depth > 0; depth-- {
		if r.pos == len(r.t) || r.t[r.pos] != ")" {
			return ""
		}
		r.pos++
	}
	return s
}

// Each parse starts with an empty destination. Consume signs iteratively
// but apply them only after checking the power, including its square.
func (r *readerD) powerD(p *termsD) bool {
	neg := false
	for r.pos < len(r.t) && (r.t[r.pos] == "-" || r.t[r.pos] == "+") {
		neg = neg != (r.t[r.pos] == "-")
		r.pos++
	}
	if r.pos == len(r.t) {
		return false
	}
	s := r.t[r.pos]
	r.pos++
	switch s {
	case "(":
		if !r.sumD(p) || r.pos == len(r.t) || r.t[r.pos] != ")" {
			return false
		}
		r.pos++
	case "x":
		p.c[1], p.mask = 1, 2
	case "y":
		if !r.grid {
			return false
		}
		p.c[2], p.mask = 1, 4
	default:
		v, ok := r.numberD(s)
		if !ok {
			return false
		}
		if v != 0 {
			p.c[0], p.mask = v, 1
		}
	}
	if r.pos < len(r.t) && r.t[r.pos] == "**" {
		r.pos++
		e := r.singleD()
		if e != "2" && e != "3" {
			return false
		}
		base := *p
		if !p.multiplyD(&base) || (e == "3" && !p.multiplyD(&base)) {
			return false
		}
	}
	return !neg || p.scaleD(-1)
}

func (r *readerD) productD(p *termsD) bool {
	before := r.floors
	if !r.powerD(p) {
		return false
	}
	for r.pos < len(r.t) {
		switch r.t[r.pos] {
		case "*":
			r.pos++
			var q termsD
			if !r.powerD(&q) || !p.multiplyD(&q) {
				return false
			}
		case "//":
			// Since this product started, every floor seen belongs
			// to the numerator, even after algebraic cancellation.
			if r.grid || r.floors != before || p.mask >= 4 {
				return false
			}
			r.pos++
			d, ok := r.numberD(r.singleD())
			if !ok || d <= 0 {
				return false
			}
			a, b := p.c[1], p.c[0]
			if r.d != 0 && (r.a != a || r.b != b || r.d != d) {
				return false
			}
			r.a, r.b, r.d = a, b, d
			r.floors++
			*p = termsD{c: [10]int64{2: 1}, mask: 4}
		default:
			return true
		}
	}
	return true
}

func (r *readerD) sumD(p *termsD) bool {
	if !r.productD(p) {
		return false
	}
	for r.pos < len(r.t) {
		op := r.t[r.pos]
		if op != "+" && op != "-" {
			break
		}
		r.pos++
		var q termsD
		if !r.productD(&q) || !p.addD(&q, op == "-") {
			return false
		}
	}
	return true
}

func polyD(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	r := readerD{t: tokens, params: params, grid: grid}
	var p termsD
	// A lone atom cannot introduce a floor or need a precedence loop.
	if len(tokens) == 1 {
		ok := r.powerD(&p)
		return Poly{C: p.c}, ok
	}
	if !r.sumD(&p) || r.pos != len(tokens) {
		return Poly{}, false
	}
	return Poly{C: p.c, A: r.a, B: r.b, D: r.d}, true
}
