package engine

import "math/big"

// Each monomial has one four-bit exponent per loop. At every stage
// the total degree plus the number of remaining loops is at most ten.
type polynomial map[int]*big.Int

// Transfer ownership of x. Distinct terms never share writable integers.
func (p polynomial) put(k int, x *big.Int) {
	if old := p[k]; old != nil {
		old.Add(old, x)
		if old.Sign() == 0 {
			delete(p, k)
		}
	} else if x.Sign() != 0 {
		p[k] = x
	}
}

func expand(e *Expr, zero int) polynomial {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return polynomial{0: big.NewInt(e.Value)}
	case "var":
		key := 1 << (4 * e.Index)
		if zero&key != 0 {
			return nil
		}
		return polynomial{key: big.NewInt(1)}
	}
	a := expand(e.L, zero)
	if e.Op == "*" && len(a) == 0 {
		return nil
	}
	b := expand(e.R, zero)
	if e.Op == "*" {
		if len(b) == 0 {
			return nil
		}
		// Scaling preserves every key, so reuse the other operand.
		if len(b) == 1 && b[0] != nil {
			a, b = b, a
		}
		if len(a) == 1 && a[0] != nil {
			scale := a[0]
			for _, y := range b {
				y.Mul(y, scale)
			}
			return b
		}
		out := make(polynomial)
		for i, x := range a {
			for j, y := range b {
				out.put(i+j, new(big.Int).Mul(x, y))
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
		a.put(j, y)
	}
	return a
}

type part struct {
	key    int
	weight int64
}

type stop struct {
	parts [6]part
	count int
}

// Remove one-iteration indices from subsequent bounds and the expression.
// If nothing can run, return before expanding any monomials.
func prepare(bounds [][]int64, stops *[5]stop) (int, bool) {
	zero := 0
	for i, row := range bounds {
		s := &stops[i]
		for j, weight := range row {
			if weight == 0 {
				continue
			}
			key := 0
			if j != 0 {
				key = 1 << (4 * (j - 1))
				if zero&key != 0 {
					continue
				}
			}
			s.parts[s.count] = part{key, weight}
			s.count++
		}
		if s.count == 0 {
			return 0, false
		}
		if s.count == 1 && s.parts[0] == (part{0, 1}) {
			zero |= 1 << (4 * i)
			s.count = 0
		}
	}
	return zero, true
}

type powers [10][10]int64

// Row p contains the coefficients of D*S_p(t) for t^1 through t^(p+1).
// D is lcm(1,...,degree+1). Expanding x^p in falling factorials shows
// that D clears every denominator. S_p' differs from p*S_(p-1) only
// by a constant, and S_p(1)=0 for p>0 determines the linear term.
func powerSums(degree int, w *powers) int64 {
	den := [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520}[degree]
	w[0][0] = den
	for p := 1; p <= degree; p++ {
		// The row's absolute sum is at most p times the previous
		// one. Even the products before division fit in 2520*9!.
		for j := 1; j <= p; j++ {
			c := int64(p) * w[p-1][j-1] / int64(j+1)
			w[p][j] = c
			w[p][0] -= c
		}
	}
	return den
}

// Add a scaled copy while keeping the source available for other powers.
func addScaled(z, x *big.Int, factor int64, scratch *big.Int) {
	switch factor {
	case 1:
		z.Add(z, x)
	case -1:
		z.Sub(z, x)
	default:
		if z.Sign() == 0 {
			z.Mul(x, big.NewInt(factor))
		} else {
			z.Add(z, scratch.Mul(x, big.NewInt(factor)))
		}
	}
}

func (p polynomial) scaled(key int, x *big.Int, factor int64, scratch *big.Int) {
	z := p[key]
	if z == nil {
		z = new(big.Int)
		p[key] = z
	}
	addScaled(z, x, factor, scratch)
	if z.Sign() == 0 {
		delete(p, key)
	}
}

// At the outer loop only powers of x[0] remain. A scalar Horner walk
// avoids allocating a map for the resulting constant.
func sumOuter(p polynomial, n int64, degree int, w *powers, scratch *big.Int) *big.Int {
	var byPower [10]*big.Int
	for k, x := range p {
		byPower[k] = x
	}
	result := new(big.Int)
	base := big.NewInt(n)
	for j := degree; j >= 0; j-- {
		for k := j; k <= degree; k++ {
			if x := byPower[k]; x != nil && w[k][j] != 0 {
				addScaled(result, x, w[k][j], scratch)
			}
		}
		result.Mul(result, base)
	}
	return result
}

// Multiply by an affine stop. Its last term can consume the input integer.
func timesStop(p polynomial, terms []part, scratch *big.Int) polynomial {
	last := terms[len(terms)-1]
	if last.key == 0 {
		// The constant, when present, is always the first term.
		n := big.NewInt(last.weight)
		for _, x := range p {
			x.Mul(x, n)
		}
		return p
	}
	out := make(polynomial, len(p))
	for k, x := range p {
		for _, t := range terms[:len(terms)-1] {
			out.scaled(k+t.key, x, t.weight, scratch)
		}
		if last.weight != 1 {
			x.Mul(x, big.NewInt(last.weight))
		}
		out.put(k+last.key, x)
	}
	return out
}

// Solve sums a polynomial over valid affine loop bounds using exact integers.
func Solve(bounds [][]int64, expr *Expr) *big.Int {
	var stops [5]stop
	zero, ok := prepare(bounds, &stops)
	if !ok {
		return new(big.Int)
	}
	p := expand(expr, zero)
	den := int64(1)
	var scratch big.Int
	for i := len(bounds) - 1; i >= 0; i-- {
		if len(p) == 0 {
			return new(big.Int)
		}
		s := &stops[i]
		if s.count == 0 {
			continue
		}
		terms := s.parts[:s.count]
		shift := 4 * i
		degree := 0
		for k := range p {
			degree = max(degree, k>>shift)
		}
		if degree == 0 {
			p = timesStop(p, terms, &scratch)
			continue
		}
		var w powers
		den *= powerSums(degree, &w) // At most 2520^5, below 2^57.
		if i == 0 {
			answer := sumOuter(p, bounds[0][0], degree, &w, &scratch)
			return answer.Quo(answer, big.NewInt(den))
		}
		mask := (1 << shift) - 1
		out := make(polynomial, len(p))
		// Group all terms by the new power of the stop, then use
		// Horner's rule. Every power sum has zero constant term.
		for j := degree; j >= 0; j-- {
			for k, x := range p {
				if factor := w[k>>shift][j]; factor != 0 {
					out.scaled(k&mask, x, factor, &scratch)
				}
			}
			out = timesStop(out, terms, &scratch)
		}
		p = out
	}
	answer := p[0]
	if answer == nil {
		return new(big.Int)
	}
	if den != 1 {
		answer.Quo(answer, big.NewInt(den))
	}
	return answer
}
