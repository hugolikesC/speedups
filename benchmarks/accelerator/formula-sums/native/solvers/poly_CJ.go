package main

import "math/bits"

const limitCJ int64 = 1_000_000_000_000_000

type coeffCJ [10]int64

func (p *coeffCJ) degreeCJ() int {
	switch {
	case p[6]|p[7]|p[8]|p[9] != 0:
		return 3
	case p[3]|p[4]|p[5] != 0:
		return 2
	case p[1]|p[2] != 0:
		return 1
	}
	return 0
}

// Signed two-word accumulation. For a negative input the unsigned
// multiplicand includes an extra 2^64. Subtract its cross term from
// the high word. At most three products of magnitude 10^30 enter a slot.
type wideCJ struct{ lo, hi uint64 }

func (w *wideCJ) addCJ(x, y int64) {
	hi, lo := bits.Mul64(uint64(x), uint64(y))
	hi -= uint64(x>>63) & uint64(y)
	hi -= uint64(y>>63) & uint64(x)
	lo, carry := bits.Add64(w.lo, lo, 0)
	w.lo, w.hi = lo, w.hi+hi+carry
}

func (dst *coeffCJ) mulCJ(q *coeffCJ) bool {
	a, b := dst, q
	da, db := a.degreeCJ(), b.degreeCJ()
	if da > db {
		a, b, da, db = b, a, db, da
	}
	// Nonzero leading homogeneous parts multiply to a nonzero part.
	if da+db > 3 {
		return false
	}
	size := (db + 1) * (db + 2) / 2
	if da == 0 {
		k := a[0]
		if k == 0 {
			*dst = coeffCJ{}
			return true
		}
		if k == 1 {
			*dst = *b
			return true
		}
		bound := limitCJ / max(k, -k)
		for i, w := range b[:size] {
			if w < -bound || w > bound {
				return false
			}
			dst[i] = k * w
		}
		return true
	}
	// The smaller factor is linear. Biasing and ORing checks whether
	// every coefficient lies in [-2^24, 2^24). Then even the largest
	// dot product fits the result bound since 3*2^48 < 10^15.
	c, x, y := a[0], a[1], a[2]
	u, v, w, h, j, k := b[0], b[1], b[2], b[3], b[4], b[5]
	const biasCJ = 1 << 24
	mask := (c + biasCJ) | (x + biasCJ) | (y + biasCJ) |
		(u + biasCJ) | (v + biasCJ) | (w + biasCJ) |
		(h + biasCJ) | (j + biasCJ) | (k + biasCJ)
	if uint64(mask) < 2*biasCJ {
		*dst = coeffCJ{
			c * u,
			c*v + x*u, c*w + y*u,
			c*h + x*v, c*j + x*w + y*v, c*k + y*w,
			x * h, x*j + y*h, x*k + y*j, y * k,
		}
		return true
	}
	// For large inputs combine like terms before checking the bound.
	// Each term at i contributes at i and at its x and y shifts.
	var acc [10]wideCJ
	for i, w := range b[:size] {
		if w == 0 {
			continue
		}
		j := [6]int{1, 3, 4, 6, 7, 8}[i]
		acc[i].addCJ(a[0], w)
		acc[j].addCJ(a[1], w)
		acc[j+1].addCJ(a[2], w)
	}
	for i, v := range acc {
		z := int64(v.lo)
		if v.hi != uint64(z>>63) || z < -limitCJ || z > limitCJ {
			return false
		}
		dst[i] = z
	}
	return true
}

type readerCJ struct {
	tokens      []string
	params      map[string]int64
	grid        bool
	pos, floors int
	a, b, d     int64
}

func (r *readerCJ) peekCJ() string {
	if r.pos < len(r.tokens) {
		return r.tokens[r.pos]
	}
	return ""
}

func (r *readerCJ) eatCJ(s string) bool {
	if r.peekCJ() != s {
		return false
	}
	r.pos++
	return true
}

// Exponents and divisors allow redundant parentheses around one token.
func (r *readerCJ) singleCJ() string {
	depth := 0
	for r.eatCJ("(") {
		depth++
	}
	s := r.peekCJ()
	if s == "" {
		return ""
	}
	r.pos++
	for ; depth > 0; depth-- {
		if !r.eatCJ(")") {
			return ""
		}
	}
	return s
}

func (r *readerCJ) numberCJ(s string) (int64, bool) {
	if s == "" {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := r.params[s]
		return v, ok && v >= -limitCJ && v <= limitCJ
	}
	if len(s) > 16 || len(s) > 1 && s[0] == '0' {
		return 0, false
	}
	var v int64
	for i := 0; i < len(s); i++ {
		d := s[i] - '0'
		if d > 9 {
			return 0, false
		}
		v = 10*v + int64(d)
	}
	return v, v <= limitCJ
}

// Each parse starts with a zeroed destination. Apply unary signs after
// exponentiation, checking a cube's intermediate square separately.
func (r *readerCJ) powerCJ(p *coeffCJ) bool {
	neg := false
	s := r.peekCJ()
	for s == "+" || s == "-" {
		neg = neg != (s == "-")
		r.pos++
		s = r.peekCJ()
	}
	if s == "" {
		return false
	}
	r.pos++
	switch s {
	case "x":
		p[1] = 1
	case "y":
		if !r.grid {
			return false
		}
		p[2] = 1
	case "(":
		if !r.sumCJ(p) || !r.eatCJ(")") {
			return false
		}
	default:
		v, ok := r.numberCJ(s)
		if !ok {
			return false
		}
		p[0] = v
	}
	if r.eatCJ("**") {
		e := r.singleCJ()
		if e != "2" && e != "3" {
			return false
		}
		base := *p
		if !p.mulCJ(&base) || e == "3" && !p.mulCJ(&base) {
			return false
		}
	}
	if neg {
		for i := range p {
			p[i] = -p[i]
		}
	}
	return true
}

func (r *readerCJ) termCJ(p *coeffCJ) bool {
	// Floors consumed since this product began belong to the left
	// operand of any following //. Cancellation cannot erase that fact.
	before := r.floors
	if !r.powerCJ(p) {
		return false
	}
	for {
		switch r.peekCJ() {
		case "*":
			r.pos++
			var q coeffCJ
			if !r.powerCJ(&q) || !p.mulCJ(&q) {
				return false
			}
		case "//":
			if r.grid || r.floors != before || p.degreeCJ() > 1 {
				return false
			}
			r.pos++
			d, ok := r.numberCJ(r.singleCJ())
			if !ok || d <= 0 {
				return false
			}
			if r.floors != 0 && (r.a != p[1] || r.b != p[0] || r.d != d) {
				return false
			}
			r.a, r.b, r.d = p[1], p[0], d
			r.floors++
			*p = coeffCJ{2: 1}
		default:
			return true
		}
	}
}

func (r *readerCJ) sumCJ(p *coeffCJ) bool {
	if !r.termCJ(p) {
		return false
	}
	for {
		op := r.peekCJ()
		if op != "+" && op != "-" {
			return true
		}
		r.pos++
		var q coeffCJ
		if !r.termCJ(&q) {
			return false
		}
		for i, w := range q {
			if op == "-" {
				w = -w
			}
			v := p[i] + w
			if v < -limitCJ || v > limitCJ {
				return false
			}
			p[i] = v
		}
	}
}

func polyCJ(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	r := readerCJ{tokens: tokens, params: params, grid: grid}
	var p coeffCJ
	if !r.sumCJ(&p) || r.pos != len(tokens) {
		return Poly{}, false
	}
	return Poly{C: p, A: r.a, B: r.b, D: r.d}, true
}
