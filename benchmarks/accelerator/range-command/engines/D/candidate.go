package engine

import "math/big"

// The total degree starts at most 10-d and rises by at most one per
// summation. Adding two exponent vectors never carries between nibbles.
type powers uint32
type polynomial map[powers]*big.Int

func variable(i int) powers { return 1 << (4 * i) }

// add takes ownership of v. Every live term owns its own coefficient.
func (p polynomial) add(key powers, v *big.Int) {
	if v.Sign() == 0 {
		return
	}
	if old := p[key]; old != nil {
		old.Add(old, v)
		if old.Sign() == 0 {
			delete(p, key)
		}
	} else {
		p[key] = v
	}
}

// The expression is read-only, even if both children share a subtree.
func expand(e *Expr, zero powers) polynomial {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return polynomial{0: big.NewInt(e.Value)}
	case "var":
		k := variable(e.Index)
		if k&zero != 0 {
			return nil
		}
		return polynomial{k: big.NewInt(1)}
	}
	a := expand(e.L, zero)
	if e.Op == "*" && len(a) == 0 {
		return nil
	}
	b := expand(e.R, zero)
	if e.Op != "*" {
		if len(a) == 0 {
			if e.Op == "-" {
				for _, c := range b {
					c.Neg(c)
				}
			}
			return b
		}
		for k, c := range b {
			if e.Op == "-" {
				c.Neg(c)
			}
			a.add(k, c)
		}
		return a
	}
	if len(b) == 0 {
		return nil
	}
	if len(a) > len(b) {
		a, b = b, a
	}
	if len(a) == 1 && a[0] != nil {
		for _, c := range b {
			c.Mul(c, a[0])
		}
		return b
	}
	out := make(polynomial, min(252, len(a)*len(b)))
	for i, x := range a {
		for j, y := range b {
			out.add(i+j, new(big.Int).Mul(x, y))
		}
	}
	return out
}

// For S_p(b) = sum_{0 <= j < b} j^p, entry k gives the numerator
// of b^(k+1). Each row satisfies S_p(0)=0 and S_p(b+1)-S_p(b)=b^p.
func powerSum(p int) ([10]int64, int64) {
	switch p {
	case 0:
		return [10]int64{1}, 1
	case 1:
		return [10]int64{-1, 1}, 2
	case 2:
		return [10]int64{1, -3, 2}, 6
	case 3:
		return [10]int64{0, 1, -2, 1}, 4
	case 4:
		return [10]int64{-1, 0, 10, -15, 6}, 30
	case 5:
		return [10]int64{0, -1, 0, 5, -6, 2}, 12
	case 6:
		return [10]int64{1, 0, -7, 0, 21, -21, 6}, 42
	case 7:
		return [10]int64{0, 2, 0, -7, 0, 14, -12, 3}, 24
	case 8:
		return [10]int64{-3, 0, 20, 0, -42, 0, 60, -45, 10}, 90
	case 9:
		return [10]int64{0, -3, 0, 10, 0, -14, 0, 15, -10, 2}, 20
	}
	panic("degree outside the supported range")
}

func moment(n int64, p int) *big.Int {
	if p == 0 {
		return big.NewInt(n)
	}
	if p == 1 {
		v := new(big.Int).Mul(big.NewInt(n), big.NewInt(n-1))
		return v.Rsh(v, 1)
	}
	coeff, den := powerSum(p)
	value, x := big.NewInt(coeff[p]), big.NewInt(n)
	var t big.Int
	for k := p - 1; k >= 0; k-- {
		value.Mul(value, x)
		if coeff[k] != 0 {
			value.Add(value, t.SetInt64(coeff[k]))
		}
	}
	value.Mul(value, x)
	return value.Quo(value, t.SetInt64(den))
}

// Sum a whole run of independent axes at once. Compute each distinct
// scalar moment only on demand. It is never a destination of arithmetic.
func rectangle(p polynomial, rows [][]int64, first, last int) polynomial {
	var cache [5][10]*big.Int
	out := make(polynomial)
	keep := variable(first) - 1
	for key, c := range p {
		for i := first; i <= last; i++ {
			if rows[i][0] == 1 {
				continue
			}
			power := int(key >> (4 * i) & 15)
			v := cache[i][power]
			if v == nil {
				v = moment(rows[i][0], power)
				cache[i][power] = v
			}
			c.Mul(c, v)
		}
		out.add(key&keep, c)
	}
	return out
}

// For the last dependent pair, compute only the requested moments
// M(i,k) = sum_{x<n} x^i (a+b*x)^k. An input term has degree at most
// eight here, so i+k never exceeds nine. Cached values are read-only.
type pairMoments struct {
	n, a, b int64
	table   [10][10]*big.Int
}

