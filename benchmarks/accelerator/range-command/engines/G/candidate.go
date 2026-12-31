package engine

import "math/big"

// Each exponent fits in four bits. Even after summing an index the total
// degree is at most ten, so adding keys cannot carry between variables.
type polynomial map[uint32]*big.Int

type linearTerm struct {
	key   uint32
	value int64
}

type stop struct {
	terms [5]linearTerm
	count int
}

// merge takes ownership of x. Every live map entry owns its coefficient.
func merge(dst polynomial, key uint32, x *big.Int) {
	if old := dst[key]; old != nil {
		old.Add(old, x)
		if old.Sign() == 0 {
			delete(dst, key)
		}
	} else if x.Sign() != 0 {
		dst[key] = x
	}
}

// scaled adds c*x without changing x. The scratch integer never enters dst.
func scaled(dst polynomial, key uint32, x *big.Int, c int64, scratch *big.Int) {
	if c == 0 {
		return
	}
	if old := dst[key]; old != nil {
		switch c {
		case 1:
			old.Add(old, x)
		case -1:
			old.Sub(old, x)
		default:
			scratch.SetInt64(c)
			scratch.Mul(scratch, x)
			old.Add(old, scratch)
		}
		if old.Sign() == 0 {
			delete(dst, key)
		}
		return
	}
	v := new(big.Int)
	switch c {
	case 1:
		v.Set(x)
	case -1:
		v.Neg(x)
	default:
		v.SetInt64(c)
		v.Mul(v, x)
	}
	dst[key] = v
}

func expand(e *Expr, zeros uint32) polynomial {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return polynomial{0: big.NewInt(e.Value)}
	case "var":
		key := uint32(1) << (4 * e.Index)
		if zeros&key != 0 {
			return nil
		}
		return polynomial{key: big.NewInt(1)}
	}
	left := expand(e.L, zeros)
	if e.Op == "*" && len(left) == 0 {
		return nil
	}
	right := expand(e.R, zeros)
	if e.Op != "*" {
		if len(left) == 0 {
			if e.Op == "-" {
				for _, x := range right {
					x.Neg(x)
				}
			}
			return right
		}
		for k, x := range right {
			if e.Op == "-" {
				x.Neg(x)
			}
			merge(left, k, x)
		}
		return left
	}
	if len(right) == 0 {
		return nil
	}
	// Multiplication by a single term is an injective shift of the keys.
	if len(left) > len(right) {
		left, right = right, left
	}
	if len(left) == 1 {
		for k, x := range left {
			if k == 0 {
				for _, y := range right {
					y.Mul(y, x)
				}
				return right
			}
			out := make(polynomial, len(right))
			for j, y := range right {
				out[k+j] = y.Mul(y, x)
			}
			return out
		}
	}
	out := make(polynomial)
	var tmp big.Int
	for k, x := range left {
		for j, y := range right {
			if old := out[k+j]; old != nil {
				tmp.Mul(x, y)
				old.Add(old, &tmp)
				if old.Sign() == 0 {
					delete(out, k+j)
				}
			} else {
				out[k+j] = new(big.Int).Mul(x, y)
			}
		}
	}
	return out
}

// For constant stops compute ordinary integer power sums once per exponent.
// Telescoping (x+1)^(p+1)-x^(p+1) isolates (p+1) times the p-th sum.
func fixed(src polynomial, shift uint, maxPower int, n int64) polynomial {
	var sums [10]big.Int
	sums[0].SetInt64(n)
	if maxPower == 0 {
		for _, x := range src {
			x.Mul(x, &sums[0])
		}
		return src
	}
	var power, tmp big.Int
	power.Set(&sums[0])
	for p := 1; p <= maxPower; p++ {
		power.Mul(&power, &sums[0])
		row := &sums[p]
		row.Sub(&power, &sums[0])
		choose := int64(p + 1)
		for j := 1; j < p; j++ {
			tmp.SetInt64(choose)
			tmp.Mul(&tmp, &sums[j])
			row.Sub(row, &tmp)
			choose = choose * int64(p+1-j) / int64(j+1)
		}
		row.Quo(row, tmp.SetInt64(int64(p+1)))
	}
	mask := (uint32(1) << shift) - 1
	out := make(polynomial)
	for k, x := range src {
		x.Mul(x, &sums[k>>shift])
		merge(out, k&mask, x)
	}
	return out
}

