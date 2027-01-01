// First-pass selection from formula-sums/native/solvers/poly_AA.go.
package formula

const limitAA int64 = 1_000_000_000_000_000

// top is the last nonzero slot in graded order, or zero for a constant.
// All higher slots are zero, including after cancellation.
type termsAA struct {
	c   [10]int64
	top int
}

type readerAA struct {
	tokens      []string
	params      map[string]int64
	grid        bool
	pos, floors int
	a, b, d     int64
}

func parseArithmetic(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	r := readerAA{tokens: tokens, params: params, grid: grid}
	var v termsAA
	if !r.sumAA(&v) || r.pos != len(tokens) {
		return Poly{}, false
	}
	return Poly{C: v.c, A: r.a, B: r.b, D: r.d}, true
}

func (r *readerAA) eatAA(s string) bool {
	if r.pos < len(r.tokens) && r.tokens[r.pos] == s {
		r.pos++
		return true
	}
	return false
}

// Divisors and exponents permit redundant parentheses around a single token.
func (r *readerAA) singleAA() string {
	start := r.pos
	for r.eatAA("(") {
	}
	count := r.pos - start
	if r.pos+count >= len(r.tokens) {
		return ""
	}
	s := r.tokens[r.pos]
	r.pos++
	for ; count > 0; count-- {
		if !r.eatAA(")") {
			return ""
		}
	}
	return s
}

func (r *readerAA) valueAA(s string) (int64, bool) {
	if s == "" {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := r.params[s]
		return v, ok && v >= -limitAA && v <= limitAA
	}
	// Up to sixteen decimal digits fit in int64 before the limit check.
	if len(s) > 16 || (len(s) > 1 && s[0] == '0') {
		return 0, false
	}
	v := int64(s[0] - '0')
	for i := 1; i < len(s); i++ {
		d := s[i] - '0'
		if d > 9 {
			return 0, false
		}
		v = 10*v + int64(d)
	}
	return v, v <= limitAA
}

func (r *readerAA) sumAA(v *termsAA) bool {
	if !r.productAA(v) {
		return false
	}
	var rhs termsAA
	for r.pos < len(r.tokens) {
		op := r.tokens[r.pos]
		if op != "+" && op != "-" {
			break
		}
		r.pos++
		if !r.productAA(&rhs) {
			return false
		}
		for i := 0; i <= rhs.top; i++ {
			a := rhs.c[i]
			if op == "-" {
				a = -a
			}
			a += v.c[i]
			if a < -limitAA || a > limitAA {
				return false
			}
			v.c[i] = a
		}
		v.top = max(v.top, rhs.top)
		for v.top > 0 && v.c[v.top] == 0 {
			v.top--
		}
	}
	return true
}

func (r *readerAA) productAA(v *termsAA) bool {
	// A floor encountered since entering this product is inside its left
	// operand, even if its contribution to every coefficient vanished.
	before := r.floors
	if !r.powerAA(v) {
		return false
	}
	var rhs termsAA
	for r.pos < len(r.tokens) {
		switch r.tokens[r.pos] {
		case "*":
			r.pos++
			if !r.powerAA(&rhs) || !v.multiplyAA(&rhs) {
				return false
			}
		case "//":
			if r.grid || before != r.floors || v.top > 1 {
				return false
			}
			r.pos++
			d, ok := r.valueAA(r.singleAA())
			if !ok || d <= 0 {
				return false
			}
			a, b := v.c[1], v.c[0]
			if r.d != 0 && (a != r.a || b != r.b || d != r.d) {
				return false
			}
			r.a, r.b, r.d = a, b, d
			r.floors++
			*v = termsAA{c: [10]int64{2: 1}, top: 2}
		default:
			return true
		}
	}
	return true
}

