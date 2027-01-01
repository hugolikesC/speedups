package main

import (
	"math/big"
	"math/bits"
)

// The first edge uses the ten terms of P containing y, divided by y.
// Below it we carry the cubic F(x,j) = P(x,j+1)-P(x,j). In either case
// the coefficient order is 1,x,x²,x³, j,xj,x²j, j²,xj², j³.
// Each call owns its temporaries and reuses them across reductions.
type workAN struct {
	moment              [5]big.Int
	high                [2]big.Int
	mid                 [3]big.Int
	k, tmp, t, v, shift big.Int
}

func (w *workAN) addAN(out, a, b *big.Int) {
	if a.Sign() != 0 && b.Sign() != 0 {
		out.Add(out, w.tmp.Mul(a, b))
	}
}

// Store 15 times each power sum to avoid division by three and five.
// Only 15*n and 2*n-1 need fixed-width products, both below 2^54.
func (w *workAN) powersAN(n int64) {
	s := &w.moment
	t := w.t.SetInt64(n)
	t.Mul(t, w.k.SetInt64(n-1)).Rsh(t, 1)
	s[0].SetInt64(15 * n)
	s[1].Mul(t, w.k.SetInt64(15))
	s[2].Mul(t, w.k.SetInt64(2*n-1))
	s[3].Mul(&s[1], t)
	f := w.v.Mul(t, w.k.SetInt64(6))
	f.Sub(f, w.k.SetInt64(1))
	s[4].Mul(&s[2], f)
	s[2].Mul(&s[2], w.k.SetInt64(5))
}

// Evaluate the sum at T=u*x+r by polynomial substitution. The first
// pass uses P directly. Later passes use the discrete primitive of F.
// For F=A(x)+j*B(x)+j²*C(x)+j³*D, twelve times that primitive is
// T*(12A+(T-1)*(6B-2C+T*(4C+3*(T-1)*D))). This polynomial identity
// also holds for negative T, with sums interpreted as oriented prefixes.
func (w *workAN) edgeAN(out *big.Int, p [10]*big.Int, u, r *big.Int, first bool) {
	if u.Sign() == 0 && r.Sign() == 0 {
		return
	}
	h0, h1 := &w.high[0], &w.high[1]
	e := &w.mid
	outer := r
	if first {
		h0.Set(p[7])
		h1.Set(p[8])
		w.addAN(h0, r, p[9])
		w.addAN(h1, u, p[9])
		for i := 0; i < 3; i++ {
			e[i].Set(p[i+4])
		}
	} else {
		outer = w.shift.Sub(r, w.k.SetInt64(1))
		h0.Lsh(p[7], 2)
		h1.Lsh(p[8], 2)
		j := w.t.Mul(p[9], w.k.SetInt64(3))
		w.addAN(h0, outer, j)
		w.addAN(h1, u, j)
		for i := 0; i < 3; i++ {
			e[i].Mul(p[i+4], w.k.SetInt64(6))
			if i < 2 {
				e[i].Sub(&e[i], w.tmp.Lsh(p[i+7], 1))
			}
		}
	}
	w.addAN(&e[0], r, h0)
	w.addAN(&e[1], u, h0)
	w.addAN(&e[1], r, h1)
	w.addAN(&e[2], u, h1)
	// Factor T out of the quartic. Sum each x^i*T by dotting with
	// two neighbouring moments. The pure x terms were counted once.
	for i := 0; i < 4; i++ {
		coeff := &w.t
		if first {
			coeff.Set(p[i])
		} else {
			coeff.Mul(p[i], w.k.SetInt64(12))
		}
		if i < 3 {
			w.addAN(coeff, outer, &e[i])
		}
		if i > 0 {
			w.addAN(coeff, u, &e[i-1])
		}
		if coeff.Sign() != 0 {
			weight := w.v.Mul(r, &w.moment[i])
			w.addAN(weight, u, &w.moment[i+1])
			w.addAN(out, coeff, weight)
		}
	}
}

// Make a private forward difference once, only if there are steps.
func (w *workAN) differenceAN(p [10]*big.Int, store *[10]big.Int) [10]*big.Int {
	var f [10]*big.Int
	for i := range f {
		f[i] = &store[i]
	}
	f[0].Add(p[0], p[4]).Add(f[0], p[7]).Add(f[0], p[9])
	f[1].Add(p[1], p[5]).Add(f[1], p[8])
	f[2].Add(p[2], p[6])
	f[3].Set(p[3])
	f[9].Lsh(p[9], 2)
	three := w.k.SetInt64(3)
	f[8].Mul(p[8], three)
	f[7].Lsh(p[9], 1).Add(f[7], p[7]).Mul(f[7], three)
	f[6].Lsh(p[6], 1)
	f[5].Lsh(p[5], 1).Add(f[5], f[8])
	f[4].Lsh(p[4], 1).Add(f[4], w.tmp.Mul(p[7], three)).Add(f[4], f[9])
	return f
}

// Substitute t+k for t in a cubic, quadratic and linear polynomial.
// This applies both to translation in j (group by powers of x) and
// to j -> j+k*x (group by total degree). No coefficients are copied.
func (w *workAN) moveAN(k, a, b, c, d, e, f, g, h, i *big.Int) {
	if k.Sign() == 0 {
		return
	}
	kd := w.t.Mul(k, d)
	v := w.v.Add(c, kd)
	v.Mul(v, k).Add(v, b)
	w.addAN(a, k, v)
	kd.Mul(kd, w.k.SetInt64(3))
	v.Lsh(c, 1).Add(v, kd)
	w.addAN(b, k, v)
	c.Add(c, kd)
	kg := w.t.Mul(k, g)
	w.addAN(e, k, v.Add(f, kg))
	f.Add(f, kg.Lsh(kg, 1))
	w.addAN(h, k, i)
}

