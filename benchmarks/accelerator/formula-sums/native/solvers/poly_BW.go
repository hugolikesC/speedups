package main

const limitBW int64 = 1_000_000_000_000_000

type coeffBW [10]int64

func peakBW(c []int64) int64 {
	var peak int64
	for _, v := range c {
		peak = max(peak, v, -v)
	}
	return peak
}

func degreeBW(c *coeffBW) int {
	switch {
	case c[6]|c[7]|c[8]|c[9] != 0:
		return 3
	case c[3]|c[4]|c[5] != 0:
		return 2
	case c[1]|c[2] != 0:
		return 1
	}
	return 0
}

// Nonzero leading homogeneous parts multiply to a nonzero leading part.
// Thus every permitted nonscalar product is linear times at most quadratic.
func (dst *coeffBW) multiplyBW(rhs *coeffBW) bool {
	a, b := dst, rhs
	da, db := degreeBW(a), degreeBW(b)
	if da+db > 3 {
		return false
	}
	if da > db {
		a, b, da, db = b, a, db, da
	}
	if da == 0 {
		s := a[0]
		if s == 0 {
			*dst = coeffBW{}
			return true
		}
		if s == 1 {
			*dst = *b
			return true
		}
		// Skip division for small scalars since 8192*L fits int64.
		// Slots above degree db are already zero in both operands.
		width := (db + 1) * (db + 2) / 2
		if m := max(s, -s); m > 8192 && peakBW(b[:width]) > limitBW/m {
			return false
		}
		for i, v := range b[:width] {
			v *= s
			if v < -limitBW || v > limitBW {
				return false
			}
			dst[i] = v
		}
		return true
	}

	// Homogenize with a third variable. Choose i maximizing |a_i|.
	// In a valid product, the i^3 coefficient bounds |a_i b_ii| by L.
	// Then i^2 j bounds |a_i b_ij| by 2L, and i j k bounds
	// |a_i b_jk| by L + 2L + 2L (at most 3L if j=k).
	// Thus peak(a)*peak(b) <= 5L is necessary even with cancellation.
	// After this guard every sum fits in int64, since it has <=3 terms.
	ma, mb := peakBW(a[:3]), peakBW(b[:6])
	// Two peaks below 2^26 already satisfy this bound (2^52 < 5L).
	if ma|mb >= 1<<26 && ma > 5*limitBW/mb {
		return false
	}
	h, x, y := a[0], a[1], a[2]
	*dst = coeffBW{
		h * b[0],
		h*b[1] + x*b[0], h*b[2] + y*b[0],
		h*b[3] + x*b[1], h*b[4] + x*b[2] + y*b[1], h*b[5] + y*b[2],
		x * b[3], x*b[4] + y*b[3], x*b[5] + y*b[4], y * b[5],
	}
	return peakBW(dst[:]) <= limitBW
}

type readerBW struct {
	rest   []string
	params map[string]int64
	grid   bool
	floors int
	out    Poly
}

func (r *readerBW) takeBW(token string) bool {
	if len(r.rest) == 0 || r.rest[0] != token {
		return false
	}
	r.rest = r.rest[1:]
	return true
}

func (r *readerBW) popBW() string {
	if len(r.rest) == 0 {
		return ""
	}
	token := r.rest[0]
	r.rest = r.rest[1:]
	return token
}

// Exponents and divisors allow parentheses around one token only.
func (r *readerBW) singleBW() string {
	depth := 0
	for r.takeBW("(") {
		depth++
	}
	t := r.popBW()
	for ; depth > 0; depth-- {
		if !r.takeBW(")") {
			return ""
		}
	}
	return t
}

func (r *readerBW) numberBW(s string) (int64, bool) {
	if s == "" {
		return 0, false
	}
	if s[0] < '0' || s[0] > '9' {
		v, ok := r.params[s]
		return v, ok && -limitBW <= v && v <= limitBW
	}
	// At most sixteen digits fit the language and never overflow int64.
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
	return v, v <= limitBW
}

func (r *readerBW) signedBW() (coeffBW, bool) {
	neg := false
	for {
		if r.takeBW("-") {
			neg = !neg
		} else if !r.takeBW("+") {
			break
		}
	}
	var c coeffBW
	var ok bool
	switch t := r.popBW(); t {
	case "x":
		c[1] = 1
	case "y":
		if !r.grid {
			return c, false
		}
		c[2] = 1
	case "(":
		c, ok = r.sumBW()
		if !ok || !r.takeBW(")") {
			return c, false
		}
	default:
		c[0], ok = r.numberBW(t)
		if !ok {
			return c, false
		}
	}
	if r.takeBW("**") {
		e := r.singleBW()
		base := c
		if (e != "2" && e != "3") || !c.multiplyBW(&base) || e == "3" && !c.multiplyBW(&base) {
			return c, false
		}
	}
	if neg {
		for i := range c {
			c[i] = -c[i]
		}
	}
	return c, true
}

func (r *readerBW) productBW() (coeffBW, bool) {
	// A change in this counter marks a floor anywhere in the current
	// numerator, even if a coefficient operation erased its contribution.
	before := r.floors
	c, ok := r.signedBW()
	if !ok {
		return c, false
	}
	for {
		switch {
		case r.takeBW("*"):
			q, ok := r.signedBW()
			if !ok || !c.multiplyBW(&q) {
				return c, false
			}
		case r.takeBW("//"):
			if r.grid || r.floors != before || peakBW(c[2:]) != 0 {
				return c, false
			}
			d, ok := r.numberBW(r.singleBW())
			if !ok || d <= 0 {
				return c, false
			}
			p := &r.out
			if p.D != 0 && (p.A != c[1] || p.B != c[0] || p.D != d) {
				return c, false
			}
			p.A, p.B, p.D = c[1], c[0], d
			r.floors++
			c = coeffBW{2: 1}
		default:
			return c, true
		}
	}
}

func (r *readerBW) sumBW() (coeffBW, bool) {
	c, ok := r.productBW()
	if !ok {
		return c, false
	}
	for {
		sub := r.takeBW("-")
		if !sub && !r.takeBW("+") {
			return c, true
		}
		q, ok := r.productBW()
		if !ok {
			return c, false
		}
		for i, v := range q {
			if sub {
				v = -v
			}
			c[i] += v
			if c[i] < -limitBW || c[i] > limitBW {
				return c, false
			}
		}
	}
}

func polyBW(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) == 0 || len(tokens) > 320 {
		return Poly{}, false
	}
	r := readerBW{rest: tokens, params: params, grid: grid}
	c, ok := r.sumBW()
	if !ok || len(r.rest) != 0 {
		return Poly{}, false
	}
	r.out.C = c
	return r.out, true
}
