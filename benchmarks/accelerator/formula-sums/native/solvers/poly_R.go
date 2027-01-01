package main

import "math/bits"

const maxCoeffR int64 = 1_000_000_000_000_000

// The ten monomials are in degree order. Their support fits in a
// ten-bit mask, so addition and multiplication can skip every zero.
type valueR struct {
	c    [10]int64
	mask uint16
}

func absR(a int64) int64 {
	if a < 0 {
		return -a
	}
	return a
}

func (p *valueR) addR(q *valueR, subtract bool) bool {
	for m := q.mask; m != 0; m &= m - 1 {
		k := bits.TrailingZeros16(m)
		v := q.c[k]
		if subtract {
			v = -v
		}
		v += p.c[k] // at most 2*maxCoeffR in magnitude
		if absR(v) > maxCoeffR {
			return false
		}
		p.c[k] = v
		if v == 0 {
			p.mask &^= 1 << k
		} else {
			p.mask |= 1 << k
		}
	}
	return true
}

func (p *valueR) mulR(q *valueR) bool {
	if p.mask == 0 || q.mask == 0 {
		*p = valueR{}
		return true
	}
	a, b := p, q
	if a.mask > b.mask {
		a, b = b, a
	}
	// The leading homogeneous parts of two nonzero polynomials have
	// nonzero product. Degrees therefore add, even for signed inputs.
	if a.mask >= 1<<3 || (a.mask != 1 && b.mask >= 1<<6) {
		return false
	}

	// The smaller operand is constant or affine. Each row maps the
	// other operand's slots through multiplication by 1, x or y.
	slots := [3][10]uint8{{0, 1, 2, 3, 4, 5, 6, 7, 8, 9}, {1, 3, 4, 6, 7, 8}, {2, 4, 5, 7, 8, 9}}
	var out valueR
	if a.mask&(a.mask-1) == 0 {
		// A single monomial cannot cause like terms to collide.
		i := bits.TrailingZeros16(a.mask)
		v := a.c[i]
		limit := maxCoeffR
		if scale := absR(v); scale > 1 {
			limit /= scale
		}
		for m := b.mask; m != 0; m &= m - 1 {
			j := bits.TrailingZeros16(m)
			if absR(b.c[j]) > limit {
				return false
			}
			k := slots[i][j]
			out.c[k] = v * b.c[j]
			out.mask |= 1 << k
		}
		*p = out
		return true
	}

	// In each column store a signed high limb and the raw low bits.
	// At most three products smaller than 2^100 reach one column.
	// Keep all of them until cancellation is complete.
	var high [10]int64
	for m := a.mask; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		u := a.c[i]
		for s := b.mask; s != 0; s &= s - 1 {
			j := bits.TrailingZeros16(s)
			v := b.c[j]
			k := slots[i][j]
			hi, lo := bits.Mul64(uint64(absR(u)), uint64(absR(v)))
			var bit uint64
			if (u < 0) == (v < 0) {
				lo, bit = bits.Add64(uint64(out.c[k]), lo, 0)
				high[k] += int64(hi + bit)
			} else {
				lo, bit = bits.Sub64(uint64(out.c[k]), lo, 0)
				high[k] -= int64(hi + bit)
			}
			out.c[k] = int64(lo)
			out.mask |= 1 << k
		}
	}
	for m := out.mask; m != 0; m &= m - 1 {
		k := bits.TrailingZeros16(m)
		v := out.c[k]
		if high[k] != v>>63 || v < -maxCoeffR || v > maxCoeffR {
			return false
		}
		if v == 0 {
			out.mask &^= 1 << k
		}
	}
	*p = out
	return true
}

type readerR struct {
	tokens      []string
	params      map[string]int64
	grid        bool
	pos, floors int
	line        [3]int64
}

func (r *readerR) peekR() string {
	if r.pos >= len(r.tokens) {
		return ""
	}
	return r.tokens[r.pos]
}

