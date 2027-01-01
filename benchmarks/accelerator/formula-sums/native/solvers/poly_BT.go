package main

import "math/bits"

const limitBT int64 = 1_000_000_000_000_000

// One bit per nonzero coefficient. The highest set bit determines
// degree, so addition and cancellation require no degree scan.
type termsBT struct {
	c    [10]int64
	mask uint16
}

func (a *termsBT) putBT(i int, v int64) bool {
	if v < -limitBT || v > limitBT {
		return false
	}
	a.c[i] = v
	if v == 0 {
		a.mask &^= 1 << i
	} else {
		a.mask |= 1 << i
	}
	return true
}

// The second factor is either constant or affine. For an x or y
// multiplier, move the first monomial down one degree row.
func indexBT(i, j int) int {
	if j == 0 {
		return i
	}
	return [6]int{0, 2, 3, 5, 6, 7}[i] + j
}

// Replace dst by dst*rhs. The pointers may be equal for squaring.
func multiplyBT(dst, rhs *termsBT) bool {
	a, b := dst, rhs
	if a.mask < b.mask {
		a, b = b, a
	}
	if b.mask == 0 {
		*dst = termsBT{}
		return true
	}
	// Nonzero polynomials have additive degrees over the integers.
	// Thus two quadratics, or a cubic times any nonconstant, fail.
	if b.mask >= 8 || a.mask >= 64 && b.mask >= 2 {
		return false
	}
	var z termsBT
	if b.mask&(b.mask-1) == 0 {
		// A monomial has no collisions. Factors up to 9000 keep
		// products at or below 9*10^18. Larger ones need a prior check.
		j := bits.TrailingZeros16(b.mask)
		k := b.c[j]
		if j == 0 && k == 1 {
			*dst = *a
			return true
		}
		bound := limitBT
		if k > 9000 || k < -9000 {
			bound /= max(k, -k)
		}
		for m := a.mask; m != 0; m &= m - 1 {
			i := bits.TrailingZeros16(m)
			v := a.c[i]
			if v < -bound || v > bound || !z.putBT(indexBT(i, j), v*k) {
				return false
			}
		}
		*dst = z
		return true
	}

	// With at most three terms, a small affine factor bounds every
	// partial sum by 9*10^18. Otherwise use signed 128-bit arithmetic
	// for the full convolution, including cancellations up to 3*10^30.
	small := max(b.c[0], -b.c[0], b.c[1], -b.c[1], b.c[2], -b.c[2]) <= 3000
	var high [10]uint64
	for m := a.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		u := a.c[i]
		for s := b.mask; s != 0; s &= s - 1 {
			j := bits.TrailingZeros16(s)
			v := b.c[j]
			h := indexBT(i, j)
			z.mask |= 1 << h
			if small {
				z.c[h] += u * v
				continue
			}
			// Correct the high word of unsigned multiplication for each sign.
			hi, lo := bits.Mul64(uint64(u), uint64(v))
			hi -= uint64(u>>63) & uint64(v)
			hi -= uint64(v>>63) & uint64(u)
			lo, carry := bits.Add64(lo, uint64(z.c[h]), 0)
			high[h] += hi + carry
			z.c[h] = int64(lo)
		}
	}
	for m := z.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		v := z.c[i]
		if (!small && high[i] != uint64(v>>63)) || !z.putBT(i, v) {
			return false
		}
	}
	*dst = z
	return true
}

type readerBT struct {
	rest   []string
	params map[string]int64
	grid   bool
	floors int
	result Poly
}

func (p *readerBT) eatBT(op string) bool {
	if len(p.rest) == 0 || p.rest[0] != op {
		return false
	}
	p.rest = p.rest[1:]
	return true
}

func (p *readerBT) nextBT() string {
	if len(p.rest) == 0 {
		return ""
	}
	s := p.rest[0]
	p.rest = p.rest[1:]
	return s
}

// An exponent or divisor permits parentheses around one token only.
func (p *readerBT) singleBT() string {
	depth := 0
	for p.eatBT("(") {
		depth++
	}
	t := p.nextBT()
	for ; depth > 0; depth-- {
		if !p.eatBT(")") {
			return ""
		}
	}
	return t
}

