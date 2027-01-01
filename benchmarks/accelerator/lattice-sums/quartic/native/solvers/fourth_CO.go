package main

import (
	"math/big"
	"math/bits"
)

// The table holds sums of X^i Y^j in the same triangular order as the
// input. The slot for X^i Y^j is k*(k+1)/2+j where k = i+j.
// During descent X = 2*x+1 and Y = 2*y. These coordinates keep
// the row-to-column conversion sparse. Only the outermost call touches
// the potentially large offset and the coefficients.
type momentsCO struct {
	m                  [15]*big.Int
	degree, maxY, top  int
	u, v, slope, shift big.Int
}

func fourthCO(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	if n == 1 {
		y := new(big.Int).Div(b, big.NewInt(d))
		total.Set(c[14])
		for _, k := range [...]int{9, 5, 2, 0} {
			total.Mul(total, y).Add(total, c[k])
		}
		return total
	}

	// A pure x term never needs to raise the degree of the descent.
	var z momentsCO
	for k := 1; k <= 4; k++ {
		for j := 0; j <= k; j++ {
			if c[k*(k+1)/2+j].Sign() != 0 {
				z.top = k
				if j != 0 {
					z.degree = k
					z.maxY = max(z.maxY, j)
				}
			}
		}
	}
	if z.top == 0 {
		return total.Mul(c[0], big.NewInt(n))
	}
	var cells [15]big.Int
	for i := range z.m {
		z.m[i] = &cells[i]
	}
	if z.degree == 0 {
		z.axisCO(n, z.top, false)
	} else if b.IsInt64() {
		v := b.Int64()
		q, r := v/d, v%d
		if r < 0 {
			// A nonzero remainder implies d>=2, so q can be decremented.
			q--
			r += d
		}
		z.reduceCO(n, a, r, d, big.NewInt(q))
	} else {
		var whole, rem big.Int
		whole.DivMod(b, big.NewInt(d), &rem)
		z.reduceCO(n, a, rem.Int64(), d, &whole)
	}
	for i, weight := range c {
		if weight.Sign() != 0 {
			total.Add(total, z.u.Mul(weight, z.m[i]))
		}
	}
	return total
}

// The numerator is below d*n, so Div64 always has high word below d
// and returns a quotient below n. Never form this product in int64.
func heightCO(r, n, s, d int64) int64 {
	hi, lo := bits.Mul64(uint64(r), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(s), 0)
	hi += carry
	if hi == 0 {
		return int64(lo / uint64(d))
	}
	q, _ := bits.Div64(hi, lo, uint64(d))
	return int64(q)
}

// Write y = p*x + q +/- floor((r*x+s)/d), with 0 <= r <= d/2.
// Rounding the slope upwards reflects the residual via
// floor((s-r*x)/d) = -floor((r*x+d-1-s)/d).
func (z *momentsCO) reduceCO(n, a, b, d int64, whole *big.Int) {
	p, r := a/d, a%d
	q, s := int64(0), b
	odd := whole == nil
	top, limit := z.top, z.maxY
	if odd {
		// Inner calls carry a nonnegative prefix intercept. The outer
		// offset has already been split and b is just its remainder.
		q, s = b/d, b%d
		top, limit = z.degree, z.degree
	}
	if r < 0 {
		p--
		r += d
	}
	neg := 2*r > d || (2*r == d && p < 0)
	if neg {
		p++
		r, s = d-r, d-1-s
	}
	h := heightCO(r, n, s, d)
	if h == 1 {
		// The residual is one step function. Its nonzero powers all
		// use the same suffix, so avoid constructing a child table.
		z.stepCO(n, (d+r-1-s)/r, top, limit, odd, neg)
	} else {
		if h > 1 {
			// For each t below h, only x < L(t) miss level t+1.
			// L(t) = floor((d*t+d+r-1-s)/r). This at least halves the
			// denominator each time. No frame needs a private moment table.
			z.reduceCO(h, d, d+r-1-s, r, nil)
			z.prefixCO()
			if !odd {
				z.unscaleCO()
			}
		}
		z.axisCO(n, top, odd)
		if h > 1 {
			if odd {
				h *= 2
			}
			z.rectangleCO(h, limit, neg)
		}
	}
	if odd {
		// Each inner b is below 2*10^15, so 2*q-p fits in int64.
		whole = z.shift.SetInt64(2*q - p)
	}
	z.translateCO(p, whole, limit, h == 0)
}

