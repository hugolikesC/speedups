package main

import "math/bits"

const limitBD int64 = 1_000_000_000_000_000

// Raw products may be much larger than the allowed final coefficient.
// Each output combines at most three signed products of magnitude 10^30,
// well within a signed two-word accumulator.
type wideBD struct{ hi, lo uint64 }

func (w *wideBD) addBD(a, b int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(b))
	// Sign-extend each argument in the high word of the product.
	hi -= uint64(a>>63) & uint64(b)
	hi -= uint64(b>>63) & uint64(a)
	var carry uint64
	w.lo, carry = bits.Add64(w.lo, lo, 0)
	w.hi, _ = bits.Add64(w.hi, hi, carry)
}

func degreeBD(c *[10]int64) int {
	if c[6]|c[7]|c[8]|c[9] != 0 {
		return 3
	}
	if c[3]|c[4]|c[5] != 0 {
		return 2
	}
	if c[1]|c[2] != 0 {
		return 1
	}
	return 0
}

// For nonzero polynomials total degrees add, so every allowed product
// is scaling or an affine factor times a polynomial of degree at most two.
func multiplyBD(dst, q *[10]int64) bool {
	m, n := degreeBD(dst), degreeBD(q)
	if m+n > 3 {
		return false
	}
	l, r := dst, q
	if m > n {
		l, r = r, l
	}
	if m == 0 || n == 0 {
		factor := l[0]
		if factor == 0 {
			*dst = [10]int64{}
			return true
		}
		if factor == 1 {
			*dst = *r
			return true
		}
		bound := limitBD / factor
		if bound < 0 {
			bound = -bound
		}
		for i, v := range r {
			if v < -bound || v > bound {
				return false
			}
			dst[i] = factor * v
		}
		return true
	}
	a, b, c := l[0], l[1], l[2]
	// Three terms, each at most 3000*10^15, fit in an int64.
	if a >= -3000 && a <= 3000 && b >= -3000 && b <= 3000 && c >= -3000 && c <= 3000 {
		p := [10]int64{
			a * r[0], a*r[1] + b*r[0], a*r[2] + c*r[0],
			a*r[3] + b*r[1], a*r[4] + b*r[2] + c*r[1], a*r[5] + c*r[2],
			b * r[3], b*r[4] + c*r[3], b*r[5] + c*r[4], c * r[5],
		}
		for _, v := range p {
			if v < -limitBD || v > limitBD {
				return false
			}
		}
		*dst = p
		return true
	}
	var sums [10]wideBD
	// Multiplying monomial i by x and y gives positions j and j+1.
	for i, j := range [...]int{1, 3, 4, 6, 7, 8} {
		if v := r[i]; v != 0 {
			sums[i].addBD(a, v)
			sums[j].addBD(b, v)
			sums[j+1].addBD(c, v)
		}
	}
	for i, w := range sums {
		v := int64(w.lo)
		if w.hi != uint64(v>>63) || v < -limitBD || v > limitBD {
			return false
		}
		dst[i] = v
	}
	return true
}

type readerBD struct {
	tokens  []string
	params  map[string]int64
	at      int
	grid    bool
	a, b, d int64
}

type valueBD struct {
	c [10]int64
	// Syntactic dependency survives cancellation and multiplication by zero.
	rounded bool
}

func (s *readerBD) takeBD(token string) bool {
	if s.at < len(s.tokens) && s.tokens[s.at] == token {
		s.at++
		return true
	}
	return false
}

func (s *readerBD) numberBD(token string) (int64, bool) {
	if len(token) == 0 {
		return 0, false
	}
	if token[0] < '0' || token[0] > '9' {
		v, ok := s.params[token]
		return v, ok
	}
	// A 16-digit decimal fits int64 before checking the tighter bound.
	if len(token) > 16 || len(token) > 1 && token[0] == '0' {
		return 0, false
	}
	var v int64
	for i := 0; i < len(token); i++ {
		digit := token[i] - '0'
		if digit > 9 {
			return 0, false
		}
		v = v*10 + int64(digit)
	}
	return v, v <= limitBD
}

