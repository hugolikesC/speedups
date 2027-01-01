package main

import (
	"math/big"
	"math/bits"
)

// d is positive. The remainder must be nonnegative even on the first step.
func divAN(a, d int64) (int64, int64) {
	q, r := a/d, a%d
	if r < 0 {
		q--
		r += d
	}
	return q, r
}

func heightAN(n, a, b, d int64) int64 {
	// After normalization 0 <= a,b < d, so the numerator is below
	// n*d <= 10^30 and the quotient is less than n <= 10^15.
	hi, lo := bits.Mul64(uint64(a), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	q, _ := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q)
}

// The following basis keeps the y terms integral under strip summation.
// p*y + 2*q*x*y + 6*r*x*x*y + s*y*y + 6*t*x*y*y + 2*u*y*y*y.
type polyAN struct{ p, q, r, s, t, u big.Int }

type workAN struct {
	power              [4]big.Int
	line               [3]big.Int
	m, w, factor, term big.Int
}

func (z *workAN) addAN(dst, value *big.Int, scale int64) {
	if scale != 0 && value.Sign() != 0 {
		dst.Add(dst, z.term.Mul(value, z.factor.SetInt64(scale)))
	}
}

func (z *workAN) powersAN(n int64, degree int) {
	x := &z.power
	x[0].SetInt64(n)
	if n <= 1000000 {
		// The product before division by three is below 10^18.
		tri := n * (n - 1) / 2
		x[1].SetInt64(tri)
		if degree >= 2 {
			x[2].SetInt64(tri * (2*n - 1) / 3)
		}
	} else {
		x[1].Mul(&x[0], z.factor.SetInt64(n-1))
		x[1].Rsh(&x[1], 1)
		if degree >= 2 {
			x[2].Mul(&x[1], z.factor.SetInt64(2*n-1))
			x[2].Quo(&x[2], big.NewInt(3))
		}
	}
	if degree == 3 {
		x[3].Mul(&x[1], &x[1])
	}
}

// Evaluate on the upper line y = k*x+g. After extracting y, at most
// three coefficients remain, each multiplied by a sum of x^i*y.
func (z *workAN) lineAN(total *big.Int, f *polyAN, degree int, k, g, sign int64) {
	if k == 0 && g == 0 {
		return
	}
	c := &z.line
	c[0].Set(&f.p)
	if degree >= 2 {
		c[1].Lsh(&f.q, 1)
		z.m.Set(&f.s)
		if degree == 3 {
			z.addAN(&z.m, &f.u, 2*g)
			z.w.Mul(&f.t, big.NewInt(6))
			z.addAN(&z.w, &f.u, 2*k)
			z.addAN(&c[1], &z.w, g)
			c[2].Mul(&f.r, big.NewInt(6))
			z.addAN(&c[2], &z.w, k)
		}
		z.addAN(&c[0], &z.m, g)
		z.addAN(&c[1], &z.m, k)
	}
	for i := 0; i < degree; i++ {
		if c[i].Sign() == 0 {
			continue
		}
		z.m.Mul(&z.power[i], z.factor.SetInt64(sign*g))
		z.addAN(&z.m, &z.power[i+1], sign*k)
		total.Add(total, z.w.Mul(&z.m, &c[i]))
	}
}

