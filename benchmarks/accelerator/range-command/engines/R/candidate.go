package engine

import "math/big"

// Four bits per exponent. At every stage the remaining total degree is
// at most ten, so adding two monomial keys cannot carry into another slot.
type polynomial map[uint32]*big.Int

type linearTerm struct {
	key    uint32
	weight int64
}

type stopForm struct {
	offset int64
	count  int
	terms  [4]linearTerm
}

// take consumes a coefficient that has no other live owner.
func (p polynomial) take(key uint32, v *big.Int) {
	if old := p[key]; old != nil {
		old.Add(old, v)
		if old.Sign() == 0 {
			delete(p, key)
		}
	} else if v.Sign() != 0 {
		p[key] = v
	}
}

// addScaled only reads v. The same source term can supply many powers.
func (p polynomial) addScaled(key uint32, v *big.Int, scale int64) {
	if scale == 0 {
		return
	}
	if old := p[key]; old != nil {
		switch scale {
		case 1:
			old.Add(old, v)
		case -1:
			old.Sub(old, v)
		default:
			var tmp big.Int
			old.Add(old, tmp.Mul(v, big.NewInt(scale)))
		}
		if old.Sign() == 0 {
			delete(p, key)
		}
	} else if scale == 1 {
		p[key] = new(big.Int).Set(v)
	} else {
		p[key] = new(big.Int).Mul(v, big.NewInt(scale))
	}
}

func expand(e *Expr, fixed uint32) polynomial {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return polynomial{0: big.NewInt(e.Value)}
	case "var":
		key := uint32(1) << (4 * e.Index)
		if fixed&key != 0 {
			return nil
		}
		return polynomial{key: big.NewInt(1)}
	}
	a := expand(e.L, fixed)
	if e.Op == "*" && len(a) == 0 {
		return nil
	}
	b := expand(e.R, fixed)
	if e.Op == "*" {
		if len(b) == 0 {
			return nil
		}
		if len(a) > len(b) {
			a, b = b, a
		}
		// Multiplying by one monomial translates keys injectively.
		// Reuse the other coefficients and, for a scalar, their map.
		if len(a) == 1 {
			for i, x := range a {
				out := b
				if i != 0 {
					out = make(polynomial, len(b))
				}
				for j, y := range b {
					out[i+j] = y.Mul(y, x)
				}
				return out
			}
		}
		out := make(polynomial)
		for i, x := range a {
			for j, y := range b {
				out.take(i+j, new(big.Int).Mul(x, y))
			}
		}
		return out
	}
	if len(a) == 0 {
		if e.Op == "-" {
			for _, y := range b {
				y.Neg(y)
			}
		}
		return b
	}
	for j, y := range b {
		if e.Op == "-" {
			y.Neg(y)
		}
		a.take(j, y)
	}
	return a
}

// Row p stores a positive denominator at zero and the numerators of
// b^1 through b^(p+1) for the sum of x^p over 0 <= x < b.
type powerRules [10][11]int8

func rules() powerRules {
	return powerRules{
		{1, 1},
		{2, -1, 1},
		{6, 1, -3, 2},
		{4, 0, 1, -2, 1},
		{30, -1, 0, 10, -15, 6},
		{12, 0, -1, 0, 5, -6, 2},
		{42, 1, 0, -7, 0, 21, -21, 6},
		{24, 0, 2, 0, -7, 0, 14, -12, 3},
		{90, -3, 0, 20, 0, -42, 0, 60, -45, 10},
		{20, 0, -3, 0, 10, 0, -14, 0, 15, -10, 2},
	}
}

// Evaluate the exclusive power sum exactly at a positive integer stop.
// The returned number is read-only, since the zeroth sum equals n.
func (r *powerRules) at(e int, n *big.Int) *big.Int {
	if e == 0 {
		return n
	}
	row := &r[e]
	s := big.NewInt(int64(row[e+1]))
	for j := e; j > 0; j-- {
		s.Mul(s, n)
		if row[j] != 0 {
			s.Add(s, big.NewInt(int64(row[j])))
		}
	}
	s.Mul(s, n)
	return s.Quo(s, big.NewInt(int64(row[0])))
}

// Each distinct power at a constant stop is evaluated only once.
func (r *powerRules) constant(p polynomial, shift int, n int64) polynomial {
	values := [10]*big.Int{big.NewInt(n)}
	out := make(polynomial)
	mask := (uint32(1) << shift) - 1
	for key, v := range p {
		e := int(key >> shift)
		if values[e] == nil {
			values[e] = r.at(e, values[0])
		}
		out.take(key&mask, v.Mul(v, values[e]))
	}
	return out
}

