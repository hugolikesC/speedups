package engine

import "math/big"

// One four-bit digit per exponent, starting with the outermost index.
// The total degree never exceeds ten, so multiplying monomials adds keys.
type polynomial map[uint32]*big.Int

type linearTerm struct {
	key    uint32
	weight int64
}

// put takes ownership of z. All coefficients in live maps are independent.
func put(p polynomial, key uint32, z *big.Int) {
	if old := p[key]; old != nil {
		old.Add(old, z)
		if old.Sign() == 0 {
			delete(p, key)
		}
	} else if z.Sign() != 0 {
		p[key] = z
	}
}

func expand(e *Expr, maxima *[5]int64) polynomial {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return polynomial{}
		}
		return polynomial{0: big.NewInt(e.Value)}
	case "var":
		if maxima[e.Index] == 0 {
			return polynomial{}
		}
		return polynomial{uint32(1) << (4 * e.Index): big.NewInt(1)}
	}
	p := expand(e.L, maxima)
	if e.Op == "*" && len(p) == 0 {
		return p
	}
	q := expand(e.R, maxima)
	if e.Op == "*" {
		product := make(polynomial)
		for i, a := range p {
			for j, b := range q {
				put(product, i+j, new(big.Int).Mul(a, b))
			}
		}
		return product
	}
	for k, z := range q {
		if e.Op == "-" {
			z.Neg(z)
		}
		put(p, k, z)
	}
	return p
}

// Add weight*z without sharing the source coefficient with the new map.
func accumulate(p polynomial, key uint32, z *big.Int, weight int64, scratch *big.Int) {
	cur := p[key]
	if cur == nil {
		cur = new(big.Int)
		p[key] = cur
	}
	switch weight {
	case 1:
		cur.Add(cur, z)
	case -1:
		cur.Sub(cur, z)
	default:
		scratch.Mul(z, big.NewInt(weight))
		cur.Add(cur, scratch)
	}
	if cur.Sign() == 0 {
		delete(p, key)
	}
}

// Consume p, multiplying by a nonempty affine bound. Transfer each input
// coefficient to the last term after computing all other contributions.
func multiplyBound(p, spare polynomial, terms []linearTerm, scratch *big.Int) (polynomial, polynomial) {
	last := terms[len(terms)-1]
	if last.key == 0 {
		// Constants come first, so the bound has just one term here.
		if last.weight != 1 {
			factor := big.NewInt(last.weight)
			for _, z := range p {
				z.Mul(z, factor)
			}
		}
		return p, spare
	}
	for key, z := range p {
		for _, term := range terms[:len(terms)-1] {
			accumulate(spare, key+term.key, z, term.weight, scratch)
		}
		if last.weight != 1 {
			z.Mul(z, big.NewInt(last.weight))
		}
		put(spare, key+last.key, z)
	}
	clear(p)
	return spare, p
}

// Row k contains its denominator at zero and the numerators at powers
// 1 through k+1 for the sum of x^k over 0 <= x < b.
type powerRows [10][11]int64

func degreeAndScale(p polynomial, shift uint) (int, int64) {
	degree := 0
	for key := range p {
		if k := int(key >> shift); k > degree {
			degree = k
		}
	}
	// Least common multiples of row denominators through each degree.
	return degree, [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520}[degree]
}

func eliminate(p polynomial, shift uint, terms []linearTerm, rows *powerRows) (polynomial, int64) {
	degree, scale := degreeAndScale(p, shift)
	var scratch big.Int
	spare := make(polynomial)
	if degree == 0 {
		result, _ := multiplyBound(p, spare, terms, &scratch)
		return result, 1
	}
	mask := (uint32(1) << shift) - 1
	work := make(polynomial)
	// For each positive power of the stop, collect its coefficient from
	// every input monomial. Horner's rule then only multiplies by a linear form.
	for j := degree + 1; j > 0; j-- {
		for key, z := range p {
			row := &rows[key>>shift]
			if c := row[j]; c != 0 {
				accumulate(work, key&mask, z, c*(scale/row[0]), &scratch)
			}
		}
		work, spare = multiplyBound(work, spare, terms, &scratch)
	}
	return work, scale
}

// At the outer loop the coefficients are scalar, so no map is needed
// for the Horner accumulator.
func finish(p polynomial, n, denominator int64, rows *powerRows) *big.Int {
	degree, scale := degreeAndScale(p, 0)
	result := new(big.Int)
	width := big.NewInt(n)
	var scratch big.Int
	for j := degree + 1; j > 0; j-- {
		for k, z := range p {
			row := &rows[k]
			if c := row[j]; c != 0 {
				factor := c * (scale / row[0])
				if factor == 1 {
					result.Add(result, z)
				} else {
					scratch.Mul(z, big.NewInt(factor))
					result.Add(result, &scratch)
				}
			}
		}
		result.Mul(result, width)
	}
	// There are at most five factors, each at most 2520. Even 2520^5
	// fits below 2^57. The unscaled total is an integer by construction.
	if divisor := denominator * scale; divisor != 1 {
		result.Quo(result, big.NewInt(divisor))
	}
	return result
}

// Solve returns a fresh exact sum over the supplied nested ranges.
func Solve(bounds [][]int64, expr *Expr) *big.Int {
	// All maxima occur together because every multiplier is nonnegative.
	// Stop i is bounded by 10^15 * 9^i by the geometric sum, hence even
	// the largest intermediate at i=4 is at most 6.561 * 10^18 < 2^63.
	var maxima [5]int64
	for i, row := range bounds {
		stop := row[0]
		for j, weight := range row[1:] {
			stop += weight * maxima[j]
		}
		if stop == 0 {
			return new(big.Int)
		}
		maxima[i] = stop - 1
	}
	p := expand(expr, &maxima)
	if len(p) == 0 {
		return new(big.Int)
	}

	rows := powerRows{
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
	denominator := int64(1)
	for i := len(bounds) - 1; i > 0; i-- {
		row := bounds[i]
		var buf [5]linearTerm
		terms := buf[:0]
		if row[0] != 0 {
			terms = append(terms, linearTerm{0, row[0]})
		}
		for j, weight := range row[1:] {
			if weight != 0 && maxima[j] != 0 {
				terms = append(terms, linearTerm{uint32(1) << (4 * j), weight})
			}
		}
		var scale int64
		p, scale = eliminate(p, uint(4*i), terms, &rows)
		if len(p) == 0 {
			return new(big.Int)
		}
		denominator *= scale
	}
	return finish(p, bounds[0][0], denominator, &rows)
}
