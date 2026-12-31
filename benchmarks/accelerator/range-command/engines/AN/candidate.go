package engine

import "math/big"

// A monomial uses four bits per exponent, starting with the outermost
// variable. Total degree never exceeds ten, so adding keys cannot carry.
type polynomial map[uint32]*big.Int

// take consumes v. Each live coefficient has just one owner.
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

func scale(dst, x *big.Int, n int64) *big.Int {
	switch n {
	case 1:
		return dst.Set(x)
	case -1:
		return dst.Neg(x)
	case 2:
		return dst.Lsh(x, 1)
	default:
		return dst.Mul(x, big.NewInt(n))
	}
}

// addScaled borrows x. A collision can reuse the existing coefficient.
func (p polynomial) addScaled(key uint32, x *big.Int, n int64) {
	if n == 0 {
		return
	}
	z := p[key]
	if z == nil {
		p[key] = scale(new(big.Int), x, n)
		return
	}
	switch n {
	case 1:
		z.Add(z, x)
	case -1:
		z.Sub(z, x)
	default:
		var t big.Int
		z.Add(z, scale(&t, x, n))
	}
	if z.Sign() == 0 {
		delete(p, key)
	}
}

func expand(e *Expr, zero [5]bool) polynomial {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return polynomial{0: big.NewInt(e.Value)}
	case "var":
		if zero[e.Index] {
			return nil
		}
		return polynomial{1 << (4 * e.Index): big.NewInt(1)}
	case "*":
		// A literal can scale the other operand's owned coefficients.
		factor, arg := e.L, e.R
		if factor.Op != "int" {
			factor, arg = arg, factor
		}
		if factor.Op == "int" {
			if factor.Value == 0 {
				return nil
			}
			p := expand(arg, zero)
			if factor.Value != 1 {
				for _, v := range p {
					scale(v, v, factor.Value)
				}
			}
			return p
		}
	}
	left := expand(e.L, zero)
	if e.Op == "*" && len(left) == 0 {
		return nil
	}
	right := expand(e.R, zero)
	if e.Op == "*" {
		if len(right) == 0 {
			return nil
		}
		out := make(polynomial)
		for k, x := range left {
			for h, y := range right {
				out.take(k+h, new(big.Int).Mul(x, y))
			}
		}
		return out
	}
	if e.Op == "-" {
		for _, v := range right {
			v.Neg(v)
		}
	}
	if len(left) == 0 {
		return right
	}
	for k, v := range right {
		left.take(k, v)
	}
	return left
}

type affine struct {
	offset int64
	count  int
	powers [4]uint32
	coeffs [4]int64
}

// Multiply by (bound - j). At j equal to the offset the constant vanishes.
// The last variable term takes ownership after all other terms have read v.
func (b *affine) multiply(p polynomial, j int) polynomial {
	constant := b.offset - int64(j)
	last := b.count - 1
	out := make(polynomial, len(p))
	for k, v := range p {
		if constant != 0 {
			out.addScaled(k, v, constant)
		}
		for i := 0; i < last; i++ {
			out.addScaled(k+b.powers[i], v, b.coeffs[i])
		}
		out.take(k+b.powers[last], scale(v, v, b.coeffs[last]))
	}
	return out
}

// S[k][j] expands x^k into falling factorials of order j. The largest
// entry through k = 9 is 7770. Build only the orders seen in this call.
type stirling struct {
	order int
	s     [10][10]int64
}

func (s *stirling) extend(degree int) {
	for s.order < degree {
		s.order++
		k := s.order
		for j := 1; j <= k; j++ {
			s.s[k][j] = s.s[k-1][j-1] + int64(j)*s.s[k-1][j]
		}
	}
}

// For fixed n, sum each power once. The sum of (x)_j over [0,n) is
// (n)_(j+1)/(j+1), an integer. At n = 2 every positive power sums to 1.
func fixed(p polynomial, n int64, shift uint, degree int, s *stirling) polynomial {
	if degree == 0 {
		for _, v := range p {
			scale(v, v, n)
		}
		return p
	}
	var sums [10]big.Int
	if n > 2 {
		s.extend(degree)
		var falling, block, term big.Int
		falling.SetInt64(n)
		for j := 1; j <= degree && int64(j) < n; j++ {
			scale(&falling, &falling, n-int64(j))
			block.Quo(&falling, big.NewInt(int64(j+1)))
			for k := j; k <= degree; k++ {
				sums[k].Add(&sums[k], scale(&term, &block, s.s[k][j]))
			}
		}
	}
	mask := (uint32(1) << shift) - 1
	out := make(polynomial)
	for key, v := range p {
		k := key >> shift
		if k == 0 {
			scale(v, v, n)
		} else if n > 2 {
			v.Mul(v, &sums[k])
		}
		out.take(key&mask, v)
	}
	return out
}

// Evaluate the combined falling-factorial sum by descending Horner steps.
// At step j, add the coefficient of (x)_j divided by j+1, then multiply
// by (bound-j). One common scale keeps every coefficient integral.
func dependent(p polynomial, b *affine, shift uint, degree int, s *stirling) (polynomial, int64) {
	if degree == 0 {
		return b.multiply(p, 0), 1
	}
	s.extend(degree)
	lcm := [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520}[degree]
	mask := (uint32(1) << shift) - 1
	out := make(polynomial)
	for j := degree; j >= 0; j-- {
		factor := lcm / int64(j+1)
		for k, v := range p {
			weight := s.s[k>>shift][j] * factor
			out.addScaled(k&mask, v, weight)
		}
		out = b.multiply(out, j)
	}
	return out, lcm
}

// Solve totals expr over the nested, exclusive affine bounds.
func Solve(bounds [][]int64, expr *Expr) *big.Int {
	var plan [5]affine
	var zero [5]bool
	for i, row := range bounds {
		b := &plan[i]
		b.offset = row[0]
		for j, coeff := range row[1:] {
			if coeff != 0 && !zero[j] {
				b.powers[b.count] = 1 << (4 * j)
				b.coeffs[b.count] = coeff
				b.count++
			}
		}
		if b.count == 0 {
			if b.offset == 0 {
				return new(big.Int)
			}
			zero[i] = b.offset == 1
		}
	}

	p := expand(expr, zero)
	var s stirling
	s.s[0][0] = 1
	denominator := int64(1)
	for i := len(bounds) - 1; i >= 0; i-- {
		if len(p) == 0 {
			return new(big.Int)
		}
		if zero[i] {
			continue
		}
		shift := uint(4 * i)
		degree := 0
		for k := range p {
			degree = max(degree, int(k>>shift))
		}
		b := &plan[i]
		if b.count == 0 {
			p = fixed(p, b.offset, shift, degree, &s)
		} else {
			var factor int64
			p, factor = dependent(p, b, shift, degree, &s)
			// The outermost row is fixed, so at most four factors of 2520.
			denominator *= factor
		}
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
