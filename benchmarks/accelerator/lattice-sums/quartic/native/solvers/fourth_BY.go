package main

import (
	"math/big"
	"math/bits"
)

// In row k, cell j multiplies binom(k,j) x^(k-j) y^j. The whole
// polynomial and the running sum are in twelfths. This gives integral
// cells through each exchange of axes, including the cross term 2Bxy.
// All receivers and scratch space belong to this invocation.
type sumsBY struct {
	p      [5][5]big.Int
	moment [5]big.Int
	tmp    [12]big.Int
	degree int
}

// Shear y to u*x+y by repeated adjacent additions on each homogeneous
// row. Left to right keeps the source cell at its previous value.
func (s *sumsBY) shearBY(u int64) {
	if u == 0 {
		return
	}
	f, t := s.tmp[0].SetInt64(u), &s.tmp[1]
	for k := 1; k <= s.degree; k++ {
		row := &s.p[k]
		for end := k; end > 0; end-- {
			for i := 0; i < end; i++ {
				a, b := &row[i], &row[i+1]
				if b.Sign() == 0 {
					continue
				}
				switch u {
				case 1:
					a.Add(a, b)
				case -1:
					a.Sub(a, b)
				default:
					a.Add(a, t.Mul(f, b))
				}
			}
		}
	}
}

// The largest small product below is S2*(6*S1-1), below 7.8e18
// for n <= 6000. For larger n only 2*n-1 is formed at native width.
func (s *sumsBY) momentsBY(n int64) {
	m := &s.moment
	m[0].SetInt64(n)
	if n <= 6000 {
		t := n * (n - 1) / 2
		q := t * (2*n - 1) / 3
		m[1].SetInt64(t)
		m[2].SetInt64(q)
		m[3].SetInt64(t * t)
		m[4].SetInt64(q * (6*t - 1) / 5)
		return
	}
	k, z := &s.tmp[0], &s.tmp[1]
	m[1].Mul(&m[0], k.SetInt64(n-1))
	m[1].Rsh(&m[1], 1)
	if s.degree < 2 {
		return
	}
	m[2].Mul(&m[1], k.SetInt64(2*n-1))
	m[2].Quo(&m[2], k.SetInt64(3))
	if s.degree < 3 {
		return
	}
	m[3].Mul(&m[1], &m[1])
	if s.degree < 4 {
		return
	}
	z.Mul(&m[1], k.SetInt64(6))
	z.Sub(z, k.SetInt64(1))
	m[4].Mul(&m[2], z)
	m[4].Quo(&m[4], k.SetInt64(5))
}

// Add the whole horizontal upper edge at y=w. This consumes all
// y-independent terms, which cannot appear in a vertical difference.
func (s *sumsBY) edgeBY(n int64, w, sum *big.Int) {
	s.momentsBY(n)
	horner, t, f := &s.tmp[0], &s.tmp[1], &s.tmp[2]
	choose := [5][5]int64{{1}, {1, 1}, {1, 2, 1}, {1, 3, 3, 1}, {1, 4, 6, 4, 1}}
	for i := 0; i <= s.degree; i++ {
		cell := &s.p[i][0]
		if w.Sign() != 0 && i < s.degree {
			horner.SetInt64(0)
			for k := s.degree; k > i; k-- {
				a := &s.p[k][k-i]
				if a.Sign() != 0 {
					if i == 0 {
						horner.Add(horner, a)
					} else {
						horner.Add(horner, t.Mul(a, f.SetInt64(choose[k][i])))
					}
				}
				t.Mul(horner, w)
				horner, t = t, horner
			}
			cell.Add(cell, horner)
		}
		if cell.Sign() != 0 {
			sum.Add(sum, t.Mul(cell, &s.moment[i]))
			cell.SetInt64(0)
		}
	}
}

