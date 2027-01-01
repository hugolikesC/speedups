package main

import "math/bits"

const limitBO int64 = 1_000_000_000_000_000

// last is the largest nonzero index in graded order, or zero for
// constants. A cancellation can reduce it all the way back to zero.
type termsBO struct {
	c    [10]int64
	last int
}

func fitsBO(x int64) bool { return x >= -limitBO && x <= limitBO }

func (a *termsBO) scaleBO(k int64) bool {
	if k == 0 {
		*a = termsBO{}
		return true
	}
	if k == 1 {
		return true
	}
	if k == -1 {
		for i := 0; i <= a.last; i++ {
			a.c[i] = -a.c[i]
		}
		return true
	}
	bound := limitBO / k
	if bound < 0 {
		bound = -bound
	}
	for i := 0; i <= a.last; i++ {
		v := a.c[i]
		if v < -bound || v > bound {
			return false
		}
		a.c[i] = k * v
	}
	return true
}

// The leading monomials of two nonzero polynomials multiply without
// cancellation. Apart from scalar products, only a linear factor times
// a linear or quadratic factor can therefore have total degree <= 3.
func (a *termsBO) mulBO(b *termsBO) bool {
	if b.last == 0 {
		return a.scaleBO(b.c[0])
	}
	if a.last == 0 {
		k := a.c[0]
		if k == 0 {
			return true
		}
		*a = *b
		return a.scaleBO(k)
	}
	left, right := a, b
	if left.last < right.last {
		left, right = right, left
	}
	if left.last >= 6 || right.last >= 3 {
		return false
	}

	// At degree d, multiplying by x advances d+1 indices and y
	// advances d+2. The right operand has degree one.
	degree := [...]int{0, 1, 1, 2, 2, 2}
	var out termsBO
	out.last = left.last + right.last + degree[left.last]
	// A single x or y term only moves indices and scales coefficients.
	// No two terms land in the same slot, so check each one directly.
	if right.c[0] == 0 && (right.last == 1 || right.c[1] == 0) {
		for i := 0; i <= left.last; i++ {
			out.c[i+degree[i]+right.last] = left.c[i]
		}
		if !out.scaleBO(right.c[right.last]) {
			return false
		}
		*a = out
		return true
	}

	var high [10]uint64
	for i := 0; i <= left.last; i++ {
		x := left.c[i]
		if x == 0 {
			continue
		}
		for j := 0; j <= right.last; j++ {
			y := right.c[j]
			if y == 0 {
				continue
			}
			k := i
			if j != 0 {
				k += degree[i] + j
			}
			// Signed two-limb multiply-add. Each negative operand
			// contributes one spurious copy of the other in the high
			// limb of the unsigned product. All limb operations are
			// modulo 2^64. The exact sum is bounded by 3*10^30.
			h, l := bits.Mul64(uint64(x), uint64(y))
			h -= uint64(x>>63&y) + uint64(y>>63&x)
			l, carry := bits.Add64(uint64(out.c[k]), l, 0)
			out.c[k] = int64(l)
			high[k] += h + carry
		}
	}
	for i := 0; i <= out.last; i++ {
		v := out.c[i]
		if high[i] != uint64(v>>63) || !fitsBO(v) {
			return false
		}
	}
	*a = out
	return true
}

type readerBO struct {
	rest   []string
	params map[string]int64
	grid   bool
	result Poly
	floors int
}

func (p *readerBO) takeBO(op string) bool {
	if len(p.rest) == 0 || p.rest[0] != op {
		return false
	}
	p.rest = p.rest[1:]
	return true
}

func (p *readerBO) nextBO() string {
	if len(p.rest) == 0 {
		return ""
	}
	tok := p.rest[0]
	p.rest = p.rest[1:]
	return tok
}

