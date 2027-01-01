package main

import (
	"math/big"
	"math/bits"
)

// After summing the five pure x terms, store 12 times the remainder as
// y*(A + 2Bx + Cy + 6Dx² + 6Exy + 2Fy² + 4Gx³ + 6Hx²y + 4Ixy² + Jy³).
// This basis is closed under subtraction of the missing level prefixes.
type polyAY struct {
	A, B, C, D, E, F, G, H, I, J big.Int
}

// Reuse limbs across the successive Euclidean reductions in one call.
type workAY struct {
	n, pairs, odd, half, squares, fourth big.Int
	tmp                                  [9]big.Int
	needFourth                           bool
}

func (s *workAY) powersAY(n int64) {
	s.n.SetInt64(n)
	s.odd.SetInt64(2*n - 1)
	s.pairs.Mul(&s.n, big.NewInt(n-1))
	s.half.Rsh(&s.pairs, 1)
	s.squares.Mul(&s.pairs, &s.odd)
	s.squares.Quo(&s.squares, big.NewInt(6))
	if !s.needFourth {
		return
	}
	t := &s.tmp[0]
	t.Mul(&s.pairs, big.NewInt(3)).Sub(t, big.NewInt(1))
	s.fourth.Mul(&s.squares, t)
	s.fourth.Quo(&s.fourth, big.NewInt(5))
}

func (s *workAY) pureAY(out *big.Int, c *[15]*big.Int) {
	t := &s.tmp[0]
	out.Mul(c[0], &s.n)
	t.Mul(c[6], &s.half).Add(t, c[1])
	out.Add(out, s.tmp[1].Mul(t, &s.half))
	out.Add(out, t.Mul(c[3], &s.squares))
	out.Add(out, t.Mul(c[10], &s.fourth))
}

// For an affine run, substitute y = u*x+v by Horner evaluation in y.
// Descending x degree preserves each coefficient until its last read.
func (s *workAY) affineAY(out, u, v *big.Int, c *[15]*big.Int) {
	t := &s.tmp[0]
	row := s.tmp[1:6]
	for j := 4; j >= 0; j-- {
		for i := 4 - j; i >= 0; i-- {
			k := i + j
			src := c[k*(k+1)/2+j]
			if k == 4 || v.Sign() == 0 {
				row[i].Set(src)
			} else {
				row[i].Add(src, t.Mul(&row[i], v))
			}
			if i > 0 && u.Sign() != 0 {
				row[i].Add(&row[i], t.Mul(&row[i-1], u))
			}
		}
	}
	out.Mul(&row[0], &s.n)
	out.Add(out, t.Mul(&row[1], &s.half))
	out.Add(out, t.Mul(&row[2], &s.squares))
	t.Mul(&row[3], &s.half)
	out.Add(out, s.tmp[6].Mul(t, &s.half))
	out.Add(out, t.Mul(&row[4], &s.fourth))
}

// Substitute u*x+y for y. Collect pure x coefficients during that
// same substitution and sum them using the current power sums.
func (p *polyAY) shearAY(out, u *big.Int, s *workAY) {
	t, step, delta := &s.tmp[0], &s.tmp[1], &s.tmp[2]
	q2, q3, q4 := &s.tmp[3], &s.tmp[4], &s.tmp[5]
	q2.Set(&p.B)
	p.B.Add(&p.B, t.Mul(u, &p.C))
	q2.Add(q2, &p.B)

	q3.Set(&p.D)
	p.D.Add(&p.D, t.Mul(u, &p.E))
	q3.Add(q3, &p.D)
	p.E.Add(&p.E, t.Mul(u, &p.F))
	p.D.Add(&p.D, t.Mul(u, &p.E))
	q3.Add(q3, &p.D)

	if s.needFourth {
		// delta is the change to H. Reuse it to form both the new
		// x³y coefficient and the pure x⁴ coefficient.
		step.Mul(u, &p.I)
		p.I.Add(&p.I, t.Mul(u, &p.J))
		delta.Add(step, t.Mul(u, &p.I))
		step.Add(step, delta).Add(step, t.Mul(&p.H, big.NewInt(3)))
		p.H.Add(&p.H, delta)
		q4.Set(&p.G)
		p.G.Add(&p.G, t.Mul(u, step))
		q4.Add(q4, &p.G).Lsh(q4, 1)
		q4.Sub(q4, t.Mul(u, delta))
	}

	// The pure part is u*(A*x + q2*x² + 2*q3*x³ + q4*x⁴).
	delta.Add(&p.A, t.Mul(q3, &s.pairs))
	step.Mul(delta, &s.half)
	step.Add(step, t.Mul(q2, &s.squares))
	if s.needFourth {
		step.Add(step, t.Mul(q4, &s.fourth))
	}
	out.Add(out, t.Mul(step, u))
}