// Exponents and divisors may have redundant parentheses but must
// consist of a single token inside them.
func (s *readerBD) singleBD(power bool) (int64, bool) {
	start := s.at
	for s.takeBD("(") {
	}
	if s.at == len(s.tokens) {
		return 0, false
	}
	depth := s.at - start
	token := s.tokens[s.at]
	s.at++
	for ; depth > 0; depth-- {
		if !s.takeBD(")") {
			return 0, false
		}
	}
	if power {
		if token == "2" {
			return 2, true
		}
		return 3, token == "3"
	}
	v, ok := s.numberBD(token)
	return v, ok && v > 0
}

func (s *readerBD) floorBD(p *valueBD) bool {
	if s.grid || p.rounded || p.c[2] != 0 || degreeBD(&p.c) > 1 {
		return false
	}
	d, ok := s.singleBD(false)
	if !ok {
		return false
	}
	a, b := p.c[1], p.c[0]
	if s.d != 0 && (s.a != a || s.b != b || s.d != d) {
		return false
	}
	s.a, s.b, s.d = a, b, d
	p.c = [10]int64{2: 1}
	p.rounded = true
	return true
}

// Parse one signed power, then consume binary operators down to the
// requested precedence. The right operand gets a strictly higher
// minimum, leaving equal-precedence operators for the left-to-right loop.
func (s *readerBD) expressionBD(p *valueBD, minimum int) bool {
	neg := false
	for s.at < len(s.tokens) {
		token := s.tokens[s.at]
		if token == "-" {
			neg = !neg
		} else if token != "+" {
			break
		}
		s.at++
	}
	if s.at == len(s.tokens) {
		return false
	}
	atom := s.tokens[s.at]
	s.at++
	switch atom {
	case "(":
		if !s.expressionBD(p, 1) || !s.takeBD(")") {
			return false
		}
	case "x":
		p.c[1] = 1
	case "y":
		if !s.grid {
			return false
		}
		p.c[2] = 1
	default:
		v, ok := s.numberBD(atom)
		if !ok {
			return false
		}
		p.c[0] = v
	}
	if s.takeBD("**") {
		exponent, ok := s.singleBD(true)
		if !ok {
			return false
		}
		base := p.c
		if !multiplyBD(&p.c, &base) || exponent == 3 && !multiplyBD(&p.c, &base) {
			return false
		}
	}
	if neg {
		for i := range p.c {
			p.c[i] = -p.c[i]
		}
	}
	for s.at < len(s.tokens) {
		op := s.tokens[s.at]
		level := 1
		switch op {
		case ")":
			return true
		case "*", "//":
			level = 2
		case "+", "-":
		default:
			return false
		}
		if level < minimum {
			return true
		}
		s.at++
		if op == "//" {
			if !s.floorBD(p) {
				return false
			}
			continue
		}
		var rhs valueBD
		if !s.expressionBD(&rhs, level+1) {
			return false
		}
		p.rounded = p.rounded || rhs.rounded
		if op == "*" {
			if !multiplyBD(&p.c, &rhs.c) {
				return false
			}
			continue
		}
		sign := int64(1)
		if op == "-" {
			sign = -1
		}
		for i, v := range &rhs.c {
			z := p.c[i] + sign*v
			if z < -limitBD || z > limitBD {
				return false
			}
			p.c[i] = z
		}
	}
	return true
}

func polyBD(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	s := readerBD{tokens: tokens, params: params, grid: grid}
	var value valueBD
	if !s.expressionBD(&value, 1) || s.at != len(tokens) {
		return Poly{}, false
	}
	return Poly{C: value.c, A: s.a, B: s.b, D: s.d}, true
}
