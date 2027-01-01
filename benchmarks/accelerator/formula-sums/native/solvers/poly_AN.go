package main

import "math/bits"

const limitAN int64 = 1_000_000_000_000_000

func boundedAN(v int64) bool { return -limitAN <= v && v <= limitAN }

// One convolution coefficient sums at most three signed products of
// magnitude 10^30. Keep both words until all like terms have combined.
type wideAN struct{ hi, lo uint64 }

func mulAN(a, b int64) wideAN {
	hi, lo := bits.Mul64(uint64(a), uint64(b))
	// Correct the unsigned high word for each negative factor.
	hi -= uint64(a>>63) & uint64(b)
	hi -= uint64(b>>63) & uint64(a)
	return wideAN{hi, lo}
}

func (w wideAN) plusAN(a, b int64) wideAN {
	v := mulAN(a, b)
	lo, carry := bits.Add64(w.lo, v.lo, 0)
	return wideAN{w.hi + v.hi + carry, lo}
}

// A high word other than sign extension is always beyond the limit.
func (w wideAN) narrowAN() int64 {
	if w.hi != uint64(int64(w.lo)>>63) {
		return limitAN + 1
	}
	return int64(w.lo)
}

type coeffAN [10]int64

func (a *coeffAN) degreeAN() int {
	if a[6]|a[7]|a[8]|a[9] != 0 {
		return 3
	}
	if a[3]|a[4]|a[5] != 0 {
		return 2
	}
	if a[1]|a[2] != 0 {
		return 1
	}
	return 0
}

// A bare variable just moves coefficients to the next degree.
func (dst *coeffAN) shiftAN(variable, b *coeffAN) bool {
	if variable[0] != 0 {
		return false
	}
	if variable[1] == 1 && variable[2] == 0 {
		*dst = coeffAN{1: b[0], 3: b[1], 4: b[2], 6: b[3], 7: b[4], 8: b[5]}
		return true
	}
	if variable[1] == 0 && variable[2] == 1 {
		*dst = coeffAN{2: b[0], 4: b[1], 5: b[2], 7: b[3], 8: b[4], 9: b[5]}
		return true
	}
	return false
}

// Nonzero leading homogeneous parts have a nonzero product. Thus we
// only need scalar multiplication and affine times affine or quadratic.
// We assign degree zero to the zero polynomial, so it accepts any factor.
func (dst *coeffAN) timesAN(other *coeffAN) bool {
	a, b := dst, other
	m, n := a.degreeAN(), b.degreeAN()
	if m+n > 3 {
		return false
	}
	if m == 1 && dst.shiftAN(a, b) || n == 1 && dst.shiftAN(b, a) {
		return true
	}
	if m > n {
		a, b = b, a
		m, n = n, m
	}
	s := a[0]
	if m == 0 {
		if s == 0 {
			*dst = coeffAN{}
		} else if s == 1 {
			*dst = *b
		} else {
			for i := 0; i < (n+1)*(n+2)/2; i++ {
				v := mulAN(s, b[i]).narrowAN()
				if !boundedAN(v) {
					return false
				}
				dst[i] = v
			}
		}
		return true
	}
	x, y := a[1], a[2]
	var r coeffAN
	r[0] = mulAN(s, b[0]).narrowAN()
	r[1] = mulAN(s, b[1]).plusAN(x, b[0]).narrowAN()
	r[2] = mulAN(s, b[2]).plusAN(y, b[0]).narrowAN()
	xx := mulAN(x, b[1])
	xy := mulAN(x, b[2]).plusAN(y, b[1])
	yy := mulAN(y, b[2])
	if n == 2 {
		xx, xy, yy = xx.plusAN(s, b[3]), xy.plusAN(s, b[4]), yy.plusAN(s, b[5])
		r[6] = mulAN(x, b[3]).narrowAN()
		r[7] = mulAN(x, b[4]).plusAN(y, b[3]).narrowAN()
		r[8] = mulAN(x, b[5]).plusAN(y, b[4]).narrowAN()
		r[9] = mulAN(y, b[5]).narrowAN()
	}
	r[3], r[4], r[5] = xx.narrowAN(), xy.narrowAN(), yy.narrowAN()
	for i := range r {
		if !boundedAN(r[i]) {
			return false
		}
	}
	*dst = r
	return true
}

