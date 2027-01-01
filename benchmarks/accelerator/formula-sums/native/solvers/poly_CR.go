package main

import "math/bits"

const capCR = 1_000_000_000_000_000

// n excludes all trailing zero coefficients. The zero polynomial has n=0.
type valueCR struct {
	c [10]int64
	n int
}

func (v *valueCR) addCR(q *valueCR, sub bool) bool {
	if q.n == 0 {
		return true
	}
	for i, b := range q.c[:q.n] {
		if b == 0 {
			continue
		}
		if sub {
			b = -b
		}
		z := v.c[i] + b
		if z < -capCR || z > capCR {
			return false
		}
		v.c[i] = z
	}
	if v.n != q.n {
		// Only equal leading monomials can cancel one another.
		v.n = max(v.n, q.n)
		return true
	}
	for v.n > 0 && v.c[v.n-1] == 0 {
		v.n--
	}
	return true
}

func (v *valueCR) fitsCR(f, limit int64) bool {
	var peak int64
	for _, a := range v.c[:v.n] {
		peak = max(peak, a, -a)
	}
	hi, lo := bits.Mul64(uint64(peak), uint64(f))
	return hi == 0 && lo <= uint64(limit)
}

func (v *valueCR) mulCR(q *valueCR) bool {
	a, b := v, q
	if a.n > b.n {
		a, b = b, a
	}
	if a.n == 0 {
		*v = valueCR{}
		return true
	}
	if a.n == 1 {
		f := a.c[0]
		if f == 1 {
			*v = *b
			return true
		}
		if f != -1 && !b.fitsCR(max(f, -f), capCR) {
			return false
		}
		for j, z := range b.c[:b.n] {
			v.c[j] = f * z
		}
		v.n = b.n
		return true
	}
	// Nonzero degrees add. One factor must be affine.
	if a.n > 3 || b.n > 6 {
		return false
	}
	t, x, y := a.c[0], a.c[1], a.c[2]
	// Homogenize to linear A times quadratic B with M = capCR.
	// Choose i maximizing |A_i|. The i^3 coefficient bounds |A_i B_ii|
	// by M. Then i^2 j bounds |A_i B_ij| by 2M. Finally i j k bounds
	// |A_i B_jk| by M+2M+2M (only M+2M if j and k coincide).
	// Thus any valid answer permits at most 5M per individual product.
	// Three such products fit int64, even before cancellation.
	f := max(t, -t, x, -x, y, -y)
	if f > 5 && !b.fitsCR(f, 5*capCR) {
		return false
	}
	var out valueCR
	for j, z := range b.c[:b.n] {
		if z == 0 {
			continue
		}
		k := [6]int{1, 3, 4, 6, 7, 8}[j]
		out.c[j] += t * z
		out.c[k] += x * z
		out.c[k+1] += y * z
	}
	// Leading monomials multiply in total-degree order with y as tie-break.
	out.n = a.n + b.n
	if b.n > 3 {
		out.n++
	}
	for _, z := range out.c[:out.n] {
		if z < -capCR || z > capCR {
			return false
		}
	}
	*v = out
	return true
}

type inputCR struct {
	t       []string
	params  map[string]int64
	grid    bool
	floors  int
	a, b, d int64
}

func (s *inputCR) numberCR(t string) (int64, bool) {
	if t == "" {
		return 0, false
	}
	if t[0] < '0' || t[0] > '9' {
		z, ok := s.params[t]
		return z, ok && z >= -capCR && z <= capCR
	}
	if len(t) > 16 || len(t) > 1 && t[0] == '0' {
		return 0, false
	}
	var z int64
	for j := 0; j < len(t); j++ {
		d := t[j] - '0'
		if d > 9 {
			return 0, false
		}
		z = z*10 + int64(d)
	}
	return z, z <= capCR
}

// Consume exactly one token inside any number of matching parentheses.
func (s *inputCR) singleCR() string {
	i := 0
	for i < len(s.t) && s.t[i] == "(" {
		i++
	}
	if 2*i >= len(s.t) {
		return ""
	}
	for _, op := range s.t[i+1 : 2*i+1] {
		if op != ")" {
			return ""
		}
	}
	t := s.t[i]
	s.t = s.t[2*i+1:]
	return t
}

func (s *inputCR) powerCR(v *valueCR) bool {
	neg := false
	for len(s.t) > 0 && (s.t[0] == "-" || s.t[0] == "+") {
		neg = neg != (s.t[0] == "-")
		s.t = s.t[1:]
	}
	if len(s.t) == 0 {
		return false
	}
	t := s.t[0]
	s.t = s.t[1:]
	switch t {
	case "(":
		if !s.sumCR(v) || len(s.t) == 0 || s.t[0] != ")" {
			return false
		}
		s.t = s.t[1:]
	case "x":
		v.n, v.c[1] = 2, 1
	case "y":
		if !s.grid {
			return false
		}
		v.n, v.c[2] = 3, 1
	default:
		z, ok := s.numberCR(t)
		if !ok {
			return false
		}
		if z != 0 {
			v.n, v.c[0] = 1, z
		}
	}
	if len(s.t) > 0 && s.t[0] == "**" {
		s.t = s.t[1:]
		switch s.singleCR() {
		case "2":
			if !v.mulCR(v) {
				return false
			}
		case "3":
			base := *v
			if !v.mulCR(v) || !v.mulCR(&base) {
				return false
			}
		default:
			return false
		}
	}
	if neg {
		for i := 0; i < v.n; i++ {
			v.c[i] = -v.c[i]
		}
	}
	return true
}

func (s *inputCR) productCR(v *valueCR) bool {
	// A floor inside this product survives every algebraic cancellation.
	start := s.floors
	if !s.powerCR(v) {
		return false
	}
	for len(s.t) > 0 {
		switch s.t[0] {
		case "*":
			s.t = s.t[1:]
			var q valueCR
			if !s.powerCR(&q) || !v.mulCR(&q) {
				return false
			}
		case "//":
			if s.grid || start != s.floors || v.n > 2 {
				return false
			}
			s.t = s.t[1:]
			d, ok := s.numberCR(s.singleCR())
			if !ok || d <= 0 {
				return false
			}
			a, b := v.c[1], v.c[0]
			if s.d != 0 && (a != s.a || b != s.b || d != s.d) {
				return false
			}
			s.a, s.b, s.d = a, b, d
			s.floors++
			*v = valueCR{c: [10]int64{2: 1}, n: 3}
		default:
			return true
		}
	}
	return true
}

func (s *inputCR) sumCR(v *valueCR) bool {
	if !s.productCR(v) {
		return false
	}
	for len(s.t) > 0 && (s.t[0] == "+" || s.t[0] == "-") {
		sub := s.t[0] == "-"
		s.t = s.t[1:]
		var q valueCR
		if !s.productCR(&q) || !v.addCR(&q, sub) {
			return false
		}
	}
	return true
}

func polyCR(tokens []string, params map[string]int64, grid bool) (Poly, bool) {
	if len(tokens) > 320 {
		return Poly{}, false
	}
	s := inputCR{t: tokens, params: params, grid: grid}
	var v valueCR
	if !s.sumCR(&v) || len(s.t) != 0 {
		return Poly{}, false
	}
	return Poly{C: v.c, A: s.a, B: s.b, D: s.d}, true
}