func (r *readerR) numberR(word string) (int64, bool) {
	if word == "" {
		return 0, false
	}
	if word[0] < '0' || word[0] > '9' {
		v, ok := r.params[word]
		return v, ok
	}
	if len(word) > 16 || (len(word) > 1 && word[0] == '0') {
		return 0, false
	}
	var v int64
	for i := 0; i < len(word); i++ {
		if word[i] < '0' || word[i] > '9' {
			return 0, false
		}
		v = 10*v + int64(word[i]-'0') // at most 16 decimal digits
	}
	return v, v <= maxCoeffR
}

// Exponents and denominators admit parentheses around one token only.
func (r *readerR) bareR() string {
	first := r.pos
	for r.peekR() == "(" {
		r.pos++
	}
	depth := r.pos - first
	word := r.peekR()
	if word == "" {
		return ""
	}
	r.pos++
	for ; depth > 0; depth-- {
		if r.peekR() != ")" {
			return ""
		}
		r.pos++
	}
	return word
}

func (r *readerR) powerR(p *valueR) bool {
	minus := false
	t := r.peekR()
	for t == "+" || t == "-" {
		if t == "-" {
			minus = !minus
		}
		r.pos++
		t = r.peekR()
	}
	if t == "" {
		return false
	}
	r.pos++
	switch t {
	case "(":
		if !r.sumR(p) || r.peekR() != ")" {
			return false
		}
		r.pos++
	case "x":
		p.mask, p.c[1] = 2, 1
	case "y":
		if !r.grid {
			return false
		}
		p.mask, p.c[2] = 4, 1
	default:
		v, ok := r.numberR(t)
		if !ok {
			return false
		}
		if v != 0 {
			p.mask, p.c[0] = 1, v
		}
	}
	if r.peekR() == "**" {
		r.pos++
		exponent := r.bareR()
		if exponent != "2" && exponent != "3" {
			return false
		}
		base := *p
		if !p.mulR(&base) || (exponent == "3" && !p.mulR(&base)) {
			return false
		}
	}
	// A leading sign binds outside the power.
	if minus {
		for m := p.mask; m != 0; m &= m - 1 {
			k := bits.TrailingZeros16(m)
			p.c[k] = -p.c[k]
		}
	}
	return true
}

func (r *readerR) productR(p *valueR) bool {
	// The occurrence count survives multiplication by zero and
	// cancellation. Only floors seen since this product began would
	// be nested in its next numerator.
	before := r.floors
	if !r.powerR(p) {
		return false
	}
	for {
		switch r.peekR() {
		case "*":
			r.pos++
			var q valueR
			if !r.powerR(&q) || !p.mulR(&q) {
				return false
			}
		case "//":
			if r.grid || r.floors != before || p.mask >= 4 {
				return false
			}
			r.pos++
			d, ok := r.numberR(r.bareR())
			if !ok || d <= 0 {
				return false
			}
			line := [3]int64{p.c[1], p.c[0], d}
			if r.floors != 0 && line != r.line {
				return false
			}
			r.line = line
			r.floors++
			*p = valueR{c: [10]int64{2: 1}, mask: 4}
		default:
			return true
		}
	}
}

func (r *readerR) sumR(p *valueR) bool {
	if !r.productR(p) {
		return false
	}
	for {
		op := r.peekR()
		if op != "+" && op != "-" {
			return true
		}
		r.pos++
		var q valueR
		if !r.productR(&q) || !p.addR(&q, op == "-") {
			return false
		}
	}
}

// polyR reduces each node as it is consumed. Recursion follows only
// parentheses and is bounded by the caller's 320-token limit.
func polyR(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	r := readerR{tokens: tokens, params: params, grid: grid}
	var p valueR
	if !r.sumR(&p) || r.pos != len(tokens) {
		return Poly{}, false
	}
	return Poly{C: p.c, A: r.line[0], B: r.line[1], D: r.line[2]}, true
}