func (z *momentsCO) stepCO(n, start int64, top, limit int, odd, neg bool) {
	z.axisCO(start, z.degree-1, odd)
	for i := 0; i < z.degree; i++ {
		z.m[(i+1)*(i+2)/2+1].Set(z.m[i*(i+1)/2])
	}
	z.axisCO(n, top, odd)
	for i := 0; i < z.degree; i++ {
		tail := z.m[(i+1)*(i+2)/2+1]
		tail.Sub(z.m[i*(i+1)/2], tail)
		// The j=1 slot holds the temporary suffix, so fill it last.
		for j := min(limit, z.degree-i); j > 0; j-- {
			dst := z.m[(i+j)*(i+j+1)/2+j]
			if odd {
				dst.Lsh(tail, uint(j))
			} else {
				dst.Set(tail)
			}
			if neg && j%2 != 0 {
				dst.Neg(dst)
			}
		}
	}
}

// Power sums along the horizontal axis. Odd moments use 1,3,...,2*n-1.
// Ordinary moments use 0,...,n-1. Every division here is exact.
func (z *momentsCO) axisCO(n int64, k int, odd bool) {
	m, t := z.m[:], &z.u
	m[0].SetInt64(n)
	if k == 0 {
		return
	}
	// Even the largest pre-division product is under 16*n^5 here.
	if n <= 2048 {
		var one, two, three, factor int64
		if odd {
			one = n * n
			two = n * (4*one - 1) / 3
			three = one * (2*one - 1)
			factor = 12*one - 7
		} else {
			one = n * (n - 1) / 2
			two = one * (2*n - 1) / 3
			three = one * one
			factor = 6*one - 1
		}
		m[1].SetInt64(one)
		if k >= 2 {
			m[3].SetInt64(two)
		}
		if k >= 3 {
			m[6].SetInt64(three)
		}
		if k >= 4 {
			m[10].SetInt64(two * factor / 5)
		}
		return
	}
	if odd {
		m[1].Mul(m[0], m[0])
		if k >= 2 {
			t.Lsh(m[1], 2).Sub(t, big.NewInt(1))
			m[3].Mul(m[0], t).Quo(m[3], big.NewInt(3))
		}
		if k >= 3 {
			t.Lsh(m[1], 1).Sub(t, big.NewInt(1))
			m[6].Mul(m[1], t)
		}
		if k >= 4 {
			t.Mul(m[1], big.NewInt(12)).Sub(t, big.NewInt(7))
			m[10].Mul(m[3], t).Quo(m[10], big.NewInt(5))
		}
		return
	}
	m[1].Mul(m[0], t.SetInt64(n-1)).Rsh(m[1], 1)
	if k >= 2 {
		m[3].Mul(m[1], t.SetInt64(2*n-1)).Quo(m[3], big.NewInt(3))
	}
	if k >= 3 {
		m[6].Mul(m[1], m[1])
	}
	if k >= 4 {
		t.Mul(m[1], big.NewInt(6)).Sub(t, big.NewInt(1))
		m[10].Mul(m[3], t).Quo(m[10], big.NewInt(5))
	}
}

