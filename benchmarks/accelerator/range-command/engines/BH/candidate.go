package engine

import "math/big"

// Four bits per index. Total degree never exceeds ten, so key addition
// multiplies monomials without carrying into the neighbouring exponent.
// Each coefficient is nonzero and owned by a single live polynomial.
type polynomial map[int]*big.Int

// take transfers ownership of the supplied coefficient.
func (p polynomial) take(key int, value *big.Int) {
	if old := p[key]; old != nil {
		old.Add(old, value)
		if old.Sign() == 0 {
			delete(p, key)
		}
	} else {
		p[key] = value
	}
}

// addProduct reads its factors without retaining either one.
func (p polynomial) addProduct(key int, a, b, scratch *big.Int) {
	if old := p[key]; old != nil {
		old.Add(old, scratch.Mul(a, b))
		if old.Sign() == 0 {
			delete(p, key)
		}
	} else {
		p[key] = new(big.Int).Mul(a, b)
	}
}

func expand(e *Expr, fixed *[5]bool) polynomial {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return polynomial{0: big.NewInt(e.Value)}
	case "var":
		if fixed[e.Index] {
			return nil
		}
		return polynomial{1 << (4 * e.Index): big.NewInt(1)}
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
		if len(b) == 1 && b[0] != nil {
			a, b = b, a
		}
		if len(a) == 1 && a[0] != nil {
			factor := a[0]
			for _, v := range b {
				v.Mul(v, factor)
			}
			return b
		}
		out := make(polynomial)
		var tmp big.Int
		for i, u := range a {
			for j, v := range b {
				out.addProduct(i+j, u, v, &tmp)
			}
		}
		return out
	}
	if e.Op == "-" {
		for _, v := range b {
			v.Neg(v)
		}
	}
	if len(a) < len(b) {
		a, b = b, a
	}
	for key, v := range b {
		a.take(key, v)
	}
	return a
}

type linearTerm struct {
	key         int
	coefficient int64
}

type stop struct {
	offset int64
	terms  [4]linearTerm
	count  int
}

// times multiplies an owned polynomial by the stop minus k.
func (s *stop) times(p polynomial, k int) polynomial {
	offset := s.offset - int64(k)
	if s.count == 0 {
		if offset == 0 {
			clear(p)
		} else if offset != 1 {
			factor := big.NewInt(offset)
			for _, v := range p {
				v.Mul(v, factor)
			}
		}
		return p
	}
	out := make(polynomial, len(p))
	var tmp big.Int
	// Transfer the old coefficient to one nonzero term of the factor.
	// A pure shift can then reuse every coefficient without copying.
	terms := s.terms[:s.count]
	shift := 0
	if offset == 0 {
		shift, offset = terms[0].key, terms[0].coefficient
		terms = terms[1:]
	}
	factor := big.NewInt(offset)
	for key, v := range p {
		for _, term := range terms {
			out.addProduct(key+term.key, v, big.NewInt(term.coefficient), &tmp)
		}
		if offset != 1 {
			v.Mul(v, factor)
		}
		out.take(key+shift, v)
	}
	return out
}

// Solve sums an integer polynomial over nested, nonnegative affine ranges.
func Solve(bounds [][]int64, expr *Expr) *big.Int {
	var limits [5]stop
	var fixed [5]bool
	for i, row := range bounds {
		s := &limits[i]
		s.offset = row[0]
		for j, v := range row[1:] {
			if v != 0 && !fixed[j] {
				s.terms[s.count] = linearTerm{1 << (4 * j), v}
				s.count++
			}
		}
		if s.count == 0 {
			if s.offset == 0 {
				return new(big.Int)
			}
			fixed[i] = s.offset == 1
		}
	}

	p := expand(expr, &fixed)
	// Stirling numbers of the second kind give falling factorial coefficients.
	// Only orders up to nine are needed before eliminating an index.
	var stir [10][10]int64
	stir[0][0] = 1
	built := 0
	denominator := int64(1)
	for i := len(bounds) - 1; i >= 0; i-- {
		if len(p) == 0 {
			return new(big.Int)
		}
		if fixed[i] {
			continue
		}
		shift := 4 * i
		mask := (1 << shift) - 1
		degree := 0
		for key := range p {
			if power := key >> shift; power > degree {
				degree = power
			}
		}
		if degree == 0 {
			p = limits[i].times(p, 0)
			continue
		}
		for built < degree {
			built++
			for k := 1; k <= built; k++ {
				stir[built][k] = stir[built-1][k-1] + int64(k)*stir[built-1][k]
			}
		}
		// For a constant stop B, falling(B,k+1) vanishes for k >= B.
		top := degree
		s := &limits[i]
		if s.count == 0 && s.offset <= int64(degree) {
			top = int(s.offset) - 1
		}
		// LCM of 1..top+1. Even five factors of 2520 fit in int64.
		scale := [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520}[top]
		denominator *= scale
		var tmp big.Int
		// Sum falling(x,k) as falling(stop,k+1)/(k+1). Nest the
		// factors stop-k from the largest k down, sharing them across terms.
		if i == 0 {
			// No free indices remain, so one integer replaces the map.
			total := new(big.Int)
			for k := top; k >= 0; k-- {
				factor := scale / int64(k+1)
				for power := k; power <= degree; power++ {
					weight := stir[power][k] * factor
					if v := p[power]; v != nil && weight != 0 {
						total.Add(total, tmp.Mul(v, big.NewInt(weight)))
					}
				}
				total.Mul(total, big.NewInt(s.offset-int64(k)))
			}
			return total.Quo(total, big.NewInt(denominator))
		}
		q := make(polynomial)
		for k := top; k >= 0; k-- {
			factor := scale / int64(k+1)
			for key, v := range p {
				weight := stir[key>>shift][k] * factor
				if weight != 0 {
					q.addProduct(key&mask, v, big.NewInt(weight), &tmp)
				}
			}
			q = s.times(q, k)
		}
		p = q
	}
	result := p[0]
	if result == nil {
		return new(big.Int)
	}
	if denominator != 1 {
		result.Quo(result, big.NewInt(denominator))
	}
	return result
}
