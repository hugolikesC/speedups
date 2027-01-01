package main

import (
	"math/big"
	"math/bits"
)

// In row m, entry j is the coefficient of X^(m-j) T^j divided
// by binomial(m,j). X=2*x+1 and T=2*y. All 15 coefficients and
// scratch values belong to this invocation. Only pointers rotate.
type polynomialCR struct {
	p      [15]*big.Int
	t      [7]big.Int
	degree int
}

// Substitute x=(X-1)/2 and y=T/2. The scale 192 clears every power
// of two and binomial factor. Translating X by -1 mixes rows k into
// rows m<=k with multiplier (-1)^(k-m)*binomial(k,m), independently
// of j. Repeated subtraction realizes that triangular transformation.
func (s *polynomialCR) loadCR(c [15]*big.Int, storage *[15]big.Int) {
	scale := [...]int64{192, 96, 96, 48, 24, 48, 24, 8, 8, 24, 12, 3, 2, 3, 12}
	for i, v := range c {
		s.p[i] = &storage[i]
		if v.Sign() != 0 {
			s.p[i].Mul(v, s.t[0].SetInt64(scale[i]))
		}
	}
	for m := 4; m > 0; m-- {
		i := m * (m + 1) / 2
		for j := 0; j <= m; j++ {
			if c[i+j].Sign() != 0 {
				s.degree = m
				break
			}
		}
		if s.degree != 0 {
			break
		}
	}
	for start := s.degree - 1; start >= 0; start-- {
		for m := start; m < s.degree; m++ {
			base := m * (m + 1) / 2
			for i := base; i <= base+m; i++ {
				s.p[i].Sub(s.p[i], s.p[i+m+1])
			}
		}
	}
}

// T -> u*X + T. Row m contributes binomial(m-j,k-j)*u^(k-j)
// times entry k to entry j. Walk each pass forward so its source
// is still from the previous pass.
func (s *polynomialCR) shearCR(u int64) {
	mult := s.t[0].SetInt64(u)
	for m := 1; m <= s.degree; m++ {
		base := m * (m + 1) / 2
		for stop := base + m; stop > base; stop-- {
			for i := base; i < stop; i++ {
				next := s.p[i+1]
				switch u {
				case 1:
					s.p[i].Add(s.p[i], next)
				case -1:
					s.p[i].Sub(s.p[i], next)
				default:
					if next.Sign() == 0 {
						continue
					}
					s.p[i].Add(s.p[i], s.t[1].Mul(mult, next))
				}
			}
		}
	}
}

// Evaluate the sheared polynomial on the provisional top T=w.
// The first column is disposable because strip differences kill
// every term independent of T. Accumulate another factor of 15 to
// make the sums over odd X integral without divisions in the loop.
func (s *polynomialCR) edgeCR(n int64, w *big.Int, subtract bool, result *big.Int) {
	p := &s.p
	a, b, c, l, m, r, q := &s.t[0], &s.t[1], &s.t[2], &s.t[3], &s.t[4], &s.t[5], &s.t[6]
	if w.Sign() != 0 {
		a.Add(p[9], b.Mul(w, p[14]))
		b.Add(p[5], c.Mul(w, a))
		a.Add(p[2], c.Mul(w, b))
		p[0].Add(p[0], c.Mul(w, a))
		if s.degree >= 2 {
			a.Lsh(b.Mul(w, p[13]), 2)
			a.Add(a, b.Mul(p[8], big.NewInt(3)))
			b.Add(c.Mul(w, a), l.Lsh(p[4], 1))
			p[1].Add(p[1], a.Mul(w, b))
			if s.degree >= 3 {
				a.Add(p[7], b.Lsh(c.Mul(w, p[12]), 1))
				p[3].Add(p[3], c.Mul(big.NewInt(3), b.Mul(a, w)))
				p[6].Add(p[6], b.Lsh(c.Mul(w, p[11]), 2))
			}
		}
	}
	// 15/n times the first five odd power sums:
	// 15, 15n, 5q, 15n*(2n²-1), q*(3q-4), with q=4n²-1.
	m.SetInt64(n)
	r.Mul(m, m)
	q.Sub(a.Lsh(r, 2), big.NewInt(1))
	a.Sub(b.Lsh(r, 1), big.NewInt(1))
	b.Add(p[1], c.Mul(a, p[6]))
	a.Add(p[0], c.Mul(m, b))
	l.Mul(a, big.NewInt(15))
	a.Sub(b.Mul(q, big.NewInt(3)), big.NewInt(4))
	b.Add(c.Mul(a, p[10]), r.Mul(p[3], big.NewInt(5)))
	l.Add(l, a.Mul(q, b))
	if subtract {
		m.Neg(m)
	}
	result.Add(result, a.Mul(l, m))
}