// The child returns moments in T = 2*t+1 and V = 2*L(t).
// Replace them by the sums over t of the products of two factors.
//
// Horizontal sums over x < L for i=0..3:
//
//	V/2, V^2/4, (V^3-V)/6, (V^4-2*V^2)/8.
//
// Differences (2*t+2)^j-(2*t)^j for j=1..4:
//
//	2, 4*T, 6*T^2+2, 8*(T^3+T).
//
// Work downwards so lower degrees remain available. Swap pointers only.
func (z *momentsCO) prefixCO() {
	m, t := z.m[:], &z.u
	three := big.NewInt(3)
	if z.degree >= 4 {
		m[14].Sub(m[14], t.Lsh(m[5], 1)).Rsh(m[14], 2)
		m[11].Add(m[11], m[4]).Lsh(m[11], 2)
		m[13].Sub(m[13], m[4]).Quo(m[13], three).Lsh(m[13], 1)
		m[12].Mul(m[12], three).Add(m[12], m[5]).Rsh(m[12], 1)
		m[11], m[14] = m[14], m[11]
		m[12], m[13] = m[13], m[12]
	}
	if z.degree >= 3 {
		m[9].Sub(m[9], m[2]).Quo(m[9], three)
		m[7].Mul(m[7], three).Add(m[7], m[2])
		m[7], m[9] = m[9], m[7]
	}
	if z.degree >= 2 {
		m[5].Rsh(m[5], 1)
		m[4].Lsh(m[4], 1)
		m[4], m[5] = m[5], m[4]
	}
}

// The rectangle with constant height h contains all levels. Subtract
// the missing prefixes and reflect odd powers for a negative remainder.
func (z *momentsCO) rectangleCO(h int64, limit int, neg bool) {
	factor := z.slope.SetInt64(h)
	power := z.v.SetInt64(1)
	for j := 1; j <= limit; j++ {
		power.Mul(power, factor)
		for k := j; k <= z.degree; k++ {
			i := k - j
			dst := z.m[k*(k+1)/2+j]
			full := z.u.Mul(z.m[i*(i+1)/2], power)
			if neg && j%2 != 0 {
				dst.Sub(dst, full)
			} else {
				dst.Sub(full, dst)
			}
		}
	}
}

// Translate the mixed moments from X to X-1 via Pascal's rule, then
// divide each by 2^(i+j). The caller regenerates the pure x moments.
func (z *momentsCO) unscaleCO() {
	for pass := 1; pass < z.degree; pass++ {
		for k := z.degree; k > pass; k-- {
			for j := 1; j <= min(k-pass, z.maxY); j++ {
				i := k*(k+1)/2 + j
				z.m[i].Sub(z.m[i], z.m[i-k])
			}
		}
	}
	for k := 1; k <= z.degree; k++ {
		for j := 1; j <= min(k, z.maxY); j++ {
			v := z.m[k*(k+1)/2+j]
			v.Rsh(v, uint(k))
		}
	}
}

// For Y -> Y+p*X+q, repeated descending passes build the binomial
// coefficients. In grade k, moving one slot left replaces Y by X.
// Moving k+1 slots left removes Y. Each pass at power j adds p and q
// times those two moments from the previous pass, without overwriting
// either source first. With zero residual one ascending pass suffices
// because each power then follows by multiplying the preceding one.
func (z *momentsCO) translateCO(p int64, q *big.Int, limit int, affine bool) {
	if p == 0 && q.Sign() == 0 {
		return
	}
	z.slope.SetInt64(p)
	if affine {
		for j := 1; j <= limit; j++ {
			for k := j; k <= z.degree; k++ {
				i := k*(k+1)/2 + j
				dst := z.m[i]
				if p == 0 {
					dst.Mul(q, z.m[i-k-1])
				} else {
					dst.Mul(&z.slope, z.m[i-1])
					if q.Sign() != 0 {
						dst.Add(dst, z.u.Mul(q, z.m[i-k-1]))
					}
				}
			}
		}
		return
	}
	for pass := 1; pass <= limit; pass++ {
		for j := limit; j >= pass; j-- {
			z.rowCO(j, q)
		}
	}
}

func (z *momentsCO) rowCO(j int, q *big.Int) {
	for k := j; k <= z.degree; k++ {
		i := k*(k+1)/2 + j
		dst := z.m[i]
		if z.slope.Sign() != 0 {
			dst.Add(dst, z.u.Mul(&z.slope, z.m[i-1]))
		}
		if q.Sign() != 0 {
			dst.Add(dst, z.u.Mul(q, z.m[i-k-1]))
		}
	}
}
