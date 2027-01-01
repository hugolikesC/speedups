package main

import "math/bits"

const limitBU int64 = 1_000_000_000_000_000

// Each bit names a nonzero coefficient. In graded order this also
// describes the degree after a cancellation. All storage is local.
type termsBU struct {
	c    [10]int64
	mask uint16
}

// The receiver can also be the right operand when squaring.
func (dst *termsBU) multiplyBU(rhs *termsBU) bool {
	a, b := dst, rhs
	if a.mask == 0 || b.mask == 0 {
		*dst = termsBU{}
		return true
	}
	// Degrees of nonzero factors add. The last set bit determines
	// the degree, since terms are ordered by degree then power of y.
	degree := [10]uint8{0, 1, 1, 2, 2, 2, 3, 3, 3, 3}
	if degree[bits.Len16(a.mask)-1]+degree[bits.Len16(b.mask)-1] > 3 {
		return false
	}
	// A term of degree d and y exponent j has index d*(d+1)/2+j.
	// Multiplying terms adds their indices plus the degree product.
	var out termsBU
	if b.mask&(b.mask-1) == 0 {
		a, b = b, a
	}
	if a.mask&(a.mask-1) == 0 {
		// A monomial never combines distinct terms. One division at
		// most gives the allowed magnitude for every other coefficient.
		i := bits.TrailingZeros16(a.mask)
		scale := a.c[i]
		allowed := limitBU
		if scale != 1 && scale != -1 {
			allowed /= scale
			if allowed < 0 {
				allowed = -allowed
			}
		}
		for m := b.mask; m != 0; m &= m - 1 {
			j := bits.TrailingZeros16(m)
			v := b.c[j]
			if v < -allowed || v > allowed {
				return false
			}
			k := i + j + int(degree[i]*degree[j])
			out.c[k] = scale * v
			out.mask |= 1 << k
		}
		*dst = out
		return true
	}
	var high [10]uint64
	for ma := a.mask; ma != 0; ma &= ma - 1 {
		i := bits.TrailingZeros16(ma)
		u := a.c[i]
		for mb := b.mask; mb != 0; mb &= mb - 1 {
			j := bits.TrailingZeros16(mb)
			v, k := b.c[j], i+j+int(degree[i]*degree[j])
			// Accumulate two's-complement words. Each negative input
			// gained 2^64 on conversion, so correct the high word.
			h, l := bits.Mul64(uint64(u), uint64(v))
			h -= uint64(u>>63) & uint64(v)
			h -= uint64(v>>63) & uint64(u)
			l, carry := bits.Add64(l, uint64(out.c[k]), 0)
			out.c[k] = int64(l)
			high[k] += h + carry
			out.mask |= 1 << k
		}
	}
	// One factor is affine, so each slot sums at most three products
	// of magnitude <=10^30. Their sum fits 102 magnitude bits.
	// Check the combined value, including the upper sign extension.
	for m := out.mask; m != 0; m &= m - 1 {
		k := bits.TrailingZeros16(m)
		v := out.c[k]
		if high[k] != uint64(v>>63) || v < -limitBU || v > limitBU {
			return false
		}
		if v == 0 {
			out.mask &^= 1 << k
		}
	}
	*dst = out
	return true
}

type readerBU struct {
	tokens  []string
	params  map[string]int64
	grid    bool
	floors  int
	a, b, d int64
}

func (p *readerBU) takeBU(want string) bool {
	if len(p.tokens) == 0 || p.tokens[0] != want {
		return false
	}
	p.tokens = p.tokens[1:]
	return true
}

func (p *readerBU) nextBU() string {
	if len(p.tokens) == 0 {
		return ""
	}
	s := p.tokens[0]
	p.tokens = p.tokens[1:]
	return s
}

// Exponents and divisors permit parentheses around just one token.
func (p *readerBU) singleBU() string {
	depth := 0
	for p.takeBU("(") {
		depth++
	}
	s := p.nextBU()
	for ; depth > 0; depth-- {
		if !p.takeBU(")") {
			return ""
		}
	}
	return s
}

