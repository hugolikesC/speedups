package main

import "math/bits"

const limitAM int64 = 1_000_000_000_000_000

// The highest nonzero index determines the degree. Index zero also
// covers the zero polynomial, so a cancellation can restore a scalar.
type valueAM struct {
	c    [10]int64
	last int
}

func (v *valueAM) addAM(w *valueAM, sub bool) bool {
	for i := 0; i <= w.last; i++ {
		k := w.c[i]
		if sub {
			k = -k
		}
		s := v.c[i] + k // at most twice the limit in magnitude
		if s > limitAM || s < -limitAM {
			return false
		}
		v.c[i] = s
	}
	v.last = max(v.last, w.last)
	for v.last > 0 && v.c[v.last] == 0 {
		v.last--
	}
	return true
}

// Scalar factors have no competing terms. Check each magnitude in two
// words before multiplying with its sign, with no division or scratch.
func (v *valueAM) scaleAM(p *valueAM, k int64) bool {
	if k == 0 {
		*v = valueAM{}
		return true
	}
	if k == 1 {
		*v = *p
		return true
	}
	mag := uint64(max(k, -k))
	for i := 0; i <= p.last; i++ {
		a := p.c[i]
		hi, lo := bits.Mul64(uint64(max(a, -a)), mag)
		if hi != 0 || lo > uint64(limitAM) {
			return false
		}
		v.c[i] = a * k
	}
	v.last = p.last
	return true
}

func (v *valueAM) mulAM(w *valueAM) bool {
	a, b := v, w
	if a.last < b.last {
		a, b = b, a
	}
	if b.last == 0 {
		return v.scaleAM(a, b.c[0])
	}
	// Nonzero highest homogeneous parts have a nonzero product.
	// At least one factor must therefore be affine.
	if a.last > 5 || b.last > 2 {
		return false
	}
	degree := [6]int{0, 1, 1, 2, 2, 2}
	var z valueAM
	var high [10]uint64
	for i := 0; i <= a.last; i++ {
		x := a.c[i]
		if x == 0 {
			continue
		}
		for j := 0; j <= b.last; j++ {
			y := b.c[j]
			if y == 0 {
				continue
			}
			k := i
			if j != 0 {
				k += degree[i] + j
			}
			// Signed product as two words, correcting the unsigned
			// high half for each negative factor. The accumulator
			// holds at most three products of magnitude <= 10^30.
			h, l := bits.Mul64(uint64(x), uint64(y))
			if x < 0 {
				h -= uint64(y)
			}
			if y < 0 {
				h -= uint64(x)
			}
			l, carry := bits.Add64(l, uint64(z.c[k]), 0)
			high[k], _ = bits.Add64(high[k], h, carry)
			z.c[k] = int64(l)
		}
	}
	// The leading monomials in graded order multiply without cancellation.
	z.last = a.last + degree[a.last] + b.last
	for i := 0; i <= z.last; i++ {
		x := z.c[i]
		if high[i] != uint64(x>>63) || x > limitAM || x < -limitAM {
			return false
		}
	}
	*v = z
	return true
}

type readerAM struct {
	rest   []string
	params map[string]int64
	grid   bool
	floors int
	result Poly
}

func (r *readerAM) eatAM(tok string) bool {
	if len(r.rest) == 0 || r.rest[0] != tok {
		return false
	}
	r.rest = r.rest[1:]
	return true
}

// Both exponents and divisors allow parentheses around a single token.
func (r *readerAM) bareAM() string {
	depth := 0
	for r.eatAM("(") {
		depth++
	}
	if len(r.rest) == 0 {
		return ""
	}
	s := r.rest[0]
	r.rest = r.rest[1:]
	for ; depth > 0; depth-- {
		if !r.eatAM(")") {
			return ""
		}
	}
	return s
}

func (r *readerAM) scalarAM(s string) (int64, bool) {
	if s == "" {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		// The caller guarantees that parameter names are valid and
		// distinct from the reserved names.
		v, ok := r.params[s]
		return v, ok && v >= -limitAM && v <= limitAM
	}
	if len(s) > 16 || len(s) > 1 && s[0] == '0' {
		return 0, false
	}
	var v int64
	for i := 0; i < len(s); i++ {
		d := s[i] - '0'
		if d > 9 {
			return 0, false
		}
		v = 10*v + int64(d) // at most 16 decimal digits
	}
	return v, v <= limitAM
}

// Each parse starts with a zero destination. Signs are applied only
// after the power. For cubes the checked square is itself a syntax step.
func (r *readerAM) signedAM(v *valueAM) bool {
	neg := false
	for {
		if r.eatAM("-") {
			neg = !neg
		} else if !r.eatAM("+") {
			break
		}
	}
	if len(r.rest) == 0 {
		return false
	}
	s := r.rest[0]
	r.rest = r.rest[1:]
	switch s {
	case "x":
		v.c[1], v.last = 1, 1
	case "y":
		if !r.grid {
			return false
		}
		v.c[2], v.last = 1, 2
	case "(":
		if !r.sumAM(v) || !r.eatAM(")") {
			return false
		}
	default:
		k, ok := r.scalarAM(s)
		if !ok {
			return false
		}
		v.c[0] = k
	}
	if r.eatAM("**") {
		power := r.bareAM()
		if power != "2" && power != "3" {
			return false
		}
		base := *v
		if !v.mulAM(&base) || power == "3" && !v.mulAM(&base) {
			return false
		}
	}
	if neg {
		for i := 0; i <= v.last; i++ {
			v.c[i] = -v.c[i]
		}
	}
	return true
}

func (r *readerAM) productAM(v *valueAM) bool {
	// A product consumes a contiguous token range. A floor seen
	// since its start belongs to the current numerator, even if it
	// was canceled, multiplied by zero or hidden inside parentheses.
	before := r.floors
	if !r.signedAM(v) {
		return false
	}
	for {
		if r.eatAM("*") {
			var w valueAM
			if !r.signedAM(&w) || !v.mulAM(&w) {
				return false
			}
		} else if r.eatAM("//") {
			if r.grid || r.floors != before || v.last > 1 {
				return false
			}
			d, ok := r.scalarAM(r.bareAM())
			if !ok || d <= 0 {
				return false
			}
			a, b := v.c[1], v.c[0]
			p := &r.result
			if p.D != 0 && (p.A != a || p.B != b || p.D != d) {
				return false
			}
			p.A, p.B, p.D = a, b, d
			r.floors++
			*v = valueAM{c: [10]int64{2: 1}, last: 2}
		} else {
			return true
		}
	}
}

func (r *readerAM) sumAM(v *valueAM) bool {
	if !r.productAM(v) {
		return false
	}
	for {
		sub := r.eatAM("-")
		if !sub && !r.eatAM("+") {
			return true
		}
		var w valueAM
		if !r.productAM(&w) || !v.addAM(&w, sub) {
			return false
		}
	}
}

func polyAM(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	r := readerAM{rest: tokens, params: params, grid: grid}
	if len(tokens) == 1 && tokens[0] != "x" && tokens[0] != "y" {
		k, ok := r.scalarAM(tokens[0])
		if !ok {
			return Poly{}, false
		}
		r.result.C[0] = k
		return r.result, true
	}
	var v valueAM
	if !r.sumAM(&v) || len(r.rest) != 0 {
		return Poly{}, false
	}
	r.result.C = v.c
	return r.result, true
}
