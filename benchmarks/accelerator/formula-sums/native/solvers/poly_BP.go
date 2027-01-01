package main

import "math/bits"

const limitBP int64 = 1_000_000_000_000_000

// The mask marks exactly the nonzero coefficients. Bits 0, 1..2,
// 3..5 and 6..9 encode the constant through cubic homogeneous parts.
type valueBP struct {
	c    [10]int64
	mask uint
}

func (v *valueBP) addBP(w *valueBP, sign int64) bool {
	v.mask |= w.mask
	for m := w.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros(m)
		a := v.c[i] + sign*w.c[i] // magnitude at most 2*limitBP
		if a < -limitBP || a > limitBP {
			return false
		}
		v.c[i] = a
		if a == 0 {
			v.mask &^= 1 << i
		}
	}
	return true
}

// Only called with a nonzero scalar. All terms share one bound.
func (v *valueBP) scaleBP(k int64) bool {
	if k == 1 {
		return true
	}
	bound := limitBP
	if k != -1 {
		bound /= max(k, -k)
	}
	for m := v.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros(m)
		if v.c[i] < -bound || v.c[i] > bound {
			return false
		}
		v.c[i] *= k
	}
	return true
}

func (v *valueBP) multiplyBP(w *valueBP) bool {
	l, r := v, w
	if l.mask > r.mask {
		l, r = r, l
	}
	if l.mask == 0 {
		*v = valueBP{}
		return true
	}
	if l.mask == 1 {
		k := l.c[0]
		if r != v {
			*v = *r
		}
		return v.scaleBP(k)
	}
	// Degrees of nonzero polynomials add over the integers. The
	// smaller factor must be linear, the other at most quadratic.
	if l.mask >= 8 || r.mask >= 64 {
		return false
	}
	index := [3][6]uint8{{0, 1, 2, 3, 4, 5}, {1, 3, 4, 6, 7, 8}, {2, 4, 5, 7, 8, 9}}
	var out valueBP
	if l.mask&(l.mask-1) == 0 {
		// Multiplication by a single monomial cannot merge terms.
		i := bits.TrailingZeros(l.mask)
		for m := r.mask; m != 0; m &= m - 1 {
			j := bits.TrailingZeros(m)
			k := index[i][j]
			out.c[k] = r.c[j]
			out.mask |= 1 << k
		}
		scalar := l.c[i]
		*v = out
		return v.scaleBP(scalar)
	}

	// Keep both limbs until contributions to the same coefficient
	// have cancelled. Each coefficient has at most three products,
	// so its magnitude stays below 2^102. Correct the high limb of
	// each unsigned product for the signs of its two operands.
	var high [10]uint64
	for m := l.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros(m)
		a := l.c[i]
		for n := r.mask; n != 0; n &= n - 1 {
			j := bits.TrailingZeros(n)
			b := r.c[j]
			k := index[i][j]
			hi, lo := bits.Mul64(uint64(a), uint64(b))
			hi -= uint64(a>>63) & uint64(b)
			hi -= uint64(b>>63) & uint64(a)
			lo, carry := bits.Add64(uint64(out.c[k]), lo, 0)
			out.c[k] = int64(lo)
			high[k] += hi + carry
			out.mask |= 1 << k
		}
	}
	for m := out.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros(m)
		a := out.c[i]
		if high[i] != uint64(a>>63) || a < -limitBP || a > limitBP {
			return false
		}
		if a == 0 {
			out.mask &^= 1 << i
		}
	}
	*v = out
	return true
}

type readerBP struct {
	tokens      []string
	params      map[string]int64
	grid        bool
	pos, floors int
	a, b, d     int64
}

func (p *readerBP) peekBP() string {
	if p.pos >= len(p.tokens) {
		return ""
	}
	return p.tokens[p.pos]
}

func (p *readerBP) takeBP(token string) bool {
	if p.peekBP() != token {
		return false
	}
	p.pos++
	return true
}

