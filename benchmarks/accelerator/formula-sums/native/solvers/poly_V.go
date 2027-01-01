package main

import "math/bits"

const limitV int64 = 1_000_000_000_000_000
const narrowV int64 = 1_000_000_000

// Bit i records a nonzero coefficient in the supplied triangular order.
// Wide is conservative after cancellation. It only changes which exact
// multiplication path is used, never the degree or the accepted range.
type termsV struct {
	c    [10]int64
	mask uint16
	wide bool
}

func (p *termsV) putV(i int, v int64) bool {
	if v < -limitV || v > limitV {
		return false
	}
	p.c[i] = v
	if v == 0 {
		p.mask &^= 1 << i
	} else {
		p.mask |= 1 << i
		if v < -narrowV || v > narrowV {
			p.wide = true
		}
	}
	return true
}

func (p *termsV) scaleV(v int64) bool {
	if v == 0 {
		*p = termsV{}
		return true
	}
	if v == 1 {
		return true
	}
	// All operands are in [-limitV,limitV], including negative factors.
	bound := limitV / max(v, -v)
	for m := p.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		a := p.c[i]
		if a < -bound || a > bound {
			return false
		}
		p.c[i] = a * v
		if p.c[i] < -narrowV || p.c[i] > narrowV {
			p.wide = true
		}
	}
	return true
}

func (p *termsV) timesV(q *termsV) bool {
	if q.mask <= 1 {
		return p.scaleV(q.c[0])
	}
	if p.mask <= 1 {
		v := p.c[0]
		*p = *q
		return p.scaleV(v)
	}
	// Degrees of nonzero polynomials add. With two nonconstant
	// factors at least one must be affine, the other at most quadratic.
	if p.mask|q.mask >= 64 || p.mask >= 8 && q.mask >= 8 {
		return false
	}
	left, right := p, q
	if p.mask >= 8 {
		left, right = q, p
	}
	var out termsV
	var high [10]uint64
	wide := left.wide || right.wide
	for m := left.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		a := left.c[i]
		for r := right.mask; r != 0; r &= r - 1 {
			j := bits.TrailingZeros16(r)
			b := right.c[j]
			k := j
			if i != 0 {
				// Multiplication by x or y goes to the next row.
				k += i + [6]int{0, 1, 1, 2, 2, 2}[j]
			}
			out.mask |= 1 << k
			if !wide {
				// At most three products, each at most 10^18.
				out.c[k] += a * b
				continue
			}
			// Sign-extend the two factors in a two-word product.
			// The full coefficient is bounded by 3*10^30, so 128
			// bits suffice even when individual terms later cancel.
			h, l := bits.Mul64(uint64(a), uint64(b))
			if a < 0 {
				h -= uint64(b)
			}
			if b < 0 {
				h -= uint64(a)
			}
			l, carry := bits.Add64(l, uint64(out.c[k]), 0)
			high[k] += h + carry
			out.c[k] = int64(l)
		}
	}
	for m := out.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		v := out.c[i]
		if wide && int64(high[i]) != v>>63 || !out.putV(i, v) {
			return false
		}
	}
	*p = out
	return true
}

type readerV struct {
	tokens      []string
	params      map[string]int64
	grid        bool
	pos, floors int
	a, b, d     int64
}

func (s *readerV) peekV() string {
	if s.pos >= len(s.tokens) {
		return ""
	}
	return s.tokens[s.pos]
}

func (s *readerV) numberV(t string) (int64, bool) {
	if t == "" {
		return 0, false
	}
	if t[0] < '0' || t[0] > '9' {
		v, ok := s.params[t]
		return v, ok && v >= -limitV && v <= limitV
	}
	// Sixteen digits fit in signed int64 before checking the limit.
	if len(t) > 16 || t[0] == '0' && len(t) > 1 {
		return 0, false
	}
	var v int64
	for i := 0; i < len(t); i++ {
		if t[i] < '0' || t[i] > '9' {
			return 0, false
		}
		v = v*10 + int64(t[i]-'0')
	}
	return v, v <= limitV
}

// A divisor or exponent may have nested parentheses but only one token
// inside. Parsing an expression here would incorrectly admit 1+1 or +2.
func (s *readerV) singleV() string {
	start := s.pos
	for s.peekV() == "(" {
		s.pos++
	}
	depth := s.pos - start
	t := s.peekV()
	s.pos++
	for ; depth > 0; depth-- {
		if s.peekV() != ")" {
			return ""
		}
		s.pos++
	}
	return t
}

// Levels 0, 1 and 2 consume a sum, a product or a signed power. The
// floor counter is independent of the coefficient mask so a canceled
// floor still excludes another floor around the same subexpression.
func (s *readerV) parseV(p *termsV, level int) bool {
	before := s.floors
	negative := false
	t := s.peekV()
	for t == "+" || t == "-" {
		if t == "-" {
			negative = !negative
		}
		s.pos++
		t = s.peekV()
	}
	s.pos++
	switch t {
	case "(":
		if !s.parseV(p, 0) || s.peekV() != ")" {
			return false
		}
		s.pos++
	case "x":
		p.c[1], p.mask = 1, 2
	case "y":
		if !s.grid {
			return false
		}
		p.c[2], p.mask = 1, 4
	default:
		v, ok := s.numberV(t)
		if !ok || !p.putV(0, v) {
			return false
		}
	}
	if s.peekV() == "**" {
		s.pos++
		switch s.singleV() {
		case "2":
			if !p.timesV(p) {
				return false
			}
		case "3":
			base := *p
			if !p.timesV(p) || !p.timesV(&base) {
				return false
			}
		default:
			return false
		}
	}
	if negative {
		for m := p.mask; m != 0; m &= m - 1 {
			i := bits.TrailingZeros16(m)
			p.c[i] = -p.c[i]
		}
	}
	if level == 2 {
		return true
	}
	for {
		op := s.peekV()
		switch op {
		case "//":
			if s.grid || before != s.floors || p.mask >= 4 {
				return false
			}
			s.pos++
			d, ok := s.numberV(s.singleV())
			if !ok || d <= 0 {
				return false
			}
			a, b := p.c[1], p.c[0]
			if s.d != 0 && (s.a != a || s.b != b || s.d != d) {
				return false
			}
			s.a, s.b, s.d = a, b, d
			s.floors++
			*p = termsV{c: [10]int64{2: 1}, mask: 4}
		case "*":
			s.pos++
			var q termsV
			if !s.parseV(&q, 2) || !p.timesV(&q) {
				return false
			}
		case "+", "-":
			if level != 0 {
				return true
			}
			s.pos++
			var q termsV
			if !s.parseV(&q, 1) {
				return false
			}
			for m := q.mask; m != 0; m &= m - 1 {
				i := bits.TrailingZeros16(m)
				v := q.c[i]
				if op == "-" {
					v = -v
				}
				if !p.putV(i, p.c[i]+v) {
					return false
				}
			}
		default:
			return true
		}
	}
}

func polyV(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	s := readerV{tokens: tokens, params: params, grid: grid}
	var p termsV
	if !s.parseV(&p, 0) || s.pos != len(tokens) {
		return Poly{}, false
	}
	return Poly{C: p.c, A: s.a, B: s.b, D: s.d}, true
}