// If every residual increment is the same, substitute y=u*x+v in
// the original coefficients by Horner's rule in y. In decreasing x
// degree the previous row's next lower coefficient is still available.
// No normalization or exchange is needed on this path.
func (s *sumsBY) affineBY(n, u int64, v *big.Int, c *[15]*big.Int, sum *big.Int) {
	s.degree = 4
	s.momentsBY(n)
	row := &s.p[0]
	f, t := s.tmp[0].SetInt64(u), &s.tmp[1]
	for j := 4; j >= 0; j-- {
		for i := 4 - j; i >= 0; i-- {
			cell := &row[i]
			if cell.Sign() != 0 {
				cell.Mul(cell, v)
			}
			if u != 0 && i > 0 {
				cell.Add(cell, t.Mul(f, &row[i-1]))
			}
			k := i + j
			cell.Add(cell, c[k*(k+1)/2+j])
			if j == 0 && cell.Sign() != 0 {
				sum.Add(sum, t.Mul(cell, &s.moment[i]))
			}
		}
	}
}

// Transform the forward y difference at v+t to its negative prefix
// in x, with new variables (t,L). Write the difference as
//
//	base + linear*x + 3*quad*x^2 + 4*G*x^3
//	+ t*(2*slope + 6*e*x + 12*H*x^2)
//	+ t^2*(3*f + 12*I*x) + 4*J*t^3.
//
// Summing x from 0 through L-1 gives the new rows below. The cubic
// cells C,E,F start even. Both the shear and this update keep them
// even, so (linear-quad)/2 and all other right shifts are exact.
func (s *sumsBY) exchangeBY(v *big.Int, length int64, sum *big.Int) {
	p, b := &s.p, &s.tmp
	A, B, D := &p[1][1], &p[2][1], &p[2][2]
	C, E, F := &p[3][1], &p[3][2], &p[3][3]
	G, H, I, J := &p[4][1], &p[4][2], &p[4][3], &p[4][4]
	one, three := b[0].SetInt64(1), b[1].SetInt64(3)
	odd, pairs, k, tri := &b[2], &b[3], &b[4], &b[5]
	base, quad, j, slope := &b[6], &b[7], &b[8], &b[9]
	t, u := &b[10], &b[11]

	odd.Add(v, v).Add(odd, one)
	if s.degree <= 2 {
		// For Ay+2Bxy+Dy² the prefix at t=0 is L*(k+B*L),
		// k=A+(2v+1)D-B. The coefficient of t*L is 2D.
		k.Mul(odd, D).Add(k, A).Sub(k, B)
		if length != 0 {
			u.SetInt64(length)
			t.Mul(B, u).Add(t, k).Mul(t, u)
			sum.Sub(sum, t)
			return
		}
		A.Neg(k)
		t.Set(B)
		B.Neg(D)
		D.Neg(t)
		return
	}
	pairs.Add(v, one).Mul(pairs, v)
	k.Lsh(pairs, 1).Add(k, one)
	tri.Add(k, pairs)

	// k = 2*v*(v+1)+1, tri = 3*v*(v+1)+1.
	base.Mul(k, J).Add(base, D).Mul(base, odd)
	base.Add(base, A).Add(base, t.Mul(tri, F))
	quad.Mul(odd, H).Lsh(quad, 1).Add(quad, C)
	j.Mul(odd, E).Mul(j, three).Sub(j, quad).Rsh(j, 1)
	j.Add(j, B).Add(j, t.Mul(tri, I).Lsh(t, 1))
	if length != 0 {
		// Last one or two levels. With j=(linear-quad)/2, evaluate
		// the prefix at L directly as L*(base+(L-1)*(j+L*(quad+(L-1)*G))).
		t.SetInt64(length - 1)
		u.SetInt64(length)
		k.Mul(t, G).Add(k, quad).Mul(k, u).Add(k, j)
		k.Mul(k, t).Add(k, base).Mul(k, u)
		sum.Sub(sum, k)
		return
	}
	slope.Mul(odd, F).Mul(slope, three).Rsh(slope, 1)
	slope.Add(slope, D).Add(slope, t.Mul(tri, J).Lsh(t, 1))
	E.Add(E, t.Mul(odd, I).Lsh(t, 1))
	F.Add(F, t.Mul(odd, J).Lsh(t, 1))

	A.Sub(j, base)
	B.Mul(three, E).Rsh(B, 1).Sub(B, slope).Sub(B, H)
	D.Sub(quad, j).Sub(D, G)
	C.Sub(t.Lsh(I, 1), F)
	E.Sub(t.Lsh(H, 1), E)
	F.Sub(t.Lsh(G, 1), quad)
	t.Set(G)
	u.Set(H)
	G.Neg(J)
	H.Neg(I)
	I.Neg(u)
	J.Neg(t)
}