func (p *readerBO) scalarBO(tok string) (int64, bool) {
	if len(tok) == 0 {
		return 0, false
	}
	if tok[0] < '0' || tok[0] > '9' {
		v, ok := p.params[tok]
		return v, ok && fitsBO(v)
	}
	// Even sixteen nines fit in int64 before the limit check.
	if len(tok) > 16 || len(tok) > 1 && tok[0] == '0' {
		return 0, false
	}
	var v int64
	for i := 0; i < len(tok); i++ {
		digit := tok[i] - '0'
		if digit > 9 {
			return 0, false
		}
		v = v*10 + int64(digit)
	}
	return v, v <= limitBO
}

// Exponents and divisors are single tokens with optional pairs of
// parentheses. Keep the spelling so a parameter cannot act as an exponent.
func (p *readerBO) singleBO() string {
	depth := 0
	for p.takeBO("(") {
		depth++
	}
	tok := p.nextBO()
	for ; depth > 0; depth-- {
		if !p.takeBO(")") {
			return ""
		}
	}
	return tok
}

// The destination starts at zero. Consume the signs before parsing
// the atom, then apply their parity after exponentiation.
func (p *readerBO) signedBO(a *termsBO) bool {
	tok := p.nextBO()
	negative := false
	for tok == "+" || tok == "-" {
		if tok == "-" {
			negative = !negative
		}
		tok = p.nextBO()
	}
	switch tok {
	case "x":
		a.c[1], a.last = 1, 1
	case "y":
		if !p.grid {
			return false
		}
		a.c[2], a.last = 1, 2
	case "(":
		if !p.sumBO(a) || !p.takeBO(")") {
			return false
		}
	default:
		v, ok := p.scalarBO(tok)
		if !ok {
			return false
		}
		a.c[0] = v
	}
	if p.takeBO("**") {
		power := p.singleBO()
		if power != "2" && power != "3" {
			return false
		}
		original := *a
		if !a.mulBO(&original) || power == "3" && !a.mulBO(&original) {
			return false
		}
	}
	return !negative || a.scaleBO(-1)
}

func (p *readerBO) productBO(a *termsBO) bool {
	// Snapshot the count before the left operand. A floor anywhere in
	// this product's prefix prevents using it as a new numerator, even
	// if multiplication by zero or cancellation erased all its terms.
	before := p.floors
	if !p.signedBO(a) {
		return false
	}
	for {
		if p.takeBO("*") {
			var b termsBO
			if !p.signedBO(&b) || !a.mulBO(&b) {
				return false
			}
		} else if p.takeBO("//") {
			if p.grid || p.floors != before || a.last > 1 {
				return false
			}
			d, ok := p.scalarBO(p.singleBO())
			if !ok || d <= 0 {
				return false
			}
			u, v := a.c[1], a.c[0]
			if p.floors == 0 {
				p.result.A, p.result.B, p.result.D = u, v, d
			} else if p.result.A != u || p.result.B != v || p.result.D != d {
				return false
			}
			p.floors++
			*a = termsBO{c: [10]int64{2: 1}, last: 2}
		} else {
			return true
		}
	}
}

func (p *readerBO) sumBO(a *termsBO) bool {
	if !p.productBO(a) {
		return false
	}
	for {
		sign := int64(1)
		if p.takeBO("-") {
			sign = -1
		} else if !p.takeBO("+") {
			return true
		}
		var b termsBO
		if !p.productBO(&b) {
			return false
		}
		for i := 0; i <= b.last; i++ {
			a.c[i] += sign * b.c[i] // magnitude at most 2*10^15
			if !fitsBO(a.c[i]) {
				return false
			}
		}
		a.last = max(a.last, b.last)
		for a.last > 0 && a.c[a.last] == 0 {
			a.last--
		}
	}
}

func polyBO(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	p := readerBO{rest: tokens, params: params, grid: grid}
	var value termsBO
	if len(tokens) > 320 || !p.sumBO(&value) || len(p.rest) != 0 {
		return Poly{}, false
	}
	p.result.C = value.c
	return p.result, true
}