// Sum the remaining polynomial on the horizontal upper edge y=top.
func (p *polyAY) edgeAY(out, top *big.Int, s *workAY) {
	t, r, z := &s.tmp[0], &s.tmp[1], &s.tmp[2]
	r.Mul(top, &p.J).Add(r, t.Lsh(&p.F, 1))
	r.Add(&p.C, t.Mul(top, r))
	r.Add(&p.A, t.Mul(top, r)).Mul(r, &s.n)

	z.Mul(top, &p.I).Lsh(z, 1).Add(z, t.Mul(big.NewInt(3), &p.E))
	z.Add(&p.B, t.Mul(top, z))
	t.Mul(top, &p.H).Add(t, &p.D).Mul(t, &s.odd)
	z.Add(z, t).Add(z, t.Mul(&s.pairs, &p.G))
	r.Add(r, t.Mul(z, &s.pairs))
	out.Add(out, t.Mul(top, r))
}

// Subtract the missing unit increments. At level z+1 subtract
// P(x,v+z+1)-P(x,v+z) for x below the crossing L(z). For z=0
// that difference is k0 + 2*k1*x + 6*k2*x² + 4*G*x³.
// Its prefix is L*k0 + L*(L-1)*(k1+(2L-1)*k2+L*(L-1)*G).
func (p *polyAY) transposeAY(q *polyAY, v *big.Int, s *workAY, out *big.Int, single int64) {
	t, w, r, m := &s.tmp[0], &s.tmp[1], &s.tmp[2], &s.tmp[3]
	k0, k1, k2 := &s.tmp[4], &s.tmp[5], &s.tmp[6]
	one, three := big.NewInt(1), big.NewInt(3)
	w.Lsh(v, 1).Add(w, one)
	t.Add(v, one)
	r.Mul(t, v).Lsh(r, 1).Add(r, one)
	m.Mul(r, three).Sub(m, one)
	k0.Add(&p.C, t.Mul(r, &p.J))
	k0.Add(&p.A, t.Mul(k0, w)).Add(k0, t.Mul(m, &p.F))
	k1.Mul(w, &p.E).Mul(k1, three).Add(k1, &p.B)
	k1.Add(k1, t.Mul(m, &p.I))
	k2.Add(&p.D, t.Mul(w, &p.H))
	if single > 0 {
		l := big.NewInt(single)
		r.Mul(l, big.NewInt(single-1))
		k1.Add(k1, t.Mul(big.NewInt(2*single-1), k2))
		k1.Add(k1, t.Mul(r, &p.G))
		out.Sub(out, t.Mul(l, k0)).Sub(out, t.Mul(r, k1))
		return
	}

	// Collect the same negative prefix for every z in the (z,L) basis.
	cross, lin := &s.tmp[7], &s.tmp[8]
	cross.Add(&p.E, t.Mul(w, &p.I))
	lin.Mul(w, &p.F).Mul(lin, three).Add(lin, &p.C)
	lin.Add(lin, t.Mul(m, &p.J))
	q.A.Sub(k1, k0).Sub(&q.A, k2)
	q.B.Mul(three, cross).Sub(&q.B, lin).Sub(&q.B, &p.H)
	q.C.Mul(three, k2).Sub(&q.C, k1).Sub(&q.C, &p.G)
	q.D.Sub(&p.I, &p.F).Sub(&q.D, t.Mul(w, &p.J))
	q.E.Sub(&p.H, cross)
	q.F.Sub(&p.G, k2)
	q.G.Neg(&p.J)
	q.H.Neg(&p.I)
	q.I.Neg(&p.H)
	q.J.Neg(&p.G)
}

// For reduced 0 <= a,r < d the quotient of a*n+r is at most n.
// The numerator can need 100 bits even though each output fits int64.
func splitAY(n, a, r, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(n))
	lo, carry := bits.Add64(lo, uint64(r), 0)
	q, m := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q), int64(m)
}

// A lone y term needs only the number of occupied cells. With
// a*n+r = d*h + m, level h-z contains floor((d*z+m)/a) columns.
// Strip its integral slope and repeat with the Euclidean remainder.
func (s *workAY) linearAY(out, weight, v *big.Int, n, u, a, r, d int64) {
	acc, t := &s.tmp[0], &s.tmp[1]
	acc.Mul(v, &s.n).Add(acc, t.Mul(&s.half, big.NewInt(u)))
	for a != 0 {
		h, m := splitAY(n, a, r, d)
		if h == 0 {
			break
		}
		t.Mul(big.NewInt(h-1), big.NewInt(d/a))
		t.Add(t, big.NewInt(2*(m/a))).Mul(t, big.NewInt(h)).Rsh(t, 1)
		acc.Add(acc, t)
		n, a, r, d = h, d%a, m%a, a
	}
	out.Add(out, t.Mul(acc, weight))
}