func (p *readerBU) numberBU(s string) (int64, bool) {
	if len(s) == 0 {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := p.params[s]
		return v, ok && v >= -limitBU && v <= limitBU
	}
	// Even the largest 16-digit decimal fits int64.
	if len(s) > 16 || len(s) > 1 && s[0] == '0' {
		return 0, false
	}
	var v int64
	for i := 0; i < len(s); i++ {
		d := s[i] - '0'
		if d > 9 {
			return 0, false
		}
		v = 10*v + int64(d)
	}
	return v, v <= limitBU
}

// Parse into a fresh operand. Apply the sign after exponentiation
// and check the intermediate square even for a cube.
func (p *readerBU) factorBU(out *termsBU) bool {
	s := p.nextBU()
	negative := false
	for s == "-" || s == "+" {
		negative = negative != (s == "-")
		s = p.nextBU()
	}
	switch s {
	case "x":
		out.c[1], out.mask = 1, 2
	case "y":
		if !p.grid {
			return false
		}
		out.c[2], out.mask = 1, 4
	case "(":
		if !p.sumBU(out) || !p.takeBU(")") {
			return false
		}
	default:
		v, ok := p.numberBU(s)
		if !ok {
			return false
		}
		if v != 0 {
			out.c[0], out.mask = v, 1
		}
	}
	if p.takeBU("**") {
		e := p.singleBU()
		if e != "2" && e != "3" {
			return false
		}
		if e == "2" {
			if !out.multiplyBU(out) {
				return false
			}
		} else {
			base := *out
			if !out.multiplyBU(out) || !out.multiplyBU(&base) {
				return false
			}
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

func (p *readerBU) productBU(out *termsBU) bool {
	// A floor remains a dependency after its coefficient cancels.
	// Snapshot the occurrence count before the first factor. Any new
	// occurrence belongs to the numerator of a later // in this product.
	before := p.floors
	if !p.factorBU(out) {
		return false
	}
	// Keep one scratch operand per call frame, outside the loop.
	var rhs termsBU
	for {
		if p.takeBU("*") {
			rhs = termsBU{}
			if !p.factorBU(&rhs) || !out.multiplyBU(&rhs) {
				return false
			}
		} else if p.takeBU("//") {
			if p.grid || p.floors != before || out.mask >= 4 {
				return false
			}
			d, ok := p.numberBU(p.singleBU())
			if !ok || d <= 0 {
				return false
			}
			a, b := out.c[1], out.c[0]
			if p.floors != 0 && (p.a != a || p.b != b || p.d != d) {
				return false
			}
			p.a, p.b, p.d = a, b, d
			p.floors++
			*out = termsBU{c: [10]int64{2: 1}, mask: 4}
		} else {
			return true
		}
	}
}

func (p *readerBU) sumBU(out *termsBU) bool {
	if !p.productBU(out) {
		return false
	}
	var rhs termsBU
	for {
		sign := int64(1)
		if p.takeBU("-") {
			sign = -1
		} else if !p.takeBU("+") {
			return true
		}
		rhs = termsBU{}
		if !p.productBU(&rhs) {
			return false
		}
		out.mask |= rhs.mask
		for m := rhs.mask; m != 0; m &= m - 1 {
			i := bits.TrailingZeros16(m)
			v := out.c[i] + sign*rhs.c[i]
			if v < -limitBU || v > limitBU {
				return false
			}
			out.c[i] = v
			if v == 0 {
				out.mask &^= 1 << i
			}
		}
	}
}

// Read a single fragment in one pass. Only parentheses add recursion
// depth. Fixed coefficient arrays and scratch operands stay local.
func polyBU(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	p := readerBU{tokens: tokens, params: params, grid: grid}
	var v termsBU
	if !p.sumBU(&v) || len(p.tokens) != 0 {
		return Poly{}, false
	}
	return Poly{C: v.c, A: p.a, B: p.b, D: p.d}, true
}
