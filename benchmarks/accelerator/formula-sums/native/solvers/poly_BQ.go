package main

import "math/bits"

const limitBQ int64 = 1_000_000_000_000_000

// Consume tokens directly. Every arithmetic call overwrites its output
// on success. The floor counter is separate from the coefficients so
// that cancellation and multiplication by zero cannot hide a dependency.
type readerBQ struct {
	rest    []string
	params  map[string]int64
	grid    bool
	floors  int
	a, b, d int64
}

func (r *readerBQ) takeBQ(s string) bool {
	if len(r.rest) == 0 || r.rest[0] != s {
		return false
	}
	r.rest = r.rest[1:]
	return true
}

func (r *readerBQ) numberBQ(s string) (int64, bool) {
	if len(s) == 0 {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := r.params[s]
		return v, ok
	}
	// Even the largest 16-digit decimal fits in int64.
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
	return v, v <= limitBQ
}

// An exponent or divisor may have its own enclosing parentheses.
// Its contents must still be exactly one token.
func (r *readerBQ) singleBQ() string {
	depth := 0
	for r.takeBQ("(") {
		depth++
	}
	if len(r.rest) == 0 {
		return ""
	}
	s := r.rest[0]
	r.rest = r.rest[1:]
	for ; depth > 0; depth-- {
		if !r.takeBQ(")") {
			return ""
		}
	}
	return s
}

func degreeBQ(p *[10]int64) int {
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

// A scalar product has no like terms to combine. Check a single
// division bound before multiplying any potentially large operands.
func scaleBQ(p *[10]int64, k int64) bool {
	if k == 1 {
		return true
	}
	if k == 0 {
		*p = [10]int64{}
		return true
	}
	bound := limitBQ / k
	if bound < 0 {
		bound = -bound
	}
	for i, v := range p {
		if v < -bound || v > bound {
			return false
		}
		p[i] = v * k
	}
	return true
}

// Signed two-word accumulator. Even three products of 10^15-sized
// coefficients need fewer than 104 bits. The unsigned operations
// perform two's-complement arithmetic modulo 2^128.
type wideBQ struct{ hi, lo uint64 }

func (z *wideBQ) addBQ(a, b int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(b))
	// Correct the high word for sign extension of each multiplicand.
	hi -= uint64(a >> 63 & b)
	hi -= uint64(b >> 63 & a)
	var carry uint64
	z.lo, carry = bits.Add64(z.lo, lo, 0)
	z.hi += hi + carry
}

func multiplyBQ(p, q *[10]int64) bool {
	i, j := degreeBQ(p), degreeBQ(q)
	if j == 0 {
		return scaleBQ(p, q[0])
	}
	if i == 0 {
		s := p[0]
		*p = *q
		return scaleBQ(p, s)
	}
	// Leading homogeneous parts of nonzero integer polynomials
	// have nonzero product. One factor must now be linear.
	if i+j > 3 {
		return false
	}
	a, b := p, q
	if i == 2 {
		a, b = q, p
	}
	s, x, y := a[0], a[1], a[2]
	if s >= -3000 && s <= 3000 && x >= -3000 && x <= 3000 && y >= -3000 && y <= 3000 {
		// At most 3 * 3000 * 10^15 = 9*10^18, within int64.
		t, u, v, l, m, h := b[0], b[1], b[2], b[3], b[4], b[5]
		*p = [10]int64{s * t, s*u + x*t, s*v + y*t, s*l + x*u, s*m + x*v + y*u, s*h + y*v,
			x * l, x*m + y*l, x*h + y*m, y * h}
	} else {
		var sums [10]wideBQ
		for k, w := range b[:6] {
			if w == 0 {
				continue
			}
			next := k + [...]int{1, 2, 2, 3, 3, 3}[k]
			sums[k].addBQ(s, w)
			sums[next].addBQ(x, w)
			sums[next+1].addBQ(y, w)
		}
		for k, z := range sums {
			v := int64(z.lo)
			if z.hi != uint64(v>>63) {
				return false
			}
			p[k] = v
		}
	}
	for _, v := range p {
		if v < -limitBQ || v > limitBQ {
			return false
		}
	}
	return true
}

// Consume signs iteratively but apply them after the optional power.
func (r *readerBQ) signedBQ(out *[10]int64) bool {
	negative := false
	for len(r.rest) != 0 {
		word := r.rest[0]
		r.rest = r.rest[1:]
		switch word {
		case "+":
			continue
		case "-":
			negative = !negative
			continue
		case "x":
			*out = [10]int64{1: 1}
		case "y":
			if !r.grid {
				return false
			}
			*out = [10]int64{2: 1}
		case "(":
			if !r.expressionBQ(out) || !r.takeBQ(")") {
				return false
			}
		default:
			value, ok := r.numberBQ(word)
			if !ok {
				return false
			}
			*out = [10]int64{value}
		}
		if r.takeBQ("**") {
			switch r.singleBQ() {
			case "2":
				if !multiplyBQ(out, out) {
					return false
				}
			case "3":
				base := *out
				if !multiplyBQ(out, out) || !multiplyBQ(out, &base) {
					return false
				}
			default:
				return false
			}
		}
		if negative {
			for i, v := range out {
				out[i] = -v
			}
		}
		return true
	}
	return false
}

func (r *readerBQ) productBQ(out *[10]int64) bool {
	before := r.floors
	if !r.signedBQ(out) {
		return false
	}
	var rhs [10]int64
	for len(r.rest) > 0 {
		switch r.rest[0] {
		case "*":
			r.rest = r.rest[1:]
			if !r.signedBQ(&rhs) || !multiplyBQ(out, &rhs) {
				return false
			}
		case "//":
			if r.grid || r.floors != before || degreeBQ(out) > 1 {
				return false
			}
			r.rest = r.rest[1:]
			d, ok := r.numberBQ(r.singleBQ())
			if !ok || d < 1 {
				return false
			}
			a, b := out[1], out[0]
			if r.floors != 0 && (r.a != a || r.b != b || r.d != d) {
				return false
			}
			r.a, r.b, r.d = a, b, d
			r.floors++
			*out = [10]int64{2: 1}
		default:
			return true
		}
	}
	return true
}

func (r *readerBQ) expressionBQ(out *[10]int64) bool {
	if !r.productBQ(out) {
		return false
	}
	var rhs [10]int64
	for len(r.rest) > 0 {
		op := r.rest[0]
		if op != "+" && op != "-" {
			break
		}
		r.rest = r.rest[1:]
		if !r.productBQ(&rhs) {
			return false
		}
		for i, v := range rhs {
			if v == 0 {
				continue
			}
			if op == "-" {
				v = -v
			}
			value := out[i] + v
			if value < -limitBQ || value > limitBQ {
				return false
			}
			out[i] = value
		}
	}
	return true
}

func polyBQ(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	r := readerBQ{rest: tokens, params: params, grid: grid}
	var out Poly
	if !r.expressionBQ(&out.C) || len(r.rest) != 0 {
		return Poly{}, false
	}
	out.A, out.B, out.D = r.a, r.b, r.d
	return out, true
}
