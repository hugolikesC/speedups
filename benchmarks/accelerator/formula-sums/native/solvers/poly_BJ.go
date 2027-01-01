package main

import "math/bits"

const limitBJ int64 = 1_000_000_000_000_000

// Live bits follow the requested coefficient order. In particular,
// cancellation clears the highest degree without a separate degree scan.
type termsBJ struct {
	c    [10]int64
	live uint16
}

func (p *termsBJ) markBJ(i int) bool {
	v := p.c[i]
	if v != 0 {
		p.live |= 1 << i
	} else {
		p.live &^= 1 << i
	}
	return v >= -limitBJ && v <= limitBJ
}

// A nonzero square or cube must start with an affine polynomial.
// Its pure powers cannot cancel. The loose square guard leaves room
// for every cross term, and the cube guard bounds squares by 2*10^10.
func (p *termsBJ) powerBJ(cube bool) bool {
	if p.live >= 8 {
		return false
	}
	bound := int64(1 << 25)
	if cube {
		bound = 100000
	}
	a, b, c := p.c[0], p.c[1], p.c[2]
	if a < -bound || a > bound || b < -bound || b > bound || c < -bound || c > bound {
		return false
	}
	aa, bb, cc := a*a, b*b, c*c
	n := 6
	if cube {
		p.c = [10]int64{aa * a, 3 * aa * b, 3 * aa * c, 3 * bb * a, 6 * (a * b) * c, 3 * cc * a, bb * b, 3 * bb * c, 3 * cc * b, cc * c}
		n = 10
	} else {
		p.c = [10]int64{aa, 2 * a * b, 2 * a * c, bb, 2 * b * c, cc}
	}
	for i := 0; i < n; i++ {
		if !p.markBJ(i) {
			return false
		}
	}
	return true
}

// Index i belongs to a constant, x or y. Multiplying by a variable
// advances j by one degree and by one more slot for y.
func slotBJ(i, j int) int {
	if i == 0 {
		return j
	}
	return j + i + [6]int{0, 1, 1, 2, 2, 2}[j]
}

func (p *termsBJ) mulBJ(q *termsBJ) bool {
	a, b := p, q
	if a.live > b.live {
		a, b = b, a
	}
	if a.live == 0 {
		*p = termsBJ{}
		return true
	}
	// Over the integers the degree of a nonzero product is the sum
	// of degrees. Except for a scalar, the smaller factor is affine.
	if a.live >= 8 || (a.live > 1 && b.live >= 64) {
		return false
	}
	var z termsBJ
	if a.live&(a.live-1) == 0 {
		// One term gives a shift and scale, with no possible overlaps.
		i := bits.TrailingZeros16(a.live)
		f := a.c[i]
		bound := limitBJ / f
		if bound < 0 {
			bound = -bound
		}
		for m := b.live; m != 0; m &= m - 1 {
			j := bits.TrailingZeros16(m)
			v := b.c[j]
			if v < -bound || v > bound {
				return false
			}
			k := slotBJ(i, j)
			z.c[k] = v * f
			z.live |= 1 << k
		}
		*p = z
		return true
	}
	// Each output receives at most three products of magnitude 10^30.
	// Accumulate in signed 128 bits and check only the combined values.
	var high [10]uint64
	var touched uint16
	for m := a.live; m != 0; m &= m - 1 {
		i := bits.TrailingZeros16(m)
		u := a.c[i]
		for s := b.live; s != 0; s &= s - 1 {
			j := bits.TrailingZeros16(s)
			v := b.c[j]
			k := slotBJ(i, j)
			h, l := bits.Mul64(uint64(u), uint64(v))
			// Correct the high word for each negative operand.
			h -= uint64(u>>63) & uint64(v)
			h -= uint64(v>>63) & uint64(u)
			l, carry := bits.Add64(l, uint64(z.c[k]), 0)
			z.c[k] = int64(l)
			high[k] += h + carry
			touched |= 1 << k
		}
	}
	for ; touched != 0; touched &= touched - 1 {
		k := bits.TrailingZeros16(touched)
		if int64(high[k]) != z.c[k]>>63 || !z.markBJ(k) {
			return false
		}
	}
	*p = z
	return true
}

type readerBJ struct {
	tokens     []string
	params     map[string]int64
	at, floors int
	grid       bool
	a, b, d    int64
}