// Let R(X,Y)=(P(X,Y+1)-P(X,Y-1))/2. Its four degree rows
// have symmetric factors 1; (2,2); (3,6,3); (4,12,12,4).
// R(X,Y+k) gives half the cost of one missing strip. Transpose
// these rows, then invert the difference with zero constant in T.
// The new polynomial at (2*z+1,2*L) now sums exactly L missing
// increments, by telescoping across the old X axis.
func (s *polynomialCR) exchangeCR(k *big.Int) {
	p := &s.p
	A, B, C, D := p[2], p[4], p[7], p[11]
	E, F, G, H, I, J := p[5], p[8], p[12], p[9], p[13], p[14]
	a, b, c, d, e := &s.t[0], &s.t[1], &s.t[2], &s.t[3], &s.t[4]
	A.Add(A, H)
	B.Add(B, a.Lsh(I, 1))
	E.Add(E, a.Lsh(J, 1))
	if k.Sign() != 0 {
		// Translate Y in the difference, retaining the old higher
		// orders until all the lower coefficients have consumed them.
		d.Lsh(a.Mul(k, I), 1)
		e.Lsh(a.Mul(k, J), 1)
		a.Add(b.Mul(H, big.NewInt(3)), c.Lsh(e, 1))
		c.Mul(k, a)
		b.Add(c, a.Lsh(E, 1))
		A.Add(A, a.Mul(k, b))
		a.Mul(k, b.Add(F, d))
		B.Add(B, c.Mul(big.NewInt(3), a))
		C.Add(C, a.Lsh(b.Mul(k, G), 2))
		a.Mul(k, b.Add(H, e))
		E.Add(E, c.Mul(big.NewInt(3), a))
		F.Add(F, a.Lsh(d, 1))
		H.Add(H, a.Lsh(e, 1))
	}
	A.Sub(A, C)
	B.Sub(B, a.Lsh(D, 1))
	E.Sub(E, a.Lsh(G, 1))
	p[4], p[5] = E, B
	p[7], p[9] = H, C
	p[11], p[12], p[13], p[14] = J, I, G, D
	for _, i := range [...]int{0, 1, 3, 6, 10} {
		p[i].SetInt64(0)
	}
}

// For an affine schedule, eliminate y at once. The five resulting
// coefficients multiply sums of powers of x. Use z=n(n-1) and clear
// their denominators with a single factor of 60.
func lineCR(n, u int64, v *big.Int, c [15]*big.Int) *big.Int {
	var f [5]big.Int
	var a, b, z, m, step big.Int
	step.SetInt64(u)
	if u == 0 && v.Sign() == 0 {
		for i := range f {
			f[i].Set(c[i*(i+1)/2])
		}
	} else {
		// Each Horner step multiplies the current polynomial in x
		// by u*x+v. Work backwards to preserve the lower coefficient.
		for j := 4; j >= 0; j-- {
			for i := 4 - j; i >= 0; i-- {
				if i < 4-j {
					f[i].Mul(&f[i], v)
				}
				if i > 0 && u != 0 {
					f[i].Add(&f[i], a.Mul(&step, &f[i-1]))
				}
				f[i].Add(&f[i], c[(i+j)*(i+j+1)/2+j])
			}
		}
	}
	m.SetInt64(n)
	z.Mul(&m, a.SetInt64(n-1))
	a.Sub(b.Mul(&z, big.NewInt(6)), big.NewInt(2))
	m.Add(m.Mul(&a, &f[4]), b.Mul(&f[2], big.NewInt(10)))
	a.Mul(&m, b.SetInt64(2*n-1))
	m.Add(m.Mul(&z, &f[3]), b.Lsh(&f[1], 1))
	a.Add(&a, b.Mul(&m, big.NewInt(15)))
	b.Mul(&a, &z)
	a.Quo(&b, big.NewInt(60))
	return new(big.Int).Add(&a, b.Mul(m.SetInt64(n), &f[0]))
}

