package main

import "math/bits"

const limitCO int64 = 1_000_000_000_000_000

// Each set bit names a nonzero term, in order of increasing degree.
type termsCO struct {
	c    [10]int64
	mask uint16
}

func (v *termsCO) addCO(w *termsCO, sign int64) bool {
	for m := w.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		x := v.c[i] + sign*w.c[i] // magnitude at most twice the limit
		if x < -limitCO || x > limitCO {
			return false
		}
		v.c[i] = x
		if x == 0 {
			v.mask &^= 1 << i
		} else {
			v.mask |= 1 << i
		}
	}
	return true
}

// Multiplication may alias both inputs for a square.
func (v *termsCO) mulCO(w *termsCO) bool {
	a, b := v, w
	if a.mask > b.mask {
		a, b = b, a
	}
	if a.mask == 0 {
		*v = termsCO{}
		return true
	}
	// Degrees add for nonzero polynomials over the integers. Unless
	// the smaller factor is constant, the two degrees must be at most
	// one and two. Each table row multiplies by 1, x or y.
	if a.mask >= 1<<3 || (a.mask > 1 && b.mask >= 1<<6) {
		return false
	}
	index := [3][10]uint8{{0, 1, 2, 3, 4, 5, 6, 7, 8, 9}, {1, 3, 4, 6, 7, 8}, {2, 4, 5, 7, 8, 9}}
	var z termsCO
	// A single monomial cannot produce collisions. Check one common
	// bound and scatter the scaled terms without a wide accumulator.
	if a.mask&(a.mask-1) == 0 {
		i := bits.TrailingZeros16(a.mask)
		k := a.c[i]
		if i == 0 && k == 1 {
			*v = *b
			return true
		}
		bound := limitCO
		if k > 1 || k < -1 {
			bound /= max(k, -k)
		}
		for m := b.mask; m != 0; m &= m - 1 {
			j := bits.TrailingZeros16(m)
			if b.c[j] < -bound || b.c[j] > bound {
				return false
			}
			pos := index[i][j]
			z.c[pos] = k * b.c[j]
			z.mask |= 1 << pos
		}
		*v = z
		return true
	}

	var high [10]uint64
	for ma := a.mask; ma != 0; ma &= ma - 1 {
		i := bits.TrailingZeros16(ma)
		x := a.c[i]
		for mb := b.mask; mb != 0; mb &= mb - 1 {
			j := bits.TrailingZeros16(mb)
			y := b.c[j]
			k := index[i][j]
			// Correct the unsigned high limb for sign extension.
			// At most three products per coefficient, each <= 10^30
			// in absolute value, fit comfortably in signed 128 bits.
			h, l := bits.Mul64(uint64(x), uint64(y))
			h -= uint64((x>>63)&y) + uint64((y>>63)&x)
			l, carry := bits.Add64(l, uint64(z.c[k]), 0)
			z.c[k] = int64(l)
			high[k] += h + carry
			z.mask |= 1 << k
		}
	}
	// Only the complete coefficient has to satisfy the node limit.
	for m := z.mask; m != 0; m &= m - 1 {
		k := bits.TrailingZeros16(m)
		x := z.c[k]
		if high[k] != uint64(x>>63) || x < -limitCO || x > limitCO {
			return false
		}
		if x == 0 {
			z.mask &^= 1 << k
		}
	}
	*v = z
	return true
}

type readerCO struct {
	tokens    []string
	params    map[string]int64
	grid      bool
	i, floors int
	a, b, d   int64
}

func (r *readerCO) peekCO() string {
	if r.i >= len(r.tokens) {
		return ""
	}
	return r.tokens[r.i]
}

func (r *readerCO) takeCO(s string) bool {
	if r.peekCO() != s {
		return false
	}
	r.i++
	return true
}