// Parameter names are identifiers by contract. Decimal tokens have
// at most sixteen digits, so their conversion cannot overflow int64.
func (p *readerBP) scalarBP(token string) (int64, bool) {
	if len(token) == 0 {
		return 0, false
	}
	if token[0] < '0' || token[0] > '9' {
		v, ok := p.params[token]
		return v, ok && v >= -limitBP && v <= limitBP
	}
	if len(token) > 16 || len(token) > 1 && token[0] == '0' {
		return 0, false
	}
	var v int64
	for i := 0; i < len(token); i++ {
		digit := token[i] - '0'
		if digit > 9 {
			return 0, false
		}
		v = 10*v + int64(digit)
	}
	return v, v <= limitBP
}

// Only parentheses may surround the one exponent or divisor token.
// In particular a parameter whose value is 2 is not a literal power.
func (p *readerBP) singleBP(exponent bool) (int64, bool) {
	depth := 0
	for p.takeBP("(") {
		depth++
	}
	token := p.peekBP()
	if token == "" {
		return 0, false
	}
	p.pos++
	for ; depth > 0; depth-- {
		if !p.takeBP(")") {
			return 0, false
		}
	}
	if exponent {
		if token == "2" {
			return 2, true
		}
		return 3, token == "3"
	}
	k, ok := p.scalarBP(token)
	return k, ok && k > 0
}

func (p *readerBP) signedBP(v *valueBP) bool {
	negative := false
	for {
		if p.takeBP("-") {
			negative = !negative
		} else if !p.takeBP("+") {
			break
		}
	}
	token := p.peekBP()
	if token == "" {
		return false
	}
	p.pos++
	switch token {
	case "(":
		if !p.sumBP(v) || !p.takeBP(")") {
			return false
		}
	case "x":
		*v = valueBP{c: [10]int64{1: 1}, mask: 2}
	case "y":
		if !p.grid {
			return false
		}
		*v = valueBP{c: [10]int64{2: 1}, mask: 4}
	default:
		k, ok := p.scalarBP(token)
		if !ok {
			return false
		}
		*v = valueBP{c: [10]int64{k}}
		if k != 0 {
			v.mask = 1
		}
	}
	if p.takeBP("**") {
		power, ok := p.singleBP(true)
		if !ok {
			return false
		}
		base := *v
		if !v.multiplyBP(&base) || power == 3 && !v.multiplyBP(&base) {
			return false
		}
	}
	return !negative || v.scaleBP(-1)
}

func (p *readerBP) productBP(v *valueBP) bool {
	// The change in this counter tracks syntactic floor dependencies
	// through cancellation and multiplication by zero. A separate
	// product in a sum may repeat the same evaluated triple.
	before := p.floors
	if !p.signedBP(v) {
		return false
	}
	var w valueBP
	for {
		switch p.peekBP() {
		case "*":
			p.pos++
			if !p.signedBP(&w) || !v.multiplyBP(&w) {
				return false
			}
		case "//":
			if p.grid || p.floors != before || v.mask > 3 {
				return false
			}
			p.pos++
			d, ok := p.singleBP(false)
			a, b := v.c[1], v.c[0]
			if !ok || p.d != 0 && (p.a != a || p.b != b || p.d != d) {
				return false
			}
			p.a, p.b, p.d = a, b, d
			p.floors++
			*v = valueBP{c: [10]int64{2: 1}, mask: 4}
		default:
			return true
		}
	}
}

func (p *readerBP) sumBP(v *valueBP) bool {
	if !p.productBP(v) {
		return false
	}
	var w valueBP
	for {
		sign := int64(1)
		if p.takeBP("-") {
			sign = -1
		} else if !p.takeBP("+") {
			return true
		}
		if !p.productBP(&w) || !v.addBP(&w, sign) {
			return false
		}
	}
}

func polyBP(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	p := readerBP{tokens: tokens, params: params, grid: grid}
	var v valueBP
	if !p.sumBP(&v) || p.pos != len(tokens) {
		return Poly{}, false
	}
	return Poly{C: v.c, A: p.a, B: p.b, D: p.d}, true
}
