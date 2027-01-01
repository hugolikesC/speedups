package main

import "math/bits"

const limitBY int64 = 1_000_000_000_000_000

// The zero polynomial also uses grade zero. For two nonzero inputs
// the top homogeneous parts have a nonzero product, so grades add.
func gradeBY(c *[10]int64) int {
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

func scaleBY(c *[10]int64, k int64) bool {
	switch k {
	case 0:
		*c = [10]int64{}
	case 1:
		return true
	case -1:
		for i := range c {
			c[i] = -c[i]
		}
	default:
		bound := limitBY / max(k, -k)
		for i, v := range c {
			if v < -bound || v > bound {
				return false
			}
			c[i] = v * k
		}
	}
	return true
}

// Each convolution coefficient sums at most three products of magnitude
// <= 10^30. Correct the unsigned product for both input signs, then add
// in two words. The high word stays well within signed 64 bits.
type wideBY struct {
	hi int64
	lo uint64
}

func (s *wideBY) addBY(a, b int64) {
	h, l := bits.Mul64(uint64(a), uint64(b))
	lo, carry := bits.Add64(s.lo, l, 0)
	s.lo = lo
	s.hi += int64(h) - (a >> 63 & b) - (b >> 63 & a) + int64(carry)
}

func multiplyBY(dst, other *[10]int64) bool {
	a, b := dst, other
	ga, gb := gradeBY(a), gradeBY(b)
	if ga+gb > 3 {
		return false
	}
	if gb == 0 {
		return scaleBY(dst, b[0])
	}
	if ga == 0 {
		k := a[0]
		*dst = *b
		return scaleBY(dst, k)
	}
	// One factor is linear and the other is at most quadratic.
	if ga == 2 {
		a, b = b, a
	}
	if a[0] == 0 {
		if a[2] == 0 {
			k := a[1]
			*dst = [10]int64{1: b[0], 3: b[1], 4: b[2], 6: b[3], 7: b[4], 8: b[5]}
			return scaleBY(dst, k)
		}
		if a[1] == 0 {
			k := a[2]
			*dst = [10]int64{2: b[0], 4: b[1], 5: b[2], 7: b[3], 8: b[4], 9: b[5]}
			return scaleBY(dst, k)
		}
	}
	var acc [10]wideBY
	// Multiplication by y puts a term one place after multiplication by x.
	for j, k := range [6]int{1, 3, 4, 6, 7, 8} {
		if t := b[j]; t != 0 {
			acc[j].addBY(a[0], t)
			acc[k].addBY(a[1], t)
			acc[k+1].addBY(a[2], t)
		}
	}
	// Only test the limit once all terms with the same powers have
	// combined. A valid high word must be the sign extension of v.
	for i, s := range acc {
		v := int64(s.lo)
		if s.hi != v>>63 || v < -limitBY || v > limitBY {
			return false
		}
		dst[i] = v
	}
	return true
}

type readerBY struct {
	tokens []string
	params map[string]int64
	grid   bool
	floors int
	out    Poly
}

func (r *readerBY) takeBY(token string) bool {
	if len(r.tokens) == 0 || r.tokens[0] != token {
		return false
	}
	r.tokens = r.tokens[1:]
	return true
}

func (r *readerBY) numberBY(t string) (int64, bool) {
	if len(t) == 0 {
		return 0, false
	}
	if t[0] < '0' || t[0] > '9' {
		v, ok := r.params[t]
		return v, ok && v >= -limitBY && v <= limitBY
	}
	// At most sixteen digits, including the exact upper endpoint.
	if len(t) > 16 || len(t) > 1 && t[0] == '0' {
		return 0, false
	}
	var v int64
	for i := 0; i < len(t); i++ {
		if t[i] < '0' || t[i] > '9' {
			return 0, false
		}
		v = 10*v + int64(t[i]-'0')
	}
	return v, v <= limitBY
}

// A divisor or exponent may have grouping parentheses but its token
// must stand alone. An expression evaluating to the same number fails.
func (r *readerBY) argumentBY(power bool) (int64, bool) {
	depth := 0
	for r.takeBY("(") {
		depth++
	}
	if len(r.tokens) == 0 {
		return 0, false
	}
	t := r.tokens[0]
	r.tokens = r.tokens[1:]
	for range depth {
		if !r.takeBY(")") {
			return 0, false
		}
	}
	if power {
		if t == "2" {
			return 2, true
		}
		return 3, t == "3"
	}
	v, ok := r.numberBY(t)
	return v, ok && v > 0
}

// Each factor starts with zeroed storage supplied by its caller.
func (r *readerBY) factorBY(c *[10]int64) bool {
	negative := false
	for len(r.tokens) > 0 {
		if r.tokens[0] == "-" {
			negative = !negative
		} else if r.tokens[0] != "+" {
			break
		}
		r.tokens = r.tokens[1:]
	}
	if len(r.tokens) == 0 {
		return false
	}
	t := r.tokens[0]
	r.tokens = r.tokens[1:]
	switch t {
	case "(":
		if !r.sumBY(c) || !r.takeBY(")") {
			return false
		}
	case "x":
		c[1] = 1
	case "y":
		if !r.grid {
			return false
		}
		c[2] = 1
	default:
		v, ok := r.numberBY(t)
		if !ok {
			return false
		}
		c[0] = v
	}
	if r.takeBY("**") {
		n, ok := r.argumentBY(true)
		if !ok {
			return false
		}
		original := *c
		if !multiplyBY(c, &original) || n == 3 && !multiplyBY(c, &original) {
			return false
		}
	}
	// The unary signs bind outside the power.
	return !negative || scaleBY(c, -1)
}

func (r *readerBY) productBY(c *[10]int64) bool {
	// A floor in this product's left operand changes the counter even if
	// its coefficient later cancels. Each product saves its own start.
	start := r.floors
	if !r.factorBY(c) {
		return false
	}
	for len(r.tokens) > 0 {
		switch r.tokens[0] {
		case "*":
			r.tokens = r.tokens[1:]
			var rhs [10]int64
			if !r.factorBY(&rhs) || !multiplyBY(c, &rhs) {
				return false
			}
		case "//":
			if r.grid || r.floors != start || c[2] != 0 || gradeBY(c) > 1 {
				return false
			}
			r.tokens = r.tokens[1:]
			d, ok := r.argumentBY(false)
			if !ok {
				return false
			}
			a, b := c[1], c[0]
			if r.floors != 0 && (a != r.out.A || b != r.out.B || d != r.out.D) {
				return false
			}
			r.out.A, r.out.B, r.out.D = a, b, d
			r.floors++
			*c = [10]int64{2: 1}
		default:
			return true
		}
	}
	return true
}

func (r *readerBY) sumBY(c *[10]int64) bool {
	if !r.productBY(c) {
		return false
	}
	for len(r.tokens) > 0 {
		op := r.tokens[0]
		if op != "+" && op != "-" {
			break
		}
		r.tokens = r.tokens[1:]
		var rhs [10]int64
		if !r.productBY(&rhs) {
			return false
		}
		sign := int64(1)
		if op == "-" {
			sign = -1
		}
		for i, v := range rhs {
			// The two checked inputs sum to at most 2*10^15 in magnitude.
			x := c[i] + sign*v
			if x < -limitBY || x > limitBY {
				return false
			}
			c[i] = x
		}
	}
	return true
}

// The reader advances a private slice header. Each precedence level
// folds into the left operand and stops at the next weaker operator.
func polyBY(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	r := readerBY{tokens: tokens, params: params, grid: grid}
	if len(tokens) > 320 || !r.sumBY(&r.out.C) || len(r.tokens) != 0 {
		return Poly{}, false
	}
	return r.out, true
}