// Sum the change from y=k*x+v+j to y+1 over x in [0,L).
// The sums of 2*x and 6*x*x are L*(L-1) and L*(L-1)*(2*L-1).
// Write the result in the same basis, now in j and L.
func (z *workAN) stripAN(next, f *polyAN, degree int, k, v int64) {
	next.p.Set(&f.p)
	if degree == 1 {
		return
	}
	next.s.Set(&f.q)
	z.addAN(&next.s, &f.s, k)
	if degree == 2 {
		next.q.Set(&f.s)
		z.addAN(&next.p, &f.s, 2*v+1)
		next.p.Sub(&next.p, &next.s)
		return
	}
	next.r.Set(&f.u)
	next.t.Set(&f.t)
	z.addAN(&next.t, &f.u, k)
	next.u.Set(&f.r)
	z.addAN(&next.u, z.m.Add(&f.t, &next.t), k)
	z.addAN(&next.s, &next.t, 6*v)
	next.q.Set(&f.s)
	z.addAN(&next.q, &f.u, 6*v)
	z.addAN(&next.p, z.m.Add(&f.s, &next.q), v)
	z.addAN(&next.q, z.m.Sub(&f.u, &next.t), 3)
	next.p.Add(&next.p, &next.q).Sub(&next.p, &next.s)
	next.p.Add(&next.p, &next.u).Sub(&next.p, &f.u)
	z.addAN(&next.s, z.m.Sub(&next.t, &next.u), 3)
}

func solveAN(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if n <= 16 {
		// The numerator is at most 16*10^15 in magnitude. The endpoint
		// check bounds every y by monotonicity and the absolute sum by
		// 16*10*10^6*2048^3, below 2^63.
		first, _ := divAN(b, d)
		last, _ := divAN(a*(n-1)+b, d)
		if min(first, last) >= -2048 && max(first, last) <= 2048 {
			var total int64
			for x := int64(0); x < n; x++ {
				y, _ := divAN(a*x+b, d)
				total += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			}
			return big.NewInt(total)
		}
	}

	degree := 0
	switch {
	case c[7] != 0 || c[8] != 0 || c[9] != 0:
		degree = 3
	case c[4] != 0 || c[5] != 0:
		degree = 2
	case c[2] != 0:
		degree = 1
	}
	var z workAN
	total := new(big.Int)
	highest := max(1, degree)
	if c[6] != 0 {
		highest = 3
	} else if c[3] != 0 {
		highest = max(highest, 2)
	}
	z.powersAN(n, highest)
	// Scale the whole total by six once. Strip sums preserve that scale.
	for i, coeff := range [4]int64{c[0], c[1], c[3], c[6]} {
		z.addAN(total, &z.power[i], 6*coeff)
	}
	if degree == 0 {
		return total.Quo(total, big.NewInt(6))
	}
	f, next := new(polyAN), new(polyAN)
	f.p.SetInt64(6 * c[2])
	f.q.SetInt64(3 * c[4])
	f.r.SetInt64(c[7])
	f.s.SetInt64(6 * c[5])
	f.t.SetInt64(c[8])
	f.u.SetInt64(3 * c[9])

	// The new numerator coefficients are at most 2*d and the new
	// denominator never exceeds the previous one. Thus k,v and g
	// stay below 4*10^15 in magnitude, safe even when multiplied by six.
	sign := int64(1)
	for {
		v, off := divAN(b, d)
		if n == 1 {
			// Only j=0 remains. Evaluate the three pure powers of L=v.
			z.m.Set(&f.s)
			z.addAN(&z.m, &f.u, 2*v)
			z.w.Set(&f.p)
			z.addAN(&z.w, &z.m, v)
			z.addAN(total, &z.w, sign*v)
			break
		}
		k, rem := divAN(a, d)
		if rem*2 > d {
			// Negate y exactly, including ties, to halve the next divisor.
			k, rem = -k-1, d-rem
			v, off = -v, d-1-off
			f.p.Neg(&f.p)
			f.q.Neg(&f.q)
			f.r.Neg(&f.r)
			f.u.Neg(&f.u)
		}
		var h int64
		if rem != 0 {
			h = heightAN(n, rem, off, d)
		}
		z.lineAN(total, f, degree, k, v+h, sign)
		if h == 0 {
			break
		}
		z.stripAN(next, f, degree, k, v)
		// For strip j, the first index reaching level j+1 is
		// floor((d*j+d-off+rem-1)/rem). Positive h implies rem > 0.
		n, a, b, d = h, d, d-off+rem-1, rem
		f, next = next, f
		sign = -sign
		if n > 1 {
			z.powersAN(n, degree)
		}
	}
	return total.Quo(total, big.NewInt(6))
}