// The numerator is less than d*n so the high word is below d.
// The quotient is at most n-1, even for the largest inputs.
func heightBY(n, a, r, d int64) int64 {
	if a == 0 {
		return 0
	}
	hi, lo := bits.Mul64(uint64(a), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(r), 0)
	h, _ := bits.Div64(hi+carry, lo, uint64(d))
	return int64(h)
}

// fourthBY sums the supplied quartic along a signed floor line.
func fourthBY(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	var ans, v, r, w big.Int
	if n == 0 {
		return &ans
	}
	var rem int64
	if b.IsInt64() {
		x := b.Int64()
		q := x / d
		rem = x % d
		if rem < 0 {
			rem += d
			q--
		}
		v.SetInt64(q)
	} else {
		v.DivMod(b, w.SetInt64(d), &r)
		rem = r.Int64()
	}
	if n <= 2 {
		ans.Set(c[14])
		for _, i := range [...]int{9, 5, 2, 0} {
			ans.Mul(&ans, &v).Add(&ans, c[i])
		}
		if n == 2 {
			// At x=1 each x power is one. rem+a is below 2*10^15.
			delta := rem + a
			step := delta / d
			if delta%d < 0 {
				step--
			}
			v.Add(&v, w.SetInt64(step))
			r.SetInt64(0)
			for j := 4; j >= 0; j-- {
				r.Mul(&r, &v)
				for k := j; k <= 4; k++ {
					r.Add(&r, c[k*(k+1)/2+j])
				}
			}
			ans.Add(&ans, &r)
		}
		return &ans
	}
	var s sumsBY
	u := a / d
	a %= d
	if a < 0 {
		a += d
		u--
	}
	h := heightBY(n, a, rem, d)
	// Each residual increment is either zero or one.
	if h == 0 || h == n-1 {
		if h != 0 {
			u++
		}
		s.affineBY(n, u, &v, &c, &ans)
		return &ans
	}
	scale := [...]int64{12, 12, 12, 12, 6, 12, 12, 4, 4, 12, 12, 3, 2, 3, 12}
	active := 0
	for k, i := 0, 0; k <= 4; k++ {
		for j := 0; j <= k; j++ {
			if c[i].Sign() != 0 {
				s.p[k][j].Mul(c[i], w.SetInt64(scale[i]))
				s.degree = k
				if j != 0 {
					active = k
				}
			}
			i++
		}
	}
	if active == 0 {
		s.edgeBY(n, w.SetInt64(0), &ans)
		return ans.Quo(&ans, w.SetInt64(12))
	}

	for {
		// Replace y by -y when the complement makes a smaller slope.
		// -floor(z/d) = floor((d-1-z)/d) for integer z.
		if 2*a > d {
			a, rem, u = d-a, d-1-rem, -u-1
			h = n - 1 - h
			v.Neg(&v)
			for k := 1; k <= s.degree; k++ {
				for j := 1; j <= k; j += 2 {
					z := &s.p[k][j]
					z.Neg(z)
				}
			}
		}
		s.shearBY(u)
		w.SetInt64(h).Add(&w, &v)
		s.edgeBY(n, &w, &ans)
		s.degree = active
		if h == 0 {
			break
		}

		// At residual level t, the upper edge overcounts one step
		// for x < L(t) = floor((d*t+d-rem+a-1)/a). Exchange the
		// axes to subtract those prefixes. The next divisor is a,
		// positive because h>0, and at most half the previous d.
		offset := d - rem + a - 1
		if h <= 2 {
			s.exchangeBY(&v, offset/a, &ans)
			if h == 2 {
				v.Add(&v, w.SetInt64(1))
				s.exchangeBY(&v, (offset+d)/a, &ans)
			}
			break
		}
		s.exchangeBY(&v, 0, &ans)
		v.SetInt64(offset / a)
		n, u, a, rem, d = h, d/a, d%a, offset%a, a
		h = heightBY(n, a, rem, d)
	}
	return ans.Quo(&ans, w.SetInt64(12))
}
