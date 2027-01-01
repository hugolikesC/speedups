package main

import (
	"math/big"
	"math/bits"
)

// After charging pure x terms, the remaining polynomial, scaled by 12, is
//
// y(A+2Bx+3Cx²+4Dx³) + y²(E+3Fx+6Gx²) + y³(H+4Ix) + Jy⁴.
//
// In each homogeneous row the multiplier is a binomial coefficient.
// The same storage serves every reduction, including the last short strip.
type workAE struct {
	A, B, E, C, F, H, D, G, I, J big.Int
	power                        [5]big.Int
	buf                          [11]big.Int
}

// d is positive. Even at MinInt64 the correction is safe, since a
// nonzero remainder implies d >= 2.
func divAE(x, d int64) (q, r int64) {
	q, r = x/d, x%d
	if r < 0 {
		q--
		r += d
	}
	return
}

// power[i] = sum of x^i on [0,n), through the highest degree needed.
func (w *workAE) powersAE(n int64, degree int) {
	p := &w.power
	t := &w.buf[0]
	p[0].SetInt64(n)
	if degree == 0 {
		return
	}
	// On a short tail even the undivided fourth-power numerator
	// is below n^5 <= 2^60. No multiword divisions are needed.
	if n <= 4096 {
		pairs := n * (n - 1) / 2
		p[1].SetInt64(pairs)
		squares := pairs * (2*n - 1) / 3
		if degree >= 2 {
			p[2].SetInt64(squares)
		}
		if degree >= 3 {
			p[3].SetInt64(pairs * pairs)
		}
		if degree == 4 {
			p[4].SetInt64(squares * (6*pairs - 1) / 5)
		}
		return
	}
	p[1].Mul(&p[0], t.SetInt64(n-1))
	p[1].Rsh(&p[1], 1)
	if degree == 1 {
		return
	}
	p[2].Mul(&p[1], t.SetInt64(2*n-1))
	p[2].Quo(&p[2], big.NewInt(3))
	if degree == 2 {
		return
	}
	p[3].Mul(&p[1], &p[1])
	if degree == 4 {
		t.Mul(&p[1], big.NewInt(6)).Sub(t, big.NewInt(1))
		p[4].Mul(&p[2], t)
		p[4].Quo(&p[4], big.NewInt(5))
	}
}

// Substitute y = u*x + w by repeated adjacent additions. The first entry
// before each pass, plus the final first entry, gives the coefficient of
// x^k divided by u. The updated row represents the remaining terms.
func (w *workAE) shearAE(u int64, rows *[10]*big.Int, degree int, out *big.Int) {
	f, part, acc, tmp := &w.buf[0], &w.buf[1], &w.buf[2], &w.buf[3]
	f.SetInt64(u)
	acc.SetInt64(0)
	for k, start := 1, 0; k <= degree; k, start = k+1, start+k {
		row := rows[start : start+k]
		part.Set(row[0])
		for size := k - 1; size > 0; size-- {
			for i := 0; i < size; i++ {
				if row[i+1].Sign() != 0 {
					row[i].Add(row[i], tmp.Mul(f, row[i+1]))
				}
			}
			part.Add(part, row[0])
		}
		acc.Add(acc, tmp.Mul(part, &w.power[k]))
	}
	out.Add(out, tmp.Mul(f, acc))
}

// Charge the transformed polynomial on a horizontal edge, y = r.
func (w *workAE) edgeAE(r, out *big.Int, degree int) {
	p := &w.power
	m, t, acc := &w.buf[0], &w.buf[1], &w.buf[2]
	if degree <= 2 {
		m.Mul(r, &w.E).Add(m, &w.A)
		acc.Mul(m, &p[0])
		acc.Add(acc, t.Mul(&w.B, &p[1]).Lsh(t, 1))
		out.Add(out, t.Mul(r, acc))
		return
	}
	three := big.NewInt(3)
	m.Mul(r, &w.J).Add(m, &w.H)
	m.Mul(r, m).Add(m, &w.E)
	m.Mul(r, m).Add(m, &w.A)
	acc.Mul(m, &p[0])
	m.Mul(r, &w.I).Lsh(m, 2).Add(m, t.Mul(three, &w.F))
	m.Mul(r, m).Add(m, t.Lsh(&w.B, 1))
	acc.Add(acc, t.Mul(m, &p[1]))
	m.Mul(r, &w.G).Lsh(m, 1).Add(m, &w.C).Mul(m, three)
	acc.Add(acc, t.Mul(m, &p[2]))
	m.Lsh(&w.D, 2)
	acc.Add(acc, t.Mul(m, &p[3]))
	out.Add(out, t.Mul(r, acc))
}