func (r *readerAA) powerAA(v *termsAA) bool {
	negative := false
	for r.pos < len(r.tokens) {
		s := r.tokens[r.pos]
		if s != "+" && s != "-" {
			break
		}
		if s == "-" {
			negative = !negative
		}
		r.pos++
	}
	if r.pos == len(r.tokens) {
		return false
	}
	s := r.tokens[r.pos]
	r.pos++
	switch s {
	case "(":
		if !r.sumAA(v) || !r.eatAA(")") {
			return false
		}
	case "x":
		*v = termsAA{c: [10]int64{1: 1}, top: 1}
	case "y":
		if !r.grid {
			return false
		}
		*v = termsAA{c: [10]int64{2: 1}, top: 2}
	default:
		a, ok := r.valueAA(s)
		if !ok {
			return false
		}
		*v = termsAA{c: [10]int64{a}}
	}
	if r.eatAA("**") {
		switch r.singleAA() {
		case "2":
			if !v.multiplyAA(v) {
				return false
			}
		case "3":
			base := *v
			if !v.multiplyAA(v) || !v.multiplyAA(&base) {
				return false
			}
		default:
			return false
		}
	}
	if negative {
		for i := 0; i <= v.top; i++ {
			v.c[i] = -v.c[i]
		}
	}
	return true
}

func absAA(x int64) int64 {
	if x < 0 {
		return -x
	}
	return x
}

func (v *termsAA) multiplyAA(w *termsAA) bool {
	a, b := v, w
	if a.top > b.top {
		a, b = b, a
	}
	if a.top == 0 {
		k := a.c[0]
		if k == 0 {
			*v = termsAA{}
			return true
		}
		if k == 1 {
			if v != b {
				*v = *b
			}
			return true
		}
		v.top = b.top
		if absAA(k) <= 8192 {
			// Even the maximum input times 8192 still fits int64.
			for i := 0; i <= v.top; i++ {
				v.c[i] = b.c[i] * k
				if absAA(v.c[i]) > limitAA {
					return false
				}
			}
		} else {
			bound := limitAA / absAA(k)
			for i := 0; i <= v.top; i++ {
				if absAA(b.c[i]) > bound {
					return false
				}
				v.c[i] = b.c[i] * k
			}
		}
		return true
	}

	// Nonzero leading terms multiply. To fit degree three the smaller
	// factor must be affine and the other at most quadratic.
	if a.top > 2 || b.top > 5 {
		return false
	}
	u, x, y := a.c[0], a.c[1], a.c[2]
	q := &b.c
	m := max(absAA(u), absAA(x), absAA(y))
	if m > 2048 {
		// Homogenize both factors to degrees one and two using a third
		// variable. Let i index a coefficient of magnitude m. If every
		// result coefficient fits L, the iii term gives m|q_ii| <= L.
		// Then iij gives m|q_ij| <= 2L. Finally ijk gives m|q_jk| <= 5L,
		// including j=k. Any larger operand entry proves overflow even
		// allowing cancellation. Otherwise each product fits 5L.
		bound := 5 * limitAA / m
		for i := 0; i <= b.top; i++ {
			if absAA(q[i]) > bound {
				return false
			}
		}
	}

	// For smaller m even three products fit (3*2048*10^15 < 2^63).
	// Descending writes allow the destination to be either or both inputs.
	// The index of x^(k-j)y^j is k*(k+1)/2 + j, so multiplying by
	// an affine term adds k to the sum of the two leading indices.
	top := a.top + b.top + 1
	if b.top >= 3 {
		top++
		v.c[9] = y * q[5]
		v.c[8] = x*q[5] + y*q[4]
		v.c[7] = x*q[4] + y*q[3]
		v.c[6] = x * q[3]
	}
	v.c[5] = u*q[5] + y*q[2]
	v.c[4] = u*q[4] + x*q[2] + y*q[1]
	v.c[3] = u*q[3] + x*q[1]
	v.c[2] = u*q[2] + y*q[0]
	v.c[1] = u*q[1] + x*q[0]
	v.c[0] = u * q[0]
	v.top = top
	for i := 0; i <= top; i++ {
		if absAA(v.c[i]) > limitAA {
			return false
		}
	}
	return true
}