// A fixed small prefix is cheaper to sum with nested Horner steps.
func shortCR(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	out := new(big.Int)
	if n == 0 {
		return out
	}
	var y, x, row, value, z big.Int
	// At x=0 the only surviving terms are pure powers of y.
	y.Div(b, z.SetInt64(d))
	out.Set(c[14])
	for _, index := range [...]int{9, 5, 2, 0} {
		out.Add(z.Mul(out, &y), c[index])
	}
	for i := int64(1); i < n; i++ {
		x.SetInt64(i)
		y.Add(b, z.SetInt64(a*i)) // i<=3
		y.Div(&y, z.SetInt64(d))
		value.SetInt64(0)
		for j := 4; j >= 0; j-- {
			row.Set(c[10+j])
			for k := 3; k >= j; k-- {
				row.Add(z.Mul(&row, &x), c[k*(k+1)/2+j])
			}
			value.Add(z.Mul(&value, &y), &row)
		}
		out.Add(out, &value)
	}
	return out
}

func fourthCR(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	if n <= 4 {
		return shortCR(n, a, b, d, c)
	}
	var storage [15]big.Int
	var s polynomialCR
	var v, z, k, w big.Int
	degree := 0
	for m := 4; m > 0 && degree == 0; m-- {
		base := m * (m + 1) / 2
		for i := base + 1; i <= base+m; i++ {
			if c[i].Sign() != 0 {
				degree = m
				break
			}
		}
	}
	if degree == 0 {
		return lineCR(n, 0, &v, c)
	}
	v.DivMod(b, z.SetInt64(d), &k)
	r := k.Int64()
	result := new(big.Int)
	subtract := false
	first := true
	for {
		// Normalize y=u*x+v+floor((a*x+r)/d), then reflect y
		// and its odd coefficients if the residual exceeds half.
		u := a / d
		a %= d
		if a < 0 {
			a += d
			u--
		}
		flip := a+a > d
		if flip {
			u, a, r = -u-1, d-a, d-1-r
		}
		// The product can need 100 bits. With 2*a<=d and r<d,
		// h<=n/2 and the high word is always strictly below d.
		hi, lo := bits.Mul64(uint64(a), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(r), 0)
		quot, _ := bits.Div64(hi+carry, lo, uint64(d))
		h := int64(quot)
		if first {
			if h == 0 {
				if flip {
					u = -u
				}
				return lineCR(n, u, &v, c)
			}
			s.loadCR(c, &storage)
			// Pure X terms are consumed by the first edge. Only
			// rows involving T need to enter the shear or its successors.
			s.degree = degree
			first = false
		}
		if flip {
			v.Neg(&v)
			for _, j := range [...]int{2, 4, 7, 9, 11, 13} {
				s.p[j].Neg(s.p[j])
			}
		}
		if u != 0 {
			s.shearCR(u)
		}
		// In centered units the affine part of T is u*X + 2*v-u.
		k.Sub(w.Lsh(&v, 1), z.SetInt64(u))
		w.Add(&k, z.SetInt64(2*h))
		s.edgeCR(n, &w, subtract, result)
		if h == 0 {
			break
		}
		// For z<h, floor((a*x+r)/d)<=z on a prefix of length
		// floor((d*z+d-r+a-1)/a). Both offset and next quotient
		// fit int64. The new denominator is positive and <=d/2.
		s.exchangeCR(&k)
		subtract = !subtract
		offset := d - r + a - 1
		if h == 1 {
			s.edgeCR(1, w.SetInt64(2*(offset/a)), subtract, result)
			break
		}
		n, a, d = h, d, a
		v.SetInt64(offset / d)
		r = offset % d
	}
	return result.Quo(result, big.NewInt(192*15))
}