// The numerator can be about 10^30. Since the reduced slope and
// remainder are below d, the quotient is at most n-1 and fits in int64.
func heightAN(n, a, b, d int64) int64 {
	if a == 0 {
		return 0
	}
	hi, lo := bits.Mul64(uint64(a), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	q, _ := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q)
}

// The last one or two strips have a fixed level. With t=n*(n-1)/2,
// the scaled cubic total is 60*(3*n*A+t*(3*(B+t*D)+(2*n-1)*C)).
func (w *workAN) stripAN(out *big.Int, n int64, p [10]*big.Int) {
	t := w.t.SetInt64(n)
	t.Mul(t, w.k.SetInt64(n-1)).Rsh(t, 1)
	f := w.v.Mul(p[3], t)
	f.Add(f, p[1]).Mul(f, w.k.SetInt64(3))
	w.addAN(f, p[2], w.k.SetInt64(2*n-1))
	s := w.shift.Mul(p[0], w.k.SetInt64(3*n))
	w.addAN(s, t, f)
	w.addAN(out, s, w.k.SetInt64(60))
}

func fourthAN(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	result := new(big.Int)
	if n == 0 {
		return result
	}
	if n <= 2 {
		var y, second big.Int
		den := big.NewInt(d)
		y.Div(b, den)
		result.Set(c[14])
		for _, idx := range [...]int{9, 5, 2, 0} {
			result.Mul(result, &y).Add(result, c[idx])
		}
		if n == 2 {
			// At x=1, collect all coefficients with the same y power.
			y.SetInt64(a).Add(&y, b).Div(&y, den)
			second.Set(c[14])
			for j := 3; j >= 0; j-- {
				second.Mul(&second, &y)
				for degree := j; degree <= 4; degree++ {
					second.Add(&second, c[degree*(degree+1)/2+j])
				}
			}
			result.Add(result, &second)
		}
		return result
	}

	var w workAN
	w.powersAN(n)
	for i, idx := range [...]int{0, 1, 3, 6, 10} {
		w.addAN(result, c[idx], &w.moment[i])
	}
	p := [10]*big.Int{c[2], c[4], c[7], c[11], c[5], c[8], c[12], c[9], c[13], c[14]}
	active := false
	for _, term := range p {
		if term.Sign() != 0 {
			active = true
			break
		}
	}
	if !active {
		return result.Quo(result, w.k.SetInt64(15))
	}

	var store [10]big.Int
	var u, v, r, rem big.Int
	if d == 1 {
		v.Set(b)
	} else {
		v.DivMod(b, w.k.SetInt64(d), &rem)
	}
	offset := rem.Int64()
	first, negative := true, false
	for {
		// Split y=u*x+v +/- floor((a*x+offset)/d) with 0<=a<=d/2.
		// Reflect the fractional part when the nearest slope rounds up.
		slope := a / d
		a %= d
		if a < 0 {
			a += d
			slope--
		}
		flip := 2*a > d
		if flip {
			slope++
			a, offset = d-a, d-1-offset
		}
		h := heightAN(n, a, offset, d)
		u.SetInt64(slope)
		if flip {
			r.Sub(&v, w.k.SetInt64(h))
		} else {
			r.Add(&v, w.k.SetInt64(h))
		}
		w.edgeAN(result, p, &u, &r, first)
		if h == 0 {
			if first {
				return result.Quo(result, w.k.SetInt64(15))
			}
			break
		}
		if first {
			p = w.differenceAN(p, &store)
			result.Mul(result, w.k.SetInt64(12))
			first = false
		}

		// For z in [0,h) the correction has one term for each x
		// whose residual floor is <= z. Its length is
		// L(z)=floor((d*z+d-offset+a-1)/a). With positive residual
		// sign subtract F(x,u*x+v+z). With negative sign add
		// F(x,u*x+v-1-z). Turn this strip into the next prefix.
		if flip {
			v.Sub(&v, w.k.SetInt64(1))
		}
		w.moveAN(&v, p[0], p[4], p[7], p[9], p[1], p[5], p[8], p[2], p[6])
		w.moveAN(&u, p[3], p[6], p[8], p[9], p[2], p[5], p[7], p[1], p[4])
		if flip {
			for _, idx := range [...]int{4, 5, 6, 9} {
				p[idx].Neg(p[idx])
			}
		} else {
			// Changing the accumulator's orientation avoids negating
			// every coefficient of a strip we need to subtract.
			result.Neg(result)
			negative = !negative
		}
		// The next intercept is below 2*d. The divisor at least halves.
		intercept := d - offset + a - 1
		if h <= 2 {
			w.stripAN(result, intercept/a, p)
			if h == 2 {
				// Set z=1 in the private difference polynomial.
				p[0].Add(p[0], p[4]).Add(p[0], p[7]).Add(p[0], p[9])
				p[1].Add(p[1], p[5]).Add(p[1], p[8])
				p[2].Add(p[2], p[6])
				w.stripAN(result, (intercept+d)/a, p)
			}
			break
		}
		// Exchange axes by swapping pointers, never copying big.Int.
		p[1], p[4] = p[4], p[1]
		p[2], p[7] = p[7], p[2]
		p[3], p[9] = p[9], p[3]
		p[6], p[8] = p[8], p[6]
		n, a, d = h, d, a
		v.SetInt64(intercept / d)
		offset = intercept % d
		w.powersAN(n)
	}
	if negative {
		result.Neg(result)
	}
	return result.Quo(result, w.k.SetInt64(180))
}