// Multiply a consumed polynomial by a nonconstant affine stop.
func timesForm(p polynomial, form *stopForm) polynomial {
	out := make(polynomial, len(p))
	last := form.terms[form.count-1]
	for key, v := range p {
		if form.offset != 0 {
			out.addScaled(key, v, form.offset)
		}
		for _, t := range form.terms[:form.count-1] {
			out.addScaled(key+t.key, v, t.weight)
		}
		// All other uses copied v, so its storage can move to the last term.
		if last.weight != 1 {
			v.Mul(v, big.NewInt(last.weight))
		}
		out.take(key+last.key, v)
	}
	return out
}

func (r *powerRules) dependent(p polynomial, shift int, form *stopForm) (polynomial, int64) {
	top := 0
	for key := range p {
		top = max(top, int(key>>shift))
	}
	if top == 0 {
		return timesForm(p, form), 1
	}
	// Least common multiple of all denominators up through this exponent.
	scale := [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520}[top]
	var lift [10]int64
	for e := 0; e <= top; e++ {
		lift[e] = scale / int64(r[e][0])
	}
	mask := (uint32(1) << shift) - 1
	out := make(polynomial, len(p))

	// A stop of a*x or a*x+1 needs no polynomial products. For the
	// latter add the last term (a*x)^e, including one when e is zero.
	if form.count == 1 && form.offset <= 1 {
		t := form.terms[0]
		for key, v := range p {
			e := int(key >> shift)
			base := key & mask
			if e == 0 && form.offset == 1 {
				out.addScaled(base, v, scale)
			}
			factor := int64(1)
			// k <= 10, weights <= 8, numerators <= 60 in magnitude.
			// Thus |factor*w| <= 8^10 * 61 * 2520 < 2^48.
			for k := 1; k <= e+1; k++ {
				factor *= t.weight
				w := int64(r[e][k]) * lift[e]
				if k == e && form.offset == 1 {
					w += scale
				}
				out.addScaled(base+uint32(k)*t.key, v, factor*w)
			}
		}
		return out, scale
	}

	// Combine the coefficients of each power before expanding the stop.
	// All sums have zero constant term, including the sum of x^0.
	for k := top + 1; k > 0; k-- {
		for key, v := range p {
			e := int(key >> shift)
			out.addScaled(key&mask, v, int64(r[e][k])*lift[e])
		}
		out = timesForm(out, form)
	}
	return out, scale
}

// Solve sums a polynomial over nested half-open affine ranges.
func Solve(bounds [][]int64, expr *Expr) *big.Int {
	// Propagate singleton loops forward. A variable known to be zero
	// disappears from every later stop as well as the expression.
	var forms [5]stopForm
	var fixed uint32
	for i, row := range bounds {
		f := &forms[i]
		f.offset = row[0]
		for j, weight := range row[1:] {
			key := uint32(1) << (4 * j)
			if weight != 0 && fixed&key == 0 {
				f.terms[f.count] = linearTerm{key, weight}
				f.count++
			}
		}
		if f.count == 0 {
			if f.offset == 0 {
				return new(big.Int)
			}
			if f.offset == 1 {
				fixed |= uint32(1) << (4 * i)
			}
		}
	}
	p := expand(expr, fixed)
	r := rules()
	denominator := int64(1)
	for i := len(bounds) - 1; i > 0; i-- {
		if len(p) == 0 {
			return new(big.Int)
		}
		f := &forms[i]
		if f.count == 0 {
			if f.offset != 1 {
				p = r.constant(p, 4*i, f.offset)
			}
		} else {
			var scale int64
			p, scale = r.dependent(p, 4*i, f)
			// At most four dependent bounds, each with scale <= 2520.
			denominator *= scale
		}
	}
	// The outermost stop is constant. No further polynomial is needed.
	n := big.NewInt(forms[0].offset)
	var answer *big.Int
	for key, v := range p {
		v.Mul(v, r.at(int(key), n))
		if answer == nil {
			answer = v
		} else {
			answer.Add(answer, v)
		}
	}
	if answer == nil {
		return new(big.Int)
	}
	if denominator != 1 {
		answer.Quo(answer, big.NewInt(denominator))
	}
	return answer
}
