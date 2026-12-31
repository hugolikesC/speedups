package engine

import "math/big"

// One nibble per exponent. Total degree never exceeds ten, so key
// addition multiplies monomials without a carry between variables.
type polynomial map[uint32]*big.Int

type direction struct {
	key   uint32
	slope int64
}

type stop struct {
	offset int64
	parts  [4]direction
	count  int
}

type algebra struct {
	fixed    [5]bool // an index with a constant stop of one can only be zero
	stirling [10][10]int64
	known    int
	scratch  big.Int
}

// All coefficients belong to one map entry. Never store a pointer to
// scratch or to an operand that an enclosing expression can still use.
func (w *algebra) addProduct(dst polynomial, key uint32, x, y *big.Int) {
	if old := dst[key]; old != nil {
		old.Add(old, w.scratch.Mul(x, y))
		if old.Sign() == 0 {
			delete(dst, key)
		}
	} else {
		dst[key] = new(big.Int).Mul(x, y)
	}
}

// Accumulate scale times a monomial times e. Leaf factors and sums can
// pass straight through without introducing intermediate polynomials.
func (w *algebra) collect(dst polynomial, e *Expr, key uint32, scale *big.Int) {
	switch e.Op {
	case "int":
		if e.Value != 0 {
			w.addProduct(dst, key, scale, big.NewInt(e.Value))
		}
	case "var":
		if !w.fixed[e.Index] {
			w.addProduct(dst, key+(1<<(4*e.Index)), scale, big.NewInt(1))
		}
	case "+", "-":
		w.collect(dst, e.L, key, scale)
		if e.Op == "-" {
			var negative big.Int
			w.collect(dst, e.R, key, negative.Neg(scale))
		} else {
			w.collect(dst, e.R, key, scale)
		}
	case "*":
		a, b := e.L, e.R
		if a.Op != "int" && a.Op != "var" {
			a, b = b, a
		}
		switch a.Op {
		case "int":
			if a.Value != 0 {
				var scaled big.Int
				w.collect(dst, b, key, scaled.Mul(scale, big.NewInt(a.Value)))
			}
		case "var":
			if !w.fixed[a.Index] {
				w.collect(dst, b, key+(1<<(4*a.Index)), scale)
			}
		default:
			left, right := make(polynomial), make(polynomial)
			w.collect(left, a, key, scale)
			if len(left) == 0 {
				return
			}
			w.collect(right, b, 0, big.NewInt(1))
			for i, x := range left {
				for j, y := range right {
					w.addProduct(dst, i+j, x, y)
				}
			}
		}
	}
}

// Multiply by an affine factor, consuming p. The last direction can
// reuse p's coefficients after all its other contributions are made.
func (w *algebra) linear(p polynomial, offset int64, parts []direction) polynomial {
	if len(parts) == 0 {
		if offset == 0 {
			return nil
		}
		if offset != 1 {
			multiplier := big.NewInt(offset)
			for _, v := range p {
				v.Mul(v, multiplier)
			}
		}
		return p
	}
	dst := make(polynomial, len(p))
	last := parts[len(parts)-1]
	for key, v := range p {
		if offset != 0 {
			w.addProduct(dst, key, v, big.NewInt(offset))
		}
		for _, part := range parts[:len(parts)-1] {
			w.addProduct(dst, key+part.key, v, big.NewInt(part.slope))
		}
		if last.slope != 1 {
			v.Mul(v, big.NewInt(last.slope))
		}
		target := key + last.key
		if old := dst[target]; old != nil {
			old.Add(old, v)
			if old.Sign() == 0 {
				delete(dst, target)
			}
		} else {
			dst[target] = v
		}
	}
	return dst
}

// S(p,k) counts partitions into k blocks. For p <= 9, even after
// scaling each weight is bounded by 9^9 * 2520 < 2^40.
func (w *algebra) extend(degree int) {
	for p := w.known + 1; p <= degree; p++ {
		for k := 1; k <= p; k++ {
			w.stirling[p][k] = w.stirling[p-1][k-1] + int64(k)*w.stirling[p-1][k]
		}
	}
	if degree > w.known {
		w.known = degree
	}
}

// Sum x^p over 0 <= x < B by substituting
// sum_k S(p,k) B(B-1)...(B-k)/(k+1). Use descending Horner steps
// to share each affine multiplication across all powers of x.
func (w *algebra) eliminate(p polynomial, index int, b *stop) (polynomial, int64) {
	shift := 4 * index
	mask := uint32(1<<shift) - 1
	degree := 0
	for key := range p {
		degree = max(degree, int(key>>shift))
	}
	parts := b.parts[:b.count]
	if degree == 0 {
		return w.linear(p, b.offset, parts), 1
	}
	w.extend(degree)
	// A constant stop B kills every falling product with k >= B.
	top := degree
	if len(parts) == 0 && b.offset <= int64(degree) {
		top = int(b.offset) - 1
	}
	// lcm(1,...,top+1)
	scale := [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520}[top]
	out := make(polynomial)
	for k := top; k >= 0; k-- {
		factor := scale / int64(k+1)
		for key, v := range p {
			weight := w.stirling[key>>shift][k] * factor
			if weight != 0 {
				w.addProduct(out, key&mask, v, big.NewInt(weight))
			}
		}
		out = w.linear(out, b.offset-int64(k), parts)
	}
	return out, scale
}

// Solve returns the exact signed sum over the nested half-open ranges.
func Solve(bounds [][]int64, expr *Expr) *big.Int {
	var w algebra
	var stops [5]stop
	for i, row := range bounds {
		b := &stops[i]
		b.offset = row[0]
		for j, slope := range row[1:] {
			if slope != 0 && !w.fixed[j] {
				b.parts[b.count] = direction{1 << (4 * j), slope}
				b.count++
			}
		}
		if b.count == 0 {
			if b.offset == 0 {
				return new(big.Int)
			}
			w.fixed[i] = b.offset == 1
		}
	}
	p := make(polynomial)
	w.collect(p, expr, 0, big.NewInt(1))
	w.stirling[0][0] = 1
	denominator := int64(1)
	for i := len(bounds) - 1; i >= 0 && len(p) != 0; i-- {
		if !w.fixed[i] {
			var scale int64
			p, scale = w.eliminate(p, i, &stops[i])
			denominator *= scale // at most 2520^5 < 2^57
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