// For symbolic stops use the same recurrence on coefficient rows. The
// falling factorial expansion of x^p gives divisors 1 through p+1 after
// summation. Their LCM clears all rows, including intermediate rows.
// A falling factorial of order k+1 has coefficient norm (k+1)!.
// After division by k+1 this leaves k! times the corresponding
// Stirling number. Summed over k these count ordered partitions,
// bounded by p!*2^p via permutations with cuts. Thus each scaled
// row has coefficient norm at most D*p!*2^p.
// The recurrence adds at most another factor 2^10, safely within int64.
func sumRows(maxPower int, rows *[10][11]int64) int64 {
	d := [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520}[maxPower]
	for p := 0; p <= maxPower; p++ {
		row := &rows[p]
		row[p+1] = d
		choose := int64(1)
		for j := 0; j < p; j++ {
			for k := 1; k <= j+1; k++ {
				row[k] -= choose * rows[j][k]
			}
			choose = choose * int64(p+1-j) / int64(j+1)
		}
		for k := 1; k <= p+1; k++ {
			row[k] /= int64(p + 1)
		}
	}
	return d
}

// Multiply by the whole stop using only its nonzero terms. Consume src.
func timesStop(src polynomial, b *stop) polynomial {
	if len(src) == 0 {
		return src
	}
	out := make(polynomial, len(src))
	// Compute all but one contribution before consuming each coefficient.
	// The last contribution can transfer its existing big.Int into out.
	first := b.terms[0]
	var factor, tmp big.Int
	if first.value != 1 {
		factor.SetInt64(first.value)
	}
	for k, x := range src {
		for _, t := range b.terms[1:b.count] {
			scaled(out, k+t.key, x, t.value, &tmp)
		}
		if first.value != 1 {
			x.Mul(x, &factor)
		}
		if b.count == 1 {
			out[k+first.key] = x
		} else {
			merge(out, k+first.key, x)
		}
	}
	return out
}

// Group the transformed terms by power of the affine stop. Horner's rule
// shares all multiplications by the stop across the input monomials.
func dependent(src polynomial, shift uint, maxPower int, b *stop, denom *int64) polynomial {
	if maxPower == 0 {
		return timesStop(src, b)
	}
	var rows [10][11]int64
	*denom *= sumRows(maxPower, &rows)
	mask := (uint32(1) << shift) - 1
	acc := make(polynomial)
	var tmp big.Int
	for j := maxPower + 1; j > 0; j-- {
		for k, x := range src {
			scaled(acc, k&mask, x, rows[k>>shift][j], &tmp)
		}
		// Every power sum vanishes at stop zero, so there is no j=0 row.
		acc = timesStop(acc, b)
	}
	return acc
}

// Solve evaluates the aggregate without iterating over the input ranges.
func Solve(bounds [][]int64, expr *Expr) *big.Int {
	var stops [5]stop
	var zeros uint32
	for i, bound := range bounds {
		b := &stops[i]
		if bound[0] != 0 {
			b.terms[0] = linearTerm{0, bound[0]}
			b.count++
		}
		for j, a := range bound[1:] {
			key := uint32(1) << (4 * j)
			if a != 0 && zeros&key == 0 {
				b.terms[b.count] = linearTerm{key, a}
				b.count++
			}
		}
		if b.count == 0 {
			return new(big.Int)
		}
		if b.count == 1 && b.terms[0].key == 0 && b.terms[0].value == 1 {
			zeros |= uint32(1) << (4 * i)
		}
	}

	src := expand(expr, zeros)
	// Even five factors of 2520 have product below 2^57.
	denominator := int64(1)
	for i := len(bounds) - 1; i >= 0; i-- {
		if len(src) == 0 {
			return new(big.Int)
		}
		shift := uint(4 * i)
		if zeros&(uint32(1)<<shift) != 0 {
			continue
		}
		maxPower := 0
		for k := range src {
			if p := int(k >> shift); p > maxPower {
				maxPower = p
			}
		}
		b := &stops[i]
		if b.count == 1 && b.terms[0].key == 0 {
			src = fixed(src, shift, maxPower, b.terms[0].value)
		} else {
			src = dependent(src, shift, maxPower, b, &denominator)
		}
	}
	result := src[0]
	if result == nil {
		return new(big.Int)
	}
	if denominator != 1 {
		result.Quo(result, big.NewInt(denominator))
	}
	return result
}
