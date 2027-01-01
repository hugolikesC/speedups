package main

import "math/bits"

const limitG int64 = 1000000000000000

// A nonzero D records a floor even if its y coefficients cancel.
type readerG struct {
	tokens []string
	params map[string]int64
	pos    int
	grid   bool
}

func polyG(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	r := readerG{tokens: tokens, params: params, grid: grid}
	var out Poly
	if len(tokens) > 320 || !r.exprG(&out) || r.pos != len(tokens) {
		return Poly{}, false
	}
	return out, true
}

func (r *readerG) takeG(want string) bool {
	if r.pos == len(r.tokens) || r.tokens[r.pos] != want {
		return false
	}
	r.pos++
	return true
}

func (r *readerG) numberG(s string) (int64, bool) {
	if len(s) == 0 {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := r.params[s]
		return v, ok && v >= -limitG && v <= limitG
	}
	// Sixteen decimal digits always fit in int64.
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
	return v, v <= limitG
}

// A divisor or exponent may have parentheses but cannot be an
// expression, even if an expression would reduce to the same number.
func (r *readerG) literalG(power bool) (int64, bool) {
	depth := 0
	for r.takeG("(") {
		depth++
	}
	if r.pos == len(r.tokens) {
		return 0, false
	}
	s := r.tokens[r.pos]
	r.pos++
	for ; depth > 0; depth-- {
		if !r.takeG(")") {
			return 0, false
		}
	}
	if power {
		if s == "2" || s == "3" {
			return int64(s[0] - '0'), true
		}
		return 0, false
	}
	v, ok := r.numberG(s)
	return v, ok && v > 0
}

func (r *readerG) factorG(p *Poly) bool {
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
	tok := r.tokens[r.pos]
	r.pos++
	*p = Poly{}
	switch tok {
	case "(":
		if !r.exprG(p) || !r.takeG(")") {
			return false
		}
	case "x":
		p.C[1] = 1
	case "y":
		if !r.grid {
			return false
		}
		p.C[2] = 1
	default:
		v, ok := r.numberG(tok)
		if !ok {
			return false
		}
		p.C[0] = v
	}
	if r.takeG("**") {
		exponent, ok := r.literalG(true)
		base := p.C
		if !ok || !multiplyG(&p.C, &base) || exponent == 3 && !multiplyG(&p.C, &base) {
			return false
		}
	}
	// A sign outside an atom acts after its power.
	if negative {
		for i, v := range &p.C {
			p.C[i] = -v
		}
	}
	return true
}

func mergeG(p, q *Poly) bool {
	if q.D != 0 && p.D == 0 {
		p.A, p.B, p.D = q.A, q.B, q.D
		return true
	}
	return q.D == 0 || p.A == q.A && p.B == q.B && p.D == q.D
}

func (r *readerG) productG(p *Poly) bool {
	if !r.factorG(p) {
		return false
	}
	var right Poly
	for r.pos < len(r.tokens) {
		switch r.tokens[r.pos] {
		case "*":
			r.pos++
			if !r.factorG(&right) || !mergeG(p, &right) || !multiplyG(&p.C, &right.C) {
				return false
			}
		case "//":
			// The entire product so far is the numerator. A canceled
			// earlier floor still rules out this division.
			if r.grid || p.D != 0 || degreeG(&p.C) > 1 {
				return false
			}
			r.pos++
			d, ok := r.literalG(false)
			if !ok {
				return false
			}
			*p = Poly{A: p.C[1], B: p.C[0], D: d, C: [10]int64{2: 1}}
		default:
			return true
		}
	}
	return true
}

func (r *readerG) exprG(p *Poly) bool {
	if !r.productG(p) {
		return false
	}
	var right Poly
	for r.pos < len(r.tokens) {
		op := r.tokens[r.pos]
		if op != "+" && op != "-" {
			break
		}
		r.pos++
		if !r.productG(&right) || !mergeG(p, &right) {
			return false
		}
		sign := int64(1)
		if op == "-" {
			sign = -1
		}
		for i, v := range &right.C {
			z := p.C[i] + sign*v // magnitude at most 2*limitG
			if z < -limitG || z > limitG {
				return false
			}
			p.C[i] = z
		}
	}
	return true
}

func degreeG(c *[10]int64) int {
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

// For nonzero polynomials the highest homogeneous parts have nonzero
// product. An admissible multiplication therefore scales by a constant
// or multiplies an affine polynomial by one of degree at most two.
func multiplyG(out, other *[10]int64) bool {
	l, r := out, other
	dl, dr := degreeG(l), degreeG(r)
	if dl+dr > 3 {
		return false
	}
	if dl > dr {
		l, r, dl, dr = r, l, dr, dl
	}
	if dl == 0 {
		s := l[0]
		if s == 0 {
			*out = [10]int64{}
			return true
		}
		bound := limitG / max(s, -s)
		n := [4]int{1, 3, 6, 10}[dr]
		for i, v := range r[:n] {
			if v < -bound || v > bound {
				return false
			}
			out[i] = s * v
		}
		return true
	}

	a, b, c := l[0], l[1], l[2]
	// Multiplication by x or y simply shifts existing coefficients.
	if a == 0 && b == 1 && c == 0 {
		*out = [10]int64{1: r[0], 3: r[1], 4: r[2], 6: r[3], 7: r[4], 8: r[5]}
		return true
	}
	if a == 0 && b == 0 && c == 1 {
		*out = [10]int64{2: r[0], 4: r[1], 5: r[2], 7: r[3], 8: r[4], 9: r[5]}
		return true
	}
	// At most three products contribute to one coefficient. This
	// branch fits 3*3000*10^15 in a signed machine word.
	if min(a, b, c) < -3000 || max(a, b, c) > 3000 {
		return wideG(out, l, r)
	}
	*out = [10]int64{
		a * r[0], a*r[1] + b*r[0], a*r[2] + c*r[0],
		a*r[3] + b*r[1], a*r[4] + b*r[2] + c*r[1], a*r[5] + c*r[2],
		b * r[3], b*r[4] + c*r[3], b*r[5] + c*r[4], c * r[5],
	}
	for _, v := range out {
		if v < -limitG || v > limitG {
			return false
		}
	}
	return true
}

// Accumulate exact signed products in two words. For a negative
// multiplicand its unsigned representation adds 2^64, so subtract
// the other word from the high half. A sum is bounded by 3*10^30.
// Check the sign extension and the coefficient limit only at the end.
func wideG(out, l, r *[10]int64) bool {
	rows := [3][6]int{{0, 1, 2, 3, 4, 5}, {1, 3, 4, 6, 7, 8}, {2, 4, 5, 7, 8, 9}}
	var high, low [10]uint64
	for i, x := range l[:3] {
		if x == 0 {
			continue
		}
		for j, y := range r[:6] {
			if y == 0 {
				continue
			}
			k := rows[i][j]
			h, v := bits.Mul64(uint64(x), uint64(y))
			if x < 0 {
				h -= uint64(y)
			}
			if y < 0 {
				h -= uint64(x)
			}
			var carry uint64
			low[k], carry = bits.Add64(low[k], v, 0)
			high[k], _ = bits.Add64(high[k], h, carry)
		}
	}
	for k, u := range low {
		v := int64(u)
		if high[k] != uint64(v>>63) || v < -limitG || v > limitG {
			return false
		}
		out[k] = v
	}
	return true
}
