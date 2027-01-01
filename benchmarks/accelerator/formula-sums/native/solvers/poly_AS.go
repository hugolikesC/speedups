package main

import "math/bits"

const limitAS int64 = 1_000_000_000_000_000

// The mask has exactly the nonzero slots of c, in graded order.
// In particular a cancelled leading term cannot inflate a later degree.
type termsAS struct {
	c    [10]int64
	mask uint16
}

func (v *termsAS) addAS(q *termsAS, subtract bool) bool {
	v.mask |= q.mask
	for m := q.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		z := q.c[i]
		if subtract {
			z = -z
		}
		z += v.c[i] // at most twice the coefficient limit
		if z < -limitAS || z > limitAS {
			return false
		}
		v.c[i] = z
		if z == 0 {
			v.mask &^= 1 << i
		}
	}
	return true
}

// Only called with a nonzero scalar. Bound before multiplying.
func (v *termsAS) scaleAS(k int64) bool {
	if k == 1 {
		return true
	}
	bound := limitAS / max(k, -k)
	for m := v.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		a := v.c[i]
		if a < -bound || a > bound {
			return false
		}
		v.c[i] = a * k
	}
	return true
}

// Accumulate signed products in two's complement. Multiplying the
// unsigned representations adds one high word of the other operand
// for each negative input. Remove those words modulo 2^128.
// At most three contributions of size 10^30 reach a slot.
type wideAS struct{ hi, lo uint64 }

func (w *wideAS) accumulateAS(a, b int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(b))
	hi -= uint64((a >> 63) & b)
	hi -= uint64((b >> 63) & a)
	low, carry := bits.Add64(w.lo, lo, 0)
	w.lo = low
	w.hi += hi + carry
}

func (v *termsAS) multiplyAS(other *termsAS) bool {
	p, q := v, other
	if p.mask < q.mask {
		p, q = q, p
	}
	if q.mask == 0 {
		*v = termsAS{}
		return true
	}
	if q.mask == 1 {
		k := q.c[0]
		if v != p {
			*v = *p
		}
		return v.scaleAS(k)
	}
	// Leading homogeneous parts multiply to a nonzero polynomial.
	// Of two nonconstant factors at least one has to be affine, and
	// the other can be at most quadratic. The higher mask comes first.
	if p.mask >= 64 || q.mask >= 8 {
		return false
	}
	// For slots 1,x,y,x²,xy,y², the slot after multiplication by x
	// is listed here. Multiplication by y moves one position further.
	byX := [6]int{1, 3, 4, 6, 7, 8}
	var out termsAS
	if q.mask == 2 || q.mask == 4 {
		shift := int(q.mask >> 2)
		for m := p.mask; m != 0; m &= m - 1 {
			i := bits.TrailingZeros16(m)
			j := byX[i] + shift
			out.c[j] = p.c[i]
			out.mask |= 1 << j
		}
		if !out.scaleAS(q.c[1+shift]) {
			return false
		}
	} else {
		var sums [10]wideAS
		for m := p.mask; m != 0; m &= m - 1 {
			i := bits.TrailingZeros16(m)
			j, a := byX[i], p.c[i]
			sums[i].accumulateAS(a, q.c[0])
			sums[j].accumulateAS(a, q.c[1])
			sums[j+1].accumulateAS(a, q.c[2])
		}
		for i, w := range sums {
			a := int64(w.lo)
			if w.hi != uint64(a>>63) || a < -limitAS || a > limitAS {
				return false
			}
			if a != 0 {
				out.c[i] = a
				out.mask |= 1 << i
			}
		}
	}
	*v = out
	return true
}

type readerAS struct {
	tokens      []string
	params      map[string]int64
	grid        bool
	pos, floors int
	a, b, d     int64
}

func (r *readerAS) takeAS(s string) bool {
	if r.pos < len(r.tokens) && r.tokens[r.pos] == s {
		r.pos++
		return true
	}
	return false
}

