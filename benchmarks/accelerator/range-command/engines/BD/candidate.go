package engine

import "math/big"

// Each four-bit digit is one index exponent. The total degree never
// exceeds ten, so key addition multiplies monomials without a carry.
type polynomial map[uint32]*big.Int

// An accumulator owns its coefficients. Published maps, including memoized
// subexpressions, are only ever read.
func (p polynomial) add(key uint32, value *big.Int) {
	if value.Sign() == 0 {
		return
	}
	if old := p[key]; old != nil {
		old.Add(old, value)
		if old.Sign() == 0 {
			delete(p, key)
		}
	} else {
		p[key] = new(big.Int).Set(value)
	}
}

func expand(e *Expr, fixed uint32, memo map[*Expr]polynomial) polynomial {
	if ready := memo[e]; ready != nil {
		return ready
	}
	out := make(polynomial)
	switch e.Op {
	case "int":
		if e.Value != 0 {
			out[0] = big.NewInt(e.Value)
		}
	case "var":
		if fixed&(1<<e.Index) == 0 {
			out[1<<(4*e.Index)] = big.NewInt(1)
		}
	default:
		l, r := expand(e.L, fixed, memo), expand(e.R, fixed, memo)
		var term big.Int
		if e.Op == "*" {
			for i, a := range l {
				for j, b := range r {
					out.add(i+j, term.Mul(a, b))
				}
			}
		} else {
			for i, a := range l {
				out.add(i, a)
			}
			for j, b := range r {
				if e.Op == "-" {
					b = term.Neg(b)
				}
				out.add(j, b)
			}
		}
	}
	memo[e] = out
	return out
}

// Row p contains a denominator, then coefficients of b through b^(p+1)
// for sum_{x=0}^{b-1} x^p. Each row vanishes at zero and its forward
// difference is x^p. No constant term is needed.
type sumsTable [10][11]int64

// A fixed stop can occur on several axes. Share its integer powers
// and its evaluated sums, constructing only the degrees actually used.
type moments struct {
	powers [10]*big.Int
	sums   [10]*big.Int
}

type fixedStops map[int64]*moments

func (cache fixedStops) at(b int64) *moments {
	if m := cache[b]; m != nil {
		return m
	}
	m := &moments{}
	m.powers[0] = big.NewInt(b)
	m.sums[0] = m.powers[0]
	cache[b] = m
	return m
}

func (m *moments) get(p int, table *sumsTable) *big.Int {
	if v := m.sums[p]; v != nil {
		return v
	}
	row := &table[p]
	var term, total big.Int
	for j := 0; j <= p; j++ {
		if m.powers[j] == nil {
			m.powers[j] = new(big.Int).Mul(m.powers[j-1], m.powers[0])
		}
		if c := row[j+1]; c != 0 {
			total.Add(&total, term.Mul(m.powers[j], big.NewInt(c)))
		}
	}
	m.sums[p] = new(big.Int).Quo(&total, big.NewInt(row[0]))
	return m.sums[p]
}

func constantSum(src polynomial, shift uint, m *moments, table *sumsTable) polynomial {
	out := make(polynomial)
	mask := uint32(1<<shift) - 1
	var term big.Int
	for key, coeff := range src {
		multiplier := m.get(int(key>>shift), table)
		out.add(key&mask, term.Mul(coeff, multiplier))
	}
	return out
}

// Add src times a linear form with the given constant and coefficients.
func addLinear(dst, src polynomial, stop []int64) {
	var term big.Int
	for col, c := range stop {
		if c == 0 {
			continue
		}
		var delta uint32
		if col > 0 {
			delta = 1 << (4 * (col - 1))
		}
		factor := big.NewInt(c)
		for key, v := range src {
			if c != 1 {
				v = term.Mul(v, factor)
			}
			dst.add(key+delta, v)
		}
	}
}

// Collect the coefficients of all powers of the same affine stop, then
// substitute it once using Horner's rule. Each layer feeds only the next.
func affineSum(src polynomial, shift uint, stop []int64, table *sumsTable) (polynomial, int64) {
	mask := uint32(1<<shift) - 1
	top := 0
	for key := range src {
		top = max(top, int(key>>shift))
	}
	if top == 0 {
		out := make(polynomial, len(src))
		addLinear(out, src, stop)
		return out, 1
	}
	scale := [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520}[top]
	var layers [11]polynomial
	var term big.Int
	for key, coeff := range src {
		p := int(key >> shift)
		row := &table[p]
		unit := scale / row[0]
		for j := 1; j <= p+1; j++ {
			f := row[j] * unit
			if f == 0 {
				continue
			}
			if layers[j] == nil {
				layers[j] = make(polynomial)
			}
			if f == 1 {
				layers[j].add(key&mask, coeff)
			} else {
				layers[j].add(key&mask, term.Mul(coeff, big.NewInt(f)))
			}
		}
	}
	for j := top + 1; j > 0; j-- {
		if len(layers[j]) == 0 {
			continue
		}
		if layers[j-1] == nil {
			layers[j-1] = make(polynomial)
		}
		addLinear(layers[j-1], layers[j], stop)
	}
	return layers[0], scale
}

// Solve sums exactly over the supplied nested, exclusive affine bounds.
func Solve(bounds [][]int64, expr *Expr) *big.Int {
	var rows [5][6]int64
	var dependent [5]bool
	var fixed uint32
	for i, stop := range bounds {
		rows[i][0] = stop[0]
		for j, c := range stop[1:] {
			if c != 0 && fixed&(1<<j) == 0 {
				rows[i][j+1] = c
				dependent[i] = true
			}
		}
		if !dependent[i] {
			if stop[0] == 0 {
				return new(big.Int)
			}
			if stop[0] == 1 {
				fixed |= 1 << i
			}
		}
	}
	table := sumsTable{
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
	p := expand(expr, fixed, make(map[*Expr]polynomial))
	cache := make(fixedStops)
	denominator := int64(1)
	for i := len(bounds) - 1; i > 0 && len(p) != 0; i-- {
		shift := uint(4 * i)
		if dependent[i] {
			var scale int64
			p, scale = affineSum(p, shift, rows[i][:i+1], &table)
			denominator *= scale // At most 2520^4.
		} else if b := rows[i][0]; b != 1 {
			p = constantSum(p, shift, cache.at(b), &table)
		}
	}
	result := new(big.Int)
	if len(p) == 0 {
		return result
	}
	// Only x[0] remains, so each key is just its exponent.
	if rows[0][0] == 1 {
		result.Set(p[0])
	} else {
		m := cache.at(rows[0][0])
		var term big.Int
		for exponent, coeff := range p {
			result.Add(result, term.Mul(coeff, m.get(int(exponent), &table)))
		}
	}
	if denominator > 1 {
		result.Quo(result, big.NewInt(denominator))
	}
	return result
}