// For a level z, difference the polynomial between v+z and v+z+1.
// Its coefficients by powers of x are
//
// q0+r0*z+3*r2*z²+4*J*z³, q1+6*r1*z+12*I*z², 3*q2+12*G*z, 4*D.
//
// Summing the negative difference for 0 <= x < L gives another polynomial
// of our form in (z,L). The two halves are exact because C,F,H start
// even and remain even under shear, sign change and this transformation.
func (w *workAE) stripAE(v *big.Int, degree int) {
	if degree == 1 {
		w.A.Neg(&w.A)
		return
	}
	if degree == 2 {
		// Only A, B, E can remain. Summing -(A+2Bx+E*(2v+2z+1))
		// over the prefix sends (B,E) to (-E,-B).
		t := &w.buf[0]
		t.Lsh(v, 1).Add(t, big.NewInt(1)).Mul(t, &w.E)
		w.A.Sub(&w.B, &w.A).Sub(&w.A, t)
		t.Set(&w.E)
		w.E.Neg(&w.B)
		w.B.Neg(t)
		return
	}
	b := &w.buf
	q0, q1, q2 := &b[0], &b[1], &b[2]
	r0, r1, r2 := &b[3], &b[4], &b[5]
	odd, pair, triple, four, t := &b[6], &b[7], &b[8], &b[9], &b[10]
	one, three := big.NewInt(1), big.NewInt(3)
	odd.Lsh(v, 1).Add(odd, one)
	pair.Add(v, one).Mul(pair, v)
	triple.Mul(three, odd)
	four.Mul(three, pair).Add(four, one)
	q1.Lsh(&w.B, 1).Add(q1, t.Mul(triple, &w.F))
	r0.Lsh(&w.E, 1).Add(r0, t.Mul(triple, &w.H))
	if degree == 3 {
		// With no quartic row, q2=C, r1=F, r2=H.
		q0.Mul(odd, &w.E).Add(q0, &w.A)
		q0.Add(q0, t.Mul(four, &w.H))
		t.Sub(q1, &w.C).Rsh(t, 1)
		w.A.Sub(t, q0)
		w.E.Sub(&w.C, t)
		w.B.Mul(three, &w.F).Sub(&w.B, r0).Rsh(&w.B, 1)
		t.Set(&w.C)
		w.C.Neg(&w.H)
		w.H.Neg(t)
		w.F.Neg(&w.F)
		return
	}
	q0.Lsh(pair, 1).Add(q0, one)
	q0.Mul(q0, &w.J).Add(q0, &w.E)
	q0.Mul(q0, odd).Add(q0, &w.A)
	q0.Add(q0, t.Mul(four, &w.H))
	four.Lsh(four, 2)
	q1.Add(q1, t.Mul(four, &w.I))
	r0.Add(r0, t.Mul(four, &w.J))
	odd.Lsh(odd, 1)
	q2.Mul(odd, &w.G).Add(q2, &w.C)
	r1.Mul(odd, &w.I).Add(r1, &w.F)
	r2.Mul(odd, &w.J).Add(r2, &w.H)

	t.Sub(q1, q2).Rsh(t, 1)
	w.A.Sub(t, q0)
	w.E.Sub(q2, t).Sub(&w.E, &w.D)
	w.B.Mul(three, r1).Sub(&w.B, r0).Rsh(&w.B, 1).Sub(&w.B, &w.G)
	w.C.Lsh(&w.I, 1).Sub(&w.C, r2)
	w.F.Lsh(&w.G, 1).Sub(&w.F, r1)
	w.H.Lsh(&w.D, 1).Sub(&w.H, q2)
	t.Set(&w.D)
	w.D.Neg(&w.J)
	w.J.Neg(t)
	t.Set(&w.G)
	w.G.Neg(&w.I)
	w.I.Neg(t)
}

// Evaluate the y-dependent part at x=0 or x=1 without another reduction.
func (w *workAE) pointAE(y, out *big.Int, second bool) {
	t, m := &w.buf[0], &w.buf[1]
	m.Mul(y, &w.J).Add(m, &w.H)
	if second {
		m.Add(m, t.Lsh(&w.I, 2))
	}
	m.Mul(y, m).Add(m, &w.E)
	if second {
		t.Lsh(&w.G, 1).Add(t, &w.F).Mul(t, big.NewInt(3))
		m.Add(m, t)
	}
	m.Mul(y, m).Add(m, &w.A)
	if second {
		m.Add(m, t.Lsh(&w.B, 1))
		m.Add(m, t.Mul(&w.C, big.NewInt(3)))
		m.Add(m, t.Lsh(&w.D, 2))
	}
	out.Add(out, t.Mul(y, m))
}