func (m *pairMoments) get(i, k int) *big.Int {
	if v := m.table[i][k]; v != nil {
		return v
	}
	var v *big.Int
	if k == 0 {
		v = moment(m.n, i)
	} else {
		// M(i,k) = b M(i+1,k-1) + a M(i,k-1).
		v = m.get(i+1, k-1)
		if m.b != 1 || m.a != 0 {
			v = new(big.Int).Mul(v, big.NewInt(m.b))
			if m.a != 0 {
				var extra big.Int
				extra.Mul(m.get(i, k-1), big.NewInt(m.a))
				v.Add(v, &extra)
			}
		}
	}
	m.table[i][k] = v
	return v
}

func sumPair(p polynomial, bounds [][]int64) *big.Int {
	m := pairMoments{n: bounds[0][0], a: bounds[1][0], b: bounds[1][1]}
	result := new(big.Int)
	var sum, term, factor big.Int
	for key, coeff := range p {
		i, j := int(key&15), int(key>>4)
		if j == 0 {
			term.Mul(coeff, m.get(i, 1))
		} else {
			row, den := powerSum(j)
			sum.SetInt64(0)
			for k := 0; k <= j; k++ {
				if row[k] != 0 {
					term.Mul(m.get(i, k+1), factor.SetInt64(row[k]))
					sum.Add(&sum, &term)
				}
			}
			// This is the integer sum of x^i y^j over the pair.
			sum.Quo(&sum, factor.SetInt64(den))
			term.Mul(coeff, &sum)
		}
		result.Add(result, &term)
	}
	return result
}

type factor struct {
	key    powers
	weight int64
}

// multiply consumes p. Its last branch can reuse each coefficient.
func multiply(p polynomial, stop []factor) polynomial {
	out := make(polynomial, min(252, len(p)*len(stop)))
	var scale big.Int
	for k, c := range p {
		for i, f := range stop {
			v := c
			if i+1 < len(stop) {
				v = new(big.Int)
			}
			if f.weight != 1 {
				v.Mul(c, scale.SetInt64(f.weight))
			} else if v != c {
				v.Set(c)
			}
			out.add(k+f.key, v)
		}
	}
	return out
}

// Replace each power of the last variable by a polynomial in its stop.
// Horner's rule shares each multiplication by the affine stop across
// all monomials. The missing constant term requires one final multiply.
func dependent(p polynomial, axis int, stop []factor) (polynomial, int64) {
	shift := 4 * axis
	keep := variable(axis) - 1
	high := 0
	for k := range p {
		high = max(high, int(k>>shift))
	}
	if high == 0 {
		return multiply(p, stop), 1
	}

	// Least common multiples through each degree. Every scaled coefficient
	// is bounded by 60*2520. At most three stages defer division.
	scale := [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520}[high]
	var weights [10][10]int64
	for degree := 0; degree <= high; degree++ {
		coeff, den := powerSum(degree)
		for k := 0; k <= degree; k++ {
			weights[degree][k] = coeff[k] * (scale / den)
		}
	}

	acc := make(polynomial)
	var weight big.Int
	for k := high; k >= 0; k-- {
		for key, c := range p {
			w := weights[key>>shift][k]
			if w != 0 {
				acc.add(key&keep, new(big.Int).Mul(c, weight.SetInt64(w)))
			}
		}
		acc = multiply(acc, stop)
	}
	return acc, scale
}

// Solve sums a polynomial over the supplied triangular loop bounds.
func Solve(bounds [][]int64, expr *Expr) *big.Int {
	var terms [5][5]factor
	var counts [5]int
	var peaks [5]int64
	var zero powers
	for i, row := range bounds {
		// Nonnegative weights make all prefix maxima attainable together.
		// Stop i is at most 10^15 * 9^i by the geometric series.
		// Even at i=4 this is below 2^63, as are all partial sums.
		top := row[0]
		for j, c := range row[1:] {
			if c != 0 && peaks[j] != 0 {
				top += c * peaks[j]
				terms[i][counts[i]] = factor{variable(j), c}
				counts[i]++
			}
		}
		if top == 0 {
			return new(big.Int)
		}
		peaks[i] = top - 1
		if peaks[i] == 0 {
			// The variable is always zero. Keep its stop as a
			// multiplicity since some prefixes may have no iteration.
			zero |= variable(i)
		}
		if counts[i] != 0 && row[0] != 0 {
			terms[i][counts[i]] = factor{0, row[0]}
			counts[i]++
		}
	}

	p := expand(expr, zero)
	denominator := int64(1)
	var result *big.Int
	for i := len(bounds) - 1; i >= 0; {
		if len(p) == 0 {
			return new(big.Int)
		}
		if counts[i] == 0 {
			last := i
			for i >= 0 && counts[i] == 0 {
				i--
			}
			p = rectangle(p, bounds, i+1, last)
			if i < 0 {
				result = p[0]
			}
		} else if i == 1 {
			result = sumPair(p, bounds)
			break
		} else {
			var scale int64
			p, scale = dependent(p, i, terms[i][:counts[i]])
			denominator *= scale // at most 2520^3
			i--
		}
	}
	if result == nil {
		return new(big.Int)
	}
	if denominator != 1 {
		// All scale factors are common and the actual sum is integral.
		result.Quo(result, big.NewInt(denominator))
	}
	return result
}
