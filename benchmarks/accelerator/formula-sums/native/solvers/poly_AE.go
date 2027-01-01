package main

import "math/bits"

const limitAE int64 = 1_000_000_000_000_000

type termsAE [10]int64

func degreeAE(q *termsAE) int {
	if q[6]|q[7]|q[8]|q[9] != 0 {
		return 3
	}
	if q[3]|q[4]|q[5] != 0 {
		return 2
	}
	if q[1]|q[2] != 0 {
		return 1
	}
	return 0
}

func absAE(x int64) int64 {
	if x < 0 {
		return -x
	}
	return x
}

// One affine factor times one quadratic. Accumulate like powers before
// checking the limit. A coefficient has at most three products of size
// 10^30, so signed 128 bits suffice. Reinterpreting a negative operand
// as unsigned adds 2^64 times the other operand to the product.
func wideAE(out, a, b *termsAE) bool {
	var high [10]uint64
	positions := [3][6]uint8{{0, 1, 2, 3, 4, 5}, {1, 3, 4, 6, 7, 8}, {2, 4, 5, 7, 8, 9}}
	for i, u := range a[:3] {
		if u == 0 {
			continue
		}
		for j, v := range b[:6] {
			if v == 0 {
				continue
			}
			k := positions[i][j]
			hi, lo := bits.Mul64(uint64(u), uint64(v))
			hi -= uint64(u>>63) & uint64(v)
			hi -= uint64(v>>63) & uint64(u)
			lo, carry := bits.Add64(lo, uint64(out[k]), 0)
			high[k] += hi + carry
			out[k] = int64(lo)
		}
	}
	for i, v := range out {
		if int64(high[i]) != v>>63 {
			return false
		}
	}
	return true
}

// Degrees add for nonzero polynomials over the integers. Therefore every
// legal nonscalar product has an affine factor and degree at most three.
func multiplyAE(left, right *termsAE) bool {
	a, b := left, right
	m, n := degreeAE(a), degreeAE(b)
	if m+n > 3 {
		return false
	}
	if m > n {
		a, b, m, n = b, a, n, m
	}
	if m == 0 {
		k := a[0]
		if k == 0 {
			*left = termsAE{}
			return true
		}
		if k == 1 {
			*left = *b
			return true
		}
		bound := limitAE / absAE(k)
		// Both inputs already vanish above degree n.
		for i, v := range b[:(n+1)*(n+2)/2] {
			if v < -bound || v > bound {
				return false
			}
			left[i] = k * v
		}
		return true
	}
	var q termsAE
	// Bounding the affine factor's coefficient sum by 9000 keeps every
	// partial sum at most 9*10^18 in magnitude, within int64.
	if absAE(a[0])+absAE(a[1])+absAE(a[2]) <= 9000 {
		s, x, y := a[0], a[1], a[2]
		q = termsAE{s * b[0], s*b[1] + x*b[0], s*b[2] + y*b[0],
			s*b[3] + x*b[1], s*b[4] + x*b[2] + y*b[1], s*b[5] + y*b[2],
			x * b[3], x*b[4] + y*b[3], x*b[5] + y*b[4], y * b[5]}
	} else if !wideAE(&q, a, b) {
		return false
	}
	for _, v := range q {
		if v < -limitAE || v > limitAE {
			return false
		}
	}
	*left = q
	return true
}

// Recursive descent over the caller's token slice, with no syntax tree.
// floors counts occurrences even when all their coefficients cancel.
type readerAE struct {
	tokens      []string
	params      map[string]int64
	grid        bool
	pos, floors int
	a, b, d     int64
}

func (p *readerAE) peek() string {
	if p.pos >= len(p.tokens) {
		return ""
	}
	return p.tokens[p.pos]
}

func (p *readerAE) take(s string) bool {
	if p.peek() != s {
		return false
	}
	p.pos++
	return true
}

func (p *readerAE) scalar(s string) (int64, bool) {
	if s == "" {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := p.params[s]
		return v, ok && v >= -limitAE && v <= limitAE
	}
	// At most sixteen digits, safely below the signed word limit.
	if len(s) > 16 || len(s) > 1 && s[0] == '0' {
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
	return v, v <= limitAE
}

// Exponents and divisors accept parentheses around a single token only.
// This intentionally rejects signs and computed constants in both places.
func (p *readerAE) operand(power bool) (int64, bool) {
	depth := 0
	for p.take("(") {
		depth++
	}
	s := p.peek()
	if s == "" || power && s != "2" && s != "3" {
		return 0, false
	}
	p.pos++
	for ; depth > 0; depth-- {
		if !p.take(")") {
			return 0, false
		}
	}
	if power {
		return int64(s[0] - '0'), true
	}
	v, ok := p.scalar(s)
	return v, ok && v > 0
}

func (p *readerAE) factor(out *termsAE) bool {
	neg := false
	s := p.peek()
	for s == "+" || s == "-" {
		if s == "-" {
			neg = !neg
		}
		p.pos++
		s = p.peek()
	}
	if s == "" {
		return false
	}
	p.pos++
	switch s {
	case "(":
		if !p.expr(out) || !p.take(")") {
			return false
		}
	case "x":
		out[1] = 1
	case "y":
		if !p.grid {
			return false
		}
		out[2] = 1
	default:
		v, ok := p.scalar(s)
		if !ok {
			return false
		}
		out[0] = v
	}
	if p.take("**") {
		e, ok := p.operand(true)
		base := *out
		if !ok || !multiplyAE(out, &base) || e == 3 && !multiplyAE(out, &base) {
			return false
		}
	}
	// Unary signs bind less tightly than powers.
	if neg {
		for i, v := range out {
			out[i] = -v
		}
	}
	return true
}

func (p *readerAE) product(out *termsAE) bool {
	before := p.floors
	if !p.factor(out) {
		return false
	}
	for {
		switch p.peek() {
		case "*":
			p.pos++
			var rhs termsAE
			if !p.factor(&rhs) || !multiplyAE(out, &rhs) {
				return false
			}
		case "//":
			// Any floor read since this product began is inside the
			// numerator. Floors in earlier independent terms are allowed.
			if p.grid || p.floors != before || out[2] != 0 || degreeAE(out) > 1 {
				return false
			}
			p.pos++
			d, ok := p.operand(false)
			if !ok || before != 0 && (p.a != out[1] || p.b != out[0] || p.d != d) {
				return false
			}
			p.a, p.b, p.d = out[1], out[0], d
			p.floors++
			*out = termsAE{2: 1}
		default:
			return true
		}
	}
}

func (p *readerAE) expr(out *termsAE) bool {
	if !p.product(out) {
		return false
	}
	for {
		op := p.peek()
		if op != "+" && op != "-" {
			return true
		}
		p.pos++
		var rhs termsAE
		if !p.product(&rhs) {
			return false
		}
		minus := op == "-"
		for i, v := range rhs {
			if minus {
				v = -v
			}
			out[i] += v
			if out[i] < -limitAE || out[i] > limitAE {
				return false
			}
		}
	}
}

// polyAE consumes one complete expression. Each branch starts with a
// zeroed coefficient array and checks each operation before reading on.
func polyAE(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	p := readerAE{tokens: tokens, params: params, grid: grid}
	var q termsAE
	if !p.expr(&q) || p.pos != len(tokens) {
		return Poly{}, false
	}
	return Poly{C: q, A: p.a, B: p.b, D: p.d}, true
}