func fourthAY(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	out := new(big.Int)
	if n == 0 {
		return out
	}
	var v, rem big.Int
	v.DivMod(b, big.NewInt(d), &rem)
	if n <= 2 {
		out.Set(c[14])
		for _, i := range [...]int{9, 5, 2, 0} {
			out.Mul(out, &v).Add(out, c[i])
		}
		if n == 2 {
			// At x=1 the coefficients of each power of y simply add.
			v.Add(b, big.NewInt(a)).Div(&v, big.NewInt(d))
			rem.Set(c[14])
			for j := 3; j >= 0; j-- {
				rem.Mul(&rem, &v)
				for k := j; k <= 4; k++ {
					rem.Add(&rem, c[k*(k+1)/2+j])
				}
			}
			out.Add(out, &rem)
		}
		return out
	}

	var s workAY
	// Differences and prefix sums together preserve the degree bound.
	mixedFourth := c[11].Sign() != 0 || c[12].Sign() != 0 || c[13].Sign() != 0 || c[14].Sign() != 0
	s.needFourth = mixedFourth || c[10].Sign() != 0
	s.powersAY(n)
	u, a := a/d, a%d
	if a < 0 {
		u--
		a += d
	}
	r := rem.Int64()
	if !mixedFourth && c[4].Sign() == 0 && c[5].Sign() == 0 &&
		c[7].Sign() == 0 && c[8].Sign() == 0 && c[9].Sign() == 0 {
		s.pureAY(out, &c)
		if c[2].Sign() != 0 {
			s.linearAY(out, c[2], &v, n, u, a, r, d)
		}
		return out
	}
	// These tests avoid forming a*(n-1) in signed arithmetic.
	straight := a <= (d-1-r)/(n-1)
	if straight || d-a <= r/(n-1) {
		if !straight {
			u++
		}
		s.affineAY(out, big.NewInt(u), &v, &c)
		return out
	}
	s.pureAY(out, &c)
	s.needFourth = mixedFourth
	twelve := big.NewInt(12)
	out.Mul(out, twelve)
	var left, right polyAY
	p, q := &left, &right
	p.A.Mul(c[2], twelve)
	p.B.Mul(c[4], big.NewInt(6))
	p.C.Mul(c[5], twelve)
	p.D.Lsh(c[7], 1)
	p.E.Lsh(c[8], 1)
	p.F.Mul(c[9], big.NewInt(6))
	p.G.Mul(c[11], big.NewInt(3))
	p.H.Lsh(c[12], 1)
	p.I.Mul(c[13], big.NewInt(3))
	p.J.Mul(c[14], twelve)

	var top big.Int
	for {
		if 2*a > d {
			// Reflect the floor via -floor(z/d)=floor((d-1-z)/d).
			// Negate only odd powers of y in our private buffers.
			u, a, r = -u-1, d-a, d-1-r
			v.Neg(&v)
			p.A.Neg(&p.A)
			p.B.Neg(&p.B)
			p.D.Neg(&p.D)
			p.F.Neg(&p.F)
			p.G.Neg(&p.G)
			p.I.Neg(&p.I)
		}
		height, _ := splitAY(n-1, a, r, d)
		if u != 0 {
			p.shearAY(out, big.NewInt(u), &s)
		}
		top.Add(&v, big.NewInt(height))
		if top.Sign() != 0 {
			p.edgeAY(out, &top, &s)
		}
		if height == 0 {
			break
		}

		// L(z) = floor((d*z + offset)/a). Every reduction at least
		// halves the divisor. offset < 2*d, and L(0) <= n-1.
		offset := d - r + a - 1
		if height <= 2 {
			p.transposeAY(q, &v, &s, out, offset/a)
			if height == 2 {
				// Evaluate the next difference at v+1 and its own crossing.
				v.Add(&v, big.NewInt(1))
				p.transposeAY(q, &v, &s, out, (offset+d)/a)
			}
			break
		}
		p.transposeAY(q, &v, &s, out, 0)
		p, q = q, p
		v.SetInt64(offset / a)
		n, u, a, d, r = height, d/a, d%a, a, offset%a
		s.powersAY(n)
	}
	return out.Quo(out, twelve)
}