// fourthAE sums P(x, floor((a*x+b)/d)) over 0 <= x < n. Each pass
// charges a full edge and turns the excess into a smaller sum. The
// denominator at least halves, with a fixed amount of workspace.
func fourthAE(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	out := new(big.Int)
	if n == 0 {
		return out
	}
	if n <= 2 {
		// At x=0 only pure y powers survive. At x=1 every x
		// factor is one, so add the coefficients in each y column.
		var y, second big.Int
		divisor := big.NewInt(d)
		y.Div(b, divisor)
		out.Set(c[14])
		for _, i := range [...]int{9, 5, 2, 0} {
			out.Mul(out, &y).Add(out, c[i])
		}
		if n == 2 {
			y.Add(b, big.NewInt(a)).Div(&y, divisor)
			second.Set(c[14])
			for j := 3; j >= 0; j-- {
				second.Mul(&second, &y)
				for k := j; k <= 4; k++ {
					second.Add(&second, c[k*(k+1)/2+j])
				}
			}
			out.Add(out, &second)
		}
		return out
	}
	var w workAE
	rows := [10]*big.Int{&w.A, &w.B, &w.E, &w.C, &w.F, &w.H, &w.D, &w.G, &w.I, &w.J}
	scales := [10]int64{12, 6, 12, 4, 4, 12, 3, 2, 3, 12}
	degree := 0
	for j, i := range [...]int{2, 4, 5, 7, 8, 9, 11, 12, 13, 14} {
		if c[i].Sign() != 0 {
			rows[j].Mul(c[i], big.NewInt(scales[j]))
			degree = [...]int{1, 2, 2, 3, 3, 3, 4, 4, 4, 4}[j]
		}
	}
	pure := [...]int{0, 1, 3, 6, 10}
	initial := 4
	for initial > degree && c[pure[initial]].Sign() == 0 {
		initial--
	}
	w.powersAE(n, initial)
	for k, i := range pure {
		if c[i].Sign() != 0 {
			out.Add(out, w.buf[0].Mul(c[i], &w.power[k]))
		}
	}
	if degree == 0 {
		return out
	}
	twelve := big.NewInt(12)
	out.Mul(out, twelve)

	var v, r big.Int
	var rem, u int64
	if b.IsInt64() {
		u, rem = divAE(b.Int64(), d)
		v.SetInt64(u)
	} else {
		v.DivMod(b, big.NewInt(d), &r)
		rem = r.Int64()
	}
	for {
		// Write y = u*x + v + floor((a*x+rem)/d). Reflect y if
		// needed so the residual slope lies in [0,1/2].
		u, a = divAE(a, d)
		if 2*a > d {
			// -floor(t/d) = floor((d-1-t)/d). Negating the odd
			// y coefficients compensates for the reflected line.
			u, a, rem = -u-1, d-a, d-1-rem
			v.Neg(&v)
			for _, i := range [...]int{0, 1, 3, 5, 6, 8} {
				rows[i].Neg(rows[i])
			}
		}
		if u != 0 {
			w.shearAE(u, &rows, degree, out)
		}

		// Last residual height h fits in [0,n/2]. The numerator
		// can need 100 bits, so divide the full two-word product.
		hi, lo := bits.Mul64(uint64(a), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(rem), 0)
		height, _ := bits.Div64(hi+carry, lo, uint64(d))
		h := int64(height)
		r.SetInt64(h).Add(&r, &v)
		if r.Sign() != 0 {
			w.edgeAE(&r, out, degree)
		}
		if h == 0 {
			break
		}

		// We overcharged each level z<h exactly at x<L(z), where
		// L(z) = floor((d*z+e)/a). Swap axes for that correction.
		// The next denominator a is in [1,d/2]. Even d+e < 3*d.
		e := d - rem + a - 1
		w.stripAE(&v, degree)
		if h <= 2 {
			w.pointAE(r.SetInt64(e/a), out, false)
			if h == 2 {
				w.pointAE(r.SetInt64((d+e)/a), out, true)
			}
			break
		}
		n, a, d = h, d, a
		v.SetInt64(e / d)
		rem = e % d
		w.powersAE(n, degree)
	}
	return out.Quo(out, twelve)
}
