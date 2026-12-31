// Package engine sums polynomials over nested, affine integer ranges.
package engine

import "math/big"

// Each exponent occupies four bits. Even after summation the total degree
// is at most ten, so multiplying monomials adds keys without a carry.
type polynomial map[uint32]*big.Int

type factor struct {
	key    uint32
	weight int64
}

// take transfers ownership of v. Each map entry owns its coefficient.
func (p polynomial) take(key uint32, v *big.Int) {
	if prior := p[key]; prior != nil {
		prior.Add(prior, v)
		if prior.Sign() == 0 {
			delete(p, key)
		}
	} else {
		p[key] = v
	}
}

// addProduct keeps both operands intact. Scratch is never placed in p.
func (p polynomial) addProduct(key uint32, x, y, scratch *big.Int) {
	if prior := p[key]; prior != nil {
		prior.Add(prior, scratch.Mul(x, y))
		if prior.Sign() == 0 {
			delete(p, key)
		}
	} else {
		p[key] = new(big.Int).Mul(x, y)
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
	left := expand(e.L, fixed)
	if e.Op == "*" && len(left) == 0 {
		return nil
	}
	right := expand(e.R, fixed)
	if e.Op != "*" {
		if e.Op == "-" {
			for _, value := range right {
				value.Neg(value)
			}
		}
		if len(left) < len(right) {
			left, right = right, left
		}
		for key, value := range right {
			left.take(key, value)
		}
		return left
	}
	if len(right) == 0 {
		return nil
	}
	if len(left) > len(right) {
		left, right = right, left
	}
	if len(left) == 1 && left[0] != nil {
		for _, v := range right {
			v.Mul(v, left[0])
		}
		return right
	}
	out := make(polynomial, len(right))
	var scratch big.Int
	for k, a := range left {
		for j, b := range right {
			out.addProduct(k+j, a, b, &scratch)
		}
	}
	return out
}

// timesBound consumes p. A single factor cannot collide with another term,
// so that path can transfer the original big integers without copying.
func timesBound(p polynomial, line []factor) polynomial {
	var multiplier, scratch big.Int
	if len(line) == 1 {
		f := line[0]
		if f.weight != 1 {
			multiplier.SetInt64(f.weight)
			for _, v := range p {
				v.Mul(v, &multiplier)
			}
		}
		if f.key == 0 {
			return p
		}
		out := make(polynomial, len(p))
		for key, v := range p {
			out[key+f.key] = v
		}
		return out
	}
	out := make(polynomial, len(p)+len(line)-1)
	for _, f := range line {
		multiplier.SetInt64(f.weight)
		for key, v := range p {
			out.addProduct(key+f.key, v, &multiplier, &scratch)
		}
	}
	return out
}

const denominator int64 = 2520

// Row k, column j holds 2520 times the coefficient of b^(j+1)
// in the sum of x^k for 0 <= x < b.
type powerTable [10][10]int16

func powers() powerTable {
	return powerTable{
		{2520},
		{-1260, 1260},
		{420, -1260, 840},
		{0, 630, -1260, 630},
		{-84, 0, 840, -1260, 504},
		{0, -210, 0, 1050, -1260, 420},
		{60, 0, -420, 0, 1260, -1260, 360},
		{0, 210, 0, -735, 0, 1470, -1260, 315},
		{-84, 0, 560, 0, -1176, 0, 1680, -1260, 280},
		{0, -378, 0, 1260, 0, -1764, 0, 1890, -1260, 252},
	}
}

// A constant stop b >= 2 gives a positive integer for every power.
// Only powers actually present in the input are calculated.
func sumConstant(p polynomial, shift uint, b int64, table *powerTable) polynomial {
	var moments [10]big.Int
	moments[0].SetInt64(b)
	var tmp big.Int
	out := make(polynomial)
	mask := (uint32(1) << shift) - 1
	for key, v := range p {
		k := int(key >> shift)
		m := &moments[k]
		if m.Sign() == 0 {
			if k == 1 {
				m.Mul(&moments[0], tmp.SetInt64(b-1))
				m.Rsh(m, 1)
			} else {
				for j := k; j >= 0; j-- {
					if c := table[k][j]; c != 0 {
						m.Add(m, tmp.SetInt64(int64(c)))
					}
					m.Mul(m, &moments[0])
				}
				m.Quo(m, tmp.SetInt64(denominator))
			}
		}
		out.take(key&mask, v.Mul(v, m))
	}
	return out
}

// For each column, combine all contributions before multiplying by the
// affine stop. This is Horner's rule applied to the entire polynomial.
func sumDependent(p polynomial, shift uint, line []factor, table *powerTable) (polynomial, int64) {
	top := 0
	for key := range p {
		if k := int(key >> shift); k > top {
			top = k
		}
	}
	if top == 0 {
		return timesBound(p, line), 1
	}
	mask := (uint32(1) << shift) - 1
	out := make(polynomial)
	var scale, scratch big.Int
	for j := top; j >= 0; j-- {
		for key, value := range p {
			if c := table[key>>shift][j]; c != 0 {
				out.addProduct(key&mask, value, scale.SetInt64(int64(c)), &scratch)
			}
		}
		out = timesBound(out, line)
	}
	return out, denominator
}

// The outermost stop is a number. Combine all remaining coefficients in
// one scalar accumulator, with a shorter path for affine summands.
func finish(p polynomial, n, divisor int64, table *powerTable) *big.Int {
	if len(p) == 0 {
		return new(big.Int)
	}
	var coefficients [10]*big.Int
	top := 0
	for key, v := range p {
		coefficients[key] = v
		if int(key) > top {
			top = int(key)
		}
	}
	end := big.NewInt(n)
	var result *big.Int
	switch top {
	case 0:
		result = coefficients[0]
		if n != 1 {
			result.Mul(result, end)
		}
	case 1:
		// Sum of a*x+b is n*((n-1)*a+2*b)/2.
		result = coefficients[1]
		result.Mul(result, big.NewInt(n-1))
		if b := coefficients[0]; b != nil {
			result.Add(result, b.Lsh(b, 1))
		}
		result.Mul(result, end)
		divisor *= 2
	default:
		result = new(big.Int)
		var scale, part big.Int
		for j := top; j >= 0; j-- {
			for k := j; k <= top; k++ {
				if c := table[k][j]; c != 0 && coefficients[k] != nil {
					part.Mul(coefficients[k], scale.SetInt64(int64(c)))
					result.Add(result, &part)
				}
			}
			result.Mul(result, end)
		}
		divisor *= denominator
	}
	if divisor != 1 {
		result.Quo(result, big.NewInt(divisor))
	}
	return result
}

// Solve returns the complete signed sum with no state retained between calls.
func Solve(bounds [][]int64, expr *Expr) *big.Int {
	var lines [5][5]factor
	var sizes [5]int
	var fixed uint32
	for i, row := range bounds {
		for j, weight := range row {
			if weight == 0 {
				continue
			}
			var key uint32
			if j > 0 {
				key = uint32(1) << (4 * (j - 1))
				if key&fixed != 0 {
					continue
				}
			}
			lines[i][sizes[i]] = factor{key, weight}
			sizes[i]++
		}
		if sizes[i] == 0 {
			return new(big.Int)
		}
		if sizes[i] == 1 && lines[i][0].key == 0 && lines[i][0].weight == 1 {
			fixed |= uint32(1) << (4 * i)
		}
	}

	p := expand(expr, fixed)
	table := powers()
	divisor := int64(1)
	for i := len(bounds) - 1; i > 0; i-- {
		if len(p) == 0 {
			return new(big.Int)
		}
		shift := uint(4 * i)
		if fixed&(uint32(1)<<shift) != 0 {
			continue
		}
		line := lines[i][:sizes[i]]
		if len(line) == 1 && line[0].key == 0 {
			p = sumConstant(p, shift, line[0].weight, &table)
		} else {
			var scale int64
			p, scale = sumDependent(p, shift, line, &table)
			divisor *= scale
		}
	}
	// Even with the final sum the divisor is at most 2520^5 < 2^57.
	return finish(p, bounds[0][0], divisor, &table)
}