func (r *readerCO) scalarCO(s string) (int64, bool) {
	if s == "" {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		n, ok := r.params[s]
		return n, ok && n >= -limitCO && n <= limitCO
	}
	if len(s) > 16 || len(s) > 1 && s[0] == '0' {
		return 0, false
	}
	var n int64
	for i := 0; i < len(s); i++ {
		d := s[i] - '0'
		if d > 9 {
			return 0, false
		}
		n = 10*n + int64(d) // at most sixteen decimal digits
	}
	return n, n <= limitCO
}

// A divisor or exponent can be wrapped, but must be a single token
// inside the wrappers. Exponents cannot come from parameters.
func (r *readerCO) singleCO(power bool) (int64, bool) {
	depth := 0
	for r.takeCO("(") {
		depth++
	}
	s := r.peekCO()
	if power && s != "2" && s != "3" {
		return 0, false
	}
	n, ok := r.scalarCO(s)
	if !ok || n <= 0 {
		return 0, false
	}
	r.i++
	for ; depth > 0; depth-- {
		if !r.takeCO(")") {
			return 0, false
		}
	}
	return n, true
}

func (r *readerCO) powerCO(v *termsCO) bool {
	neg := false
	for r.takeCO("+") || r.takeCO("-") {
		if r.tokens[r.i-1] == "-" {
			neg = !neg
		}
	}
	s := r.peekCO()
	r.i++
	switch s {
	case "(":
		if !r.exprCO(v) || !r.takeCO(")") {
			return false
		}
	case "x":
		*v = termsCO{[10]int64{1: 1}, 2}
	case "y":
		if !r.grid {
			return false
		}
		*v = termsCO{[10]int64{2: 1}, 4}
	default:
		n, ok := r.scalarCO(s)
		if !ok {
			return false
		}
		*v = termsCO{c: [10]int64{n}}
		if n != 0 {
			v.mask = 1
		}
	}
	if r.takeCO("**") {
		e, ok := r.singleCO(true)
		if !ok {
			return false
		}
		base := *v
		if !v.mulCO(v) || e == 3 && !v.mulCO(&base) {
			return false
		}
	}
	if neg {
		for m := v.mask; m != 0; m &= m - 1 {
			i := bits.TrailingZeros16(m)
			v.c[i] = -v.c[i]
		}
	}
	return true
}

// The counter records syntactic floor uses, even after cancellation.
// Its entry value distinguishes earlier independent terms from any
// floor in the left operand of a new division.
func (r *readerCO) productCO(v *termsCO) bool {
	before := r.floors
	if !r.powerCO(v) {
		return false
	}
	for {
		switch r.peekCO() {
		case "*":
			r.i++
			var rhs termsCO
			if !r.powerCO(&rhs) || !v.mulCO(&rhs) {
				return false
			}
		case "//":
			if r.grid || r.floors != before || v.mask >= 4 {
				return false
			}
			r.i++
			d, ok := r.singleCO(false)
			a, b := v.c[1], v.c[0]
			if !ok || r.d != 0 && (a != r.a || b != r.b || d != r.d) {
				return false
			}
			r.a, r.b, r.d = a, b, d
			r.floors++
			*v = termsCO{[10]int64{2: 1}, 4}
		default:
			return true
		}
	}
}

func (r *readerCO) exprCO(v *termsCO) bool {
	if !r.productCO(v) {
		return false
	}
	for {
		op := r.peekCO()
		if op != "+" && op != "-" {
			return true
		}
		r.i++
		sign := int64(1)
		if op == "-" {
			sign = -1
		}
		var rhs termsCO
		if !r.productCO(&rhs) || !v.addCO(&rhs, sign) {
			return false
		}
	}
}

func polyCO(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	r := readerCO{tokens: tokens, params: params, grid: grid}
	var v termsCO
	if !r.exprCO(&v) || r.i != len(tokens) {
		return Poly{}, false
	}
	return Poly{C: v.c, A: r.a, B: r.b, D: r.d}, true
}