func (p *readerBT) numberBT(t string) (int64, bool) {
	if len(t) == 0 {
		return 0, false
	}
	if t[0] < '0' || t[0] > '9' {
		n, ok := p.params[t]
		return n, ok && n >= -limitBT && n <= limitBT
	}
	// At most 16 digits, so even a rejected numeral fits in int64.
	if len(t) > 16 || len(t) > 1 && t[0] == '0' {
		return 0, false
	}
	var n int64
	for i := 0; i < len(t); i++ {
		if t[i] < '0' || t[i] > '9' {
			return 0, false
		}
		n = 10*n + int64(t[i]-'0')
	}
	return n, n <= limitBT
}

func (p *readerBT) signedBT(out *termsBT) bool {
	negative := false
	for len(p.rest) > 0 && (p.rest[0] == "+" || p.rest[0] == "-") {
		if p.nextBT() == "-" {
			negative = !negative
		}
	}
	switch token := p.nextBT(); token {
	case "(":
		if !p.sumBT(out) || !p.eatBT(")") {
			return false
		}
	case "x":
		*out = termsBT{c: [10]int64{1: 1}, mask: 2}
	case "y":
		if !p.grid {
			return false
		}
		*out = termsBT{c: [10]int64{2: 1}, mask: 4}
	default:
		n, ok := p.numberBT(token)
		if !ok {
			return false
		}
		*out = termsBT{}
		if n != 0 {
			out.c[0], out.mask = n, 1
		}
	}
	// Power binds more tightly than unary signs. Squaring is a
	// separate checked operation even for an exponent of three.
	if p.eatBT("**") {
		exponent := p.singleBT()
		if exponent != "2" && exponent != "3" {
			return false
		}
		original := *out
		if !multiplyBT(out, out) || exponent == "3" && !multiplyBT(out, &original) {
			return false
		}
	}
	if negative {
		for m := out.mask; m != 0; m &= m - 1 {
			i := bits.TrailingZeros16(m)
			out.c[i] = -out.c[i]
		}
	}
	return true
}

func (p *readerBT) productBT(out *termsBT) bool {
	// Count all occurrences, including repeated triples. A change since
	// entry means this product contains a floor even if its terms
	// vanished. A separate product may still use the same triple.
	before := p.floors
	if !p.signedBT(out) {
		return false
	}
	for len(p.rest) > 0 {
		switch p.rest[0] {
		case "*":
			p.rest = p.rest[1:]
			var right termsBT
			if !p.signedBT(&right) || !multiplyBT(out, &right) {
				return false
			}
		case "//":
			// Only the constant and x terms can be present in the numerator.
			if p.grid || before != p.floors || out.mask > 3 {
				return false
			}
			p.rest = p.rest[1:]
			d, ok := p.numberBT(p.singleBT())
			if !ok || d <= 0 {
				return false
			}
			a, b := out.c[1], out.c[0]
			if p.floors != 0 && (a != p.result.A || b != p.result.B || d != p.result.D) {
				return false
			}
			p.result.A, p.result.B, p.result.D = a, b, d
			p.floors++
			*out = termsBT{c: [10]int64{2: 1}, mask: 4}
		default:
			return true
		}
	}
	return true
}

func (p *readerBT) sumBT(out *termsBT) bool {
	if !p.productBT(out) {
		return false
	}
	for len(p.rest) > 0 && (p.rest[0] == "+" || p.rest[0] == "-") {
		minus := p.nextBT() == "-"
		var right termsBT
		if !p.productBT(&right) {
			return false
		}
		for m := right.mask; m != 0; m &= m - 1 {
			i := bits.TrailingZeros16(m)
			v := right.c[i]
			if minus {
				v = -v
			}
			// Both operands are at most 10^15 in magnitude.
			if !out.putBT(i, out.c[i]+v) {
				return false
			}
		}
	}
	return true
}

// polyBT reduces each operation as it is parsed, checking limits before
// the enclosing expression can cancel or discard that result.
func polyBT(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	p := readerBT{rest: tokens, params: params, grid: grid}
	var v termsBT
	if !p.sumBT(&v) || len(p.rest) != 0 {
		return Poly{}, false
	}
	p.result.C = v.c
	return p.result, true
}