func (r *readerAS) numberAS(s string) (int64, bool) {
	if len(s) == 0 {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := r.params[s]
		return v, ok && v >= -limitAS && v <= limitAS
	}
	// Sixteen decimal digits fit in int64, even before the limit test.
	if len(s) > 16 || len(s) > 1 && s[0] == '0' {
		return 0, false
	}
	var v int64
	for i := 0; i < len(s); i++ {
		digit := s[i] - '0'
		if digit > 9 {
			return 0, false
		}
		v = v*10 + int64(digit)
	}
	return v, v <= limitAS
}

// A restricted right operand must be just one token under any wrappers.
// Zero is an invalid result for both the divisor and the exponent.
func (r *readerAS) simpleAS(exponent bool) int64 {
	start := r.pos
	for r.takeAS("(") {
	}
	depth := r.pos - start
	if r.pos == len(r.tokens) {
		return 0
	}
	s := r.tokens[r.pos]
	r.pos++
	for ; depth > 0; depth-- {
		if !r.takeAS(")") {
			return 0
		}
	}
	if exponent && s != "2" && s != "3" {
		return 0
	}
	v, ok := r.numberAS(s)
	if !ok || v <= 0 {
		return 0
	}
	return v
}

// Each operand starts in a fresh zero value. Delay the signs until
// after exponentiation, and validate the square separately for a cube.
func (r *readerAS) powerAS(v *termsAS) bool {
	negative := false
	for r.pos < len(r.tokens) && (r.tokens[r.pos] == "+" || r.tokens[r.pos] == "-") {
		negative = negative != (r.tokens[r.pos] == "-")
		r.pos++
	}
	if r.pos == len(r.tokens) {
		return false
	}
	s := r.tokens[r.pos]
	r.pos++
	switch s {
	case "(":
		if !r.sumAS(v) || !r.takeAS(")") {
			return false
		}
	case "x":
		v.c[1], v.mask = 1, 2
	case "y":
		if !r.grid {
			return false
		}
		v.c[2], v.mask = 1, 4
	default:
		k, ok := r.numberAS(s)
		if !ok {
			return false
		}
		if k != 0 {
			v.c[0], v.mask = k, 1
		}
	}
	if r.takeAS("**") {
		e := r.simpleAS(true)
		if e == 0 {
			return false
		}
		base := *v
		if !v.multiplyAS(&base) || e == 3 && !v.multiplyAS(&base) {
			return false
		}
	}
	return !negative || v.scaleAS(-1)
}

func (r *readerAS) productAS(v *termsAS) bool {
	// Track floor occurrences independently of coefficients. A difference
	// from this entry count means the accumulated numerator contains a
	// floor, even if it vanished through cancellation or a zero factor.
	before := r.floors
	if !r.powerAS(v) {
		return false
	}
	for r.pos < len(r.tokens) {
		switch r.tokens[r.pos] {
		case "*":
			r.pos++
			var q termsAS
			if !r.powerAS(&q) || !v.multiplyAS(&q) {
				return false
			}
		case "//":
			if r.grid || r.floors != before || v.mask > 3 {
				return false
			}
			r.pos++
			d := r.simpleAS(false)
			if d == 0 {
				return false
			}
			a, b := v.c[1], v.c[0]
			if before != 0 && (a != r.a || b != r.b || d != r.d) {
				return false
			}
			r.a, r.b, r.d = a, b, d
			r.floors++
			*v = termsAS{c: [10]int64{2: 1}, mask: 4}
		default:
			return true
		}
	}
	return true
}

func (r *readerAS) sumAS(v *termsAS) bool {
	if !r.productAS(v) {
		return false
	}
	for r.pos < len(r.tokens) {
		s := r.tokens[r.pos]
		if s != "+" && s != "-" {
			break
		}
		r.pos++
		var q termsAS
		if !r.productAS(&q) || !v.addAS(&q, s == "-") {
			return false
		}
	}
	return true
}

func polyAS(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	r := readerAS{tokens: tokens, params: params, grid: grid}
	var v termsAS
	if !r.sumAS(&v) || r.pos != len(tokens) {
		return Poly{}, false
	}
	return Poly{C: v.c, A: r.a, B: r.b, D: r.d}, true
}