type readerAN struct {
	rest    []string
	params  map[string]int64
	grid    bool
	floors  int
	a, b, d int64
}

func (p *readerAN) takeAN(s string) bool {
	if len(p.rest) == 0 || p.rest[0] != s {
		return false
	}
	p.rest = p.rest[1:]
	return true
}

func (p *readerAN) popAN() string {
	if len(p.rest) == 0 {
		return ""
	}
	s := p.rest[0]
	p.rest = p.rest[1:]
	return s
}

// A divisor or exponent can have any number of wrapping pairs, but
// the operand inside must be exactly one token.
func (p *readerAN) plainAN() string {
	depth := 0
	for p.takeAN("(") {
		depth++
	}
	s := p.popAN()
	for ; depth > 0; depth-- {
		if !p.takeAN(")") {
			return ""
		}
	}
	return s
}

func (p *readerAN) scalarAN(s string) (int64, bool) {
	if s == "" {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := p.params[s]
		return v, ok && boundedAN(v)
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
		v = v*10 + int64(d)
	}
	return v, v <= limitAN
}

func (p *readerAN) powerAN(out *coeffAN) bool {
	negative := false
	for {
		if p.takeAN("-") {
			negative = !negative
		} else if !p.takeAN("+") {
			break
		}
	}
	switch s := p.popAN(); s {
	case "x":
		out[1] = 1
	case "y":
		if !p.grid {
			return false
		}
		out[2] = 1
	case "(":
		if !p.sumAN(out) || !p.takeAN(")") {
			return false
		}
	default:
		v, ok := p.scalarAN(s)
		if !ok {
			return false
		}
		out[0] = v
	}
	if p.takeAN("**") {
		e := p.plainAN()
		if e != "2" && e != "3" {
			return false
		}
		base := *out
		if !out.timesAN(&base) || e == "3" && !out.timesAN(&base) {
			return false
		}
	}
	if negative {
		for i := range out {
			out[i] = -out[i]
		}
	}
	return true
}

func (p *readerAN) productAN(out *coeffAN) bool {
	// Count floor occurrences separately from the coefficients. A zero
	// product or a cancellation cannot erase a nested floor. A sibling
	// product may start later and use the same triple again.
	before := p.floors
	if !p.powerAN(out) {
		return false
	}
	for {
		switch {
		case p.takeAN("*"):
			var rhs coeffAN
			if !p.powerAN(&rhs) || !out.timesAN(&rhs) {
				return false
			}
		case p.takeAN("//"):
			if p.grid || p.floors != before || out.degreeAN() > 1 || out[2] != 0 {
				return false
			}
			d, ok := p.scalarAN(p.plainAN())
			if !ok || d <= 0 {
				return false
			}
			if p.floors != 0 && (p.a != out[1] || p.b != out[0] || p.d != d) {
				return false
			}
			p.a, p.b, p.d = out[1], out[0], d
			p.floors++
			*out = coeffAN{2: 1}
		default:
			return true
		}
	}
}

func (p *readerAN) sumAN(out *coeffAN) bool {
	if !p.productAN(out) {
		return false
	}
	for len(p.rest) > 0 {
		op := p.rest[0]
		if op != "+" && op != "-" {
			break
		}
		p.rest = p.rest[1:]
		var rhs coeffAN
		if !p.productAN(&rhs) {
			return false
		}
		for i := range rhs {
			v := rhs[i]
			if v == 0 {
				continue
			}
			if op == "-" {
				v = -v
			}
			out[i] += v
			if !boundedAN(out[i]) {
				return false
			}
		}
	}
	return true
}

func polyAN(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	p := readerAN{rest: tokens, params: params, grid: grid}
	var c coeffAN
	if !p.sumAN(&c) || len(p.rest) != 0 {
		return Poly{}, false
	}
	return Poly{C: c, A: p.a, B: p.b, D: p.d}, true
}
