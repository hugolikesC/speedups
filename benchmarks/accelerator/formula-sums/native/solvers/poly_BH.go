package main

import "math/bits"

const limitBH int64 = 1_000_000_000_000_000

type coeffBH [10]int64

func degreeBH(p *coeffBH) int {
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

func scaleBH(p *coeffBH, m int64, degree int) bool {
	if m == 1 {
		return true
	}
	if m == 0 {
		*p = coeffBH{}
		return true
	}
	bound := limitBH / max(m, -m)
	for i, v := range p[:(degree+1)*(degree+2)/2] {
		if v < -bound || v > bound {
			return false
		}
		p[i] = m * v
	}
	return true
}

// The nonconstant factors have degrees (1,1) or (1,2). This slow path
// preserves cancellation even when individual products exceed int64.
// Each output has at most three contributions of magnitude <= 10^30,
// well within a signed two-word accumulator.
func wideBH(dst, linear, other *coeffBH) bool {
	var low, high [10]uint64
	// Destination slots after multiplication by 1, x and y.
	index := [3][6]int{{0, 1, 2, 3, 4, 5}, {1, 3, 4, 6, 7, 8}, {2, 4, 5, 7, 8, 9}}
	for j, v := range linear[:3] {
		if v == 0 {
			continue
		}
		for i, w := range other[:6] {
			if w == 0 {
				continue
			}
			k := index[j][i]
			a, b := uint64(v), uint64(w)
			h, l := bits.Mul64(a, b)
			// Sign extension contributes only to the upper word.
			h -= uint64(v>>63) & b
			h -= uint64(w>>63) & a
			s, carry := bits.Add64(low[k], l, 0)
			low[k] = s
			high[k] += h + carry
		}
	}
	for i, l := range low {
		v := int64(l)
		if high[i] != uint64(v>>63) || v < -limitBH || v > limitBH {
			return false
		}
		dst[i] = v
	}
	return true
}

// The top homogeneous parts of nonzero polynomials have a nonzero
// product. Reject excessive degree before generating any coefficients.
func multiplyBH(dst, rhs *coeffBH) bool {
	a, b := degreeBH(dst), degreeBH(rhs)
	if a+b > 3 {
		return false
	}
	if b == 0 {
		return scaleBH(dst, rhs[0], a)
	}
	if a == 0 {
		m := dst[0]
		*dst = *rhs
		return scaleBH(dst, m, b)
	}
	p, q := dst, rhs
	if a == 2 {
		p, q = q, p
	}
	// Multiplication by a coordinate only relocates checked coefficients.
	if p[0] == 0 && p[1] == 1 && p[2] == 0 {
		*dst = coeffBH{1: q[0], 3: q[1], 4: q[2], 6: q[3], 7: q[4], 8: q[5]}
		return true
	}
	if p[0] == 0 && p[1] == 0 && p[2] == 1 {
		*dst = coeffBH{2: q[0], 4: q[1], 5: q[2], 7: q[3], 8: q[4], 9: q[5]}
		return true
	}
	var mask int64
	for _, v := range p[:3] {
		mask |= v ^ (v >> 63)
	}
	for _, v := range q[:6] {
		mask |= v ^ (v >> 63)
	}
	if mask >= 1<<30 {
		return wideBH(dst, p, q)
	}

	// Every factor now has magnitude <= 2^30. Three products fit.
	u, x, y := p[0], p[1], p[2]
	c := coeffBH{
		u * q[0],
		u*q[1] + x*q[0], u*q[2] + y*q[0],
		u*q[3] + x*q[1], u*q[4] + x*q[2] + y*q[1], u*q[5] + y*q[2],
		x * q[3], x*q[4] + y*q[3], x*q[5] + y*q[4], y * q[5],
	}
	for _, v := range c {
		if v < -limitBH || v > limitBH {
			return false
		}
	}
	*dst = c
	return true
}

// Only parentheses recurse. Flat operator chains and signs are loops.
// A syntactic floor count survives zero products and cancellation.
type readerBH struct {
	rest    []string
	params  map[string]int64
	grid    bool
	floors  int
	a, b, d int64
}

func (r *readerBH) takeBH(token string) bool {
	if len(r.rest) == 0 || r.rest[0] != token {
		return false
	}
	r.rest = r.rest[1:]
	return true
}

func (r *readerBH) numberBH(s string) (int64, bool) {
	if len(s) == 0 {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := r.params[s]
		return v, ok
	}
	if len(s) > 16 || (len(s) > 1 && s[0] == '0') {
		return 0, false
	}
	var v int64
	for i := 0; i < len(s); i++ {
		d := s[i] - '0'
		if d > 9 {
			return 0, false
		}
		v = v*10 + int64(d)
	}
	return v, v <= limitBH
}

// Exponents and divisors allow redundant parentheses around one token.
// Reading an expression here would also allow computed constants.
func (r *readerBH) singleBH() string {
	count := 0
	for r.takeBH("(") {
		count++
	}
	if len(r.rest) == 0 {
		return ""
	}
	s := r.rest[0]
	r.rest = r.rest[1:]
	for count > 0 {
		if !r.takeBH(")") {
			return ""
		}
		count--
	}
	return s
}

func (r *readerBH) powerBH(p *coeffBH) bool {
	neg := false
	for len(r.rest) > 0 && (r.rest[0] == "+" || r.rest[0] == "-") {
		neg = neg != (r.rest[0] == "-")
		r.rest = r.rest[1:]
	}
	if len(r.rest) == 0 {
		return false
	}
	s := r.rest[0]
	r.rest = r.rest[1:]
	switch s {
	case "(":
		if !r.sumBH(p) || !r.takeBH(")") {
			return false
		}
	case "x":
		p[1] = 1
	case "y":
		if !r.grid {
			return false
		}
		p[2] = 1
	default:
		v, ok := r.numberBH(s)
		if !ok {
			return false
		}
		p[0] = v
	}
	if r.takeBH("**") {
		e := r.singleBH()
		if e != "2" && e != "3" {
			return false
		}
		original := *p
		if !multiplyBH(p, &original) || (e == "3" && !multiplyBH(p, &original)) {
			return false
		}
	}
	if neg {
		for i, v := range p {
			p[i] = -v
		}
	}
	return true
}

func (r *readerBH) productBH(p *coeffBH) bool {
	start := r.floors
	if !r.powerBH(p) {
		return false
	}
	for len(r.rest) > 0 {
		switch r.rest[0] {
		case "*":
			r.rest = r.rest[1:]
			var q coeffBH
			if !r.powerBH(&q) || !multiplyBH(p, &q) {
				return false
			}
		case "//":
			if r.grid || start != r.floors || p[2] != 0 || degreeBH(p) > 1 {
				return false
			}
			r.rest = r.rest[1:]
			d, ok := r.numberBH(r.singleBH())
			if !ok || d <= 0 || (r.floors > 0 && (p[1] != r.a || p[0] != r.b || d != r.d)) {
				return false
			}
			r.a, r.b, r.d = p[1], p[0], d
			r.floors++
			*p = coeffBH{2: 1}
		default:
			return true
		}
	}
	return true
}

func (r *readerBH) sumBH(p *coeffBH) bool {
	if !r.productBH(p) {
		return false
	}
	for len(r.rest) > 0 && (r.rest[0] == "+" || r.rest[0] == "-") {
		sub := r.rest[0] == "-"
		r.rest = r.rest[1:]
		var q coeffBH
		if !r.productBH(&q) {
			return false
		}
		for i, v := range q {
			if sub {
				v = -v
			}
			v += p[i] // At most twice the coefficient limit.
			if v < -limitBH || v > limitBH {
				return false
			}
			p[i] = v
		}
	}
	return true
}

func polyBH(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	r := readerBH{rest: tokens, params: params, grid: grid}
	var p coeffBH
	if !r.sumBH(&p) || len(r.rest) != 0 {
		return Poly{}, false
	}
	return Poly{C: p, A: r.a, B: r.b, D: r.d}, true
}