func (r *readerBJ) peekBJ() string {
	if r.at >= len(r.tokens) {
		return ""
	}
	return r.tokens[r.at]
}

func (r *readerBJ) takeBJ() string {
	s := r.peekBJ()
	r.at++
	return s
}

func (r *readerBJ) numberBJ(s string) (int64, bool) {
	if s == "" || s[0] < '0' || s[0] > '9' {
		v, ok := r.params[s]
		return v, ok && s != ""
	}
	if len(s) == 1 {
		return int64(s[0] - '0'), true
	}
	if s[0] == '0' || len(s) > 16 {
		return 0, false
	}
	var u int64
	for i := 0; i < len(s); i++ {
		d := s[i] - '0'
		if d > 9 {
			return 0, false
		}
		u = u*10 + int64(d)
	}
	return u, u <= limitBJ
}

// Powers and divisors take one token with optional grouping, never
// the result of simplifying a more general expression.
func (r *readerBJ) singleBJ() string {
	begin := r.at
	for r.peekBJ() == "(" {
		r.at++
	}
	depth := r.at - begin
	s := r.takeBJ()
	for ; depth > 0; depth-- {
		if r.takeBJ() != ")" {
			return ""
		}
	}
	return s
}

func (r *readerBJ) signedBJ(p *termsBJ) bool {
	neg := false
	s := r.takeBJ()
	for s == "+" || s == "-" {
		neg = neg != (s == "-")
		s = r.takeBJ()
	}
	switch s {
	case "x":
		p.c[1], p.live = 1, 2
	case "y":
		if !r.grid {
			return false
		}
		p.c[2], p.live = 1, 4
	case "(":
		if !r.sumBJ(p) || r.takeBJ() != ")" {
			return false
		}
	default:
		v, ok := r.numberBJ(s)
		if !ok {
			return false
		}
		if v != 0 {
			p.c[0], p.live = v, 1
		}
	}
	if r.peekBJ() == "**" {
		r.at++
		power := r.singleBJ()
		if (power != "2" && power != "3") || !p.powerBJ(power == "3") {
			return false
		}
	}
	if neg {
		for m := p.live; m != 0; m &= m - 1 {
			i := bits.TrailingZeros16(m)
			p.c[i] = -p.c[i]
		}
	}
	return true
}

func (r *readerBJ) productBJ(p *termsBJ) bool {
	// Syntax, not the coefficient mask, determines floor nesting. The
	// counter also sees a floor canceled or multiplied by zero.
	before := r.floors
	if !r.signedBJ(p) {
		return false
	}
	for {
		switch r.peekBJ() {
		case "*":
			r.at++
			var q termsBJ
			if !r.signedBJ(&q) || !p.mulBJ(&q) {
				return false
			}
		case "//":
			if r.grid || before != r.floors || p.live >= 4 {
				return false
			}
			r.at++
			d, ok := r.numberBJ(r.singleBJ())
			if !ok || d <= 0 {
				return false
			}
			a, b := p.c[1], p.c[0]
			if r.floors > 0 && (a != r.a || b != r.b || d != r.d) {
				return false
			}
			r.a, r.b, r.d = a, b, d
			r.floors++
			*p = termsBJ{c: [10]int64{2: 1}, live: 4}
		default:
			return true
		}
	}
}

func (r *readerBJ) sumBJ(p *termsBJ) bool {
	if !r.productBJ(p) {
		return false
	}
	for {
		s := r.peekBJ()
		if s != "+" && s != "-" {
			return true
		}
		r.at++
		sign := int64(1)
		if s == "-" {
			sign = -1
		}
		var q termsBJ
		if !r.productBJ(&q) {
			return false
		}
		for m := q.live; m != 0; m &= m - 1 {
			i := bits.TrailingZeros16(m)
			p.c[i] += sign * q.c[i] // magnitude at most twice the limit
			if !p.markBJ(i) {
				return false
			}
		}
	}
}

func polyBJ(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	r := readerBJ{tokens: tokens, params: params, grid: grid}
	var p termsBJ
	if len(tokens) > 320 || !r.sumBJ(&p) || r.at != len(tokens) {
		return Poly{}, false
	}
	return Poly{C: p.c, A: r.a, B: r.b, D: r.d}, true
}
