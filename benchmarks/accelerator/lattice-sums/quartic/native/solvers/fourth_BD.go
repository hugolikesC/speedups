package main

import (
	"math/big"
	"math/bits"
)

// Keep the cubic increment F(x,j) = P(x,j+1)-P(x,j) after the first
// reduction. Each later problem asks for the signed sum of F over the
// rows below a floor. Only the increment changes coordinates, so all
// coefficient updates are integral. Swap pointers to local values when
// exchanging axes. No input integer is ever a receiver.
type deltaBD [10]*big.Int

type workBD struct {
	m                     [5]big.Int
	tmp, aux, part, saved big.Int
}

// m[i] = sum of x^i for 0 <= x < n. The largest word-sized factor is 2*n-1.
func (s *workBD) momentsBD(n int64, degree int) {
	m, t := &s.m, &s.tmp
	m[0].SetInt64(n)
	if degree == 0 {
		return
	}
	m[1].Mul(&m[0], t.SetInt64(n-1))
	m[1].Rsh(&m[1], 1)
	if degree == 1 {
		return
	}
	m[2].Mul(&m[1], t.SetInt64(2*n-1))
	m[2].Quo(&m[2], big.NewInt(3))
	if degree == 2 {
		return
	}
	m[3].Mul(&m[1], &m[1])
	if degree == 4 {
		t.Mul(&m[1], big.NewInt(6))
		t.Sub(t, big.NewInt(1))
		m[4].Mul(&m[2], t)
		m[4].Quo(&m[4], big.NewInt(5))
	}
}

// Multiply the weight inside each moment by k+u*x. Move left to
// right so that m[i+1] still holds its original value.
func (s *workBD) timesBD(k, u *big.Int, length int) {
	for i := 0; i < length; i++ {
		z := &s.m[i]
		s.tmp.Mul(u, &s.m[i+1])
		z.Mul(z, k)
		z.Add(z, &s.tmp)
	}
}

func (s *workBD) dotBD(out *big.Int, row ...*big.Int) {
	for i, c := range row {
		if c.Sign() != 0 {
			out.Add(out, s.tmp.Mul(c, &s.m[i]))
		}
	}
}

// F has rows in ascending j degree, each in ascending x degree.
// Its basis is 1,x,x²,x³, j,xj,x²j, j²,xj², j³.
func (f *deltaBD) initBD(c *[15]*big.Int) {
	f[0].Add(c[2], c[5])
	f[0].Add(f[0], c[9])
	f[0].Add(f[0], c[14])
	f[1].Add(c[4], c[8])
	f[1].Add(f[1], c[13])
	f[2].Add(c[7], c[12])
	f[3].Set(c[11])
	f[9].Lsh(c[14], 2)
	f[8].Mul(c[13], big.NewInt(3))
	f[7].Mul(c[9], big.NewInt(3))
	f[6].Lsh(c[12], 1)
	f[5].Lsh(c[8], 1)
	f[5].Add(f[5], f[8])
	f[4].Lsh(c[5], 1)
	f[4].Add(f[4], f[7])
	f[4].Add(f[4], f[9])
	var extra big.Int
	f[7].Add(f[7], extra.Mul(c[14], big.NewInt(6)))
}

// Substitute j+k or j+k*x for j. In the first case group by x degree,
// in the second by total degree. In both cases the same three short
// Horner updates translate one cubic, one quadratic and one linear row.
func (f *deltaBD) moveBD(s *workBD, k *big.Int, shear bool) {
	if k.Sign() == 0 {
		return
	}
	a, b, c, d := f[0], f[4], f[7], f[9]
	e, g, h := f[1], f[5], f[8]
	i, j := f[2], f[6]
	if shear {
		a, b, c = f[3], f[6], f[8]
		e, h = f[2], f[7]
		i, j = f[1], f[4]
	}
	t, step := &s.tmp, &s.aux
	step.Mul(k, d)
	c.Add(c, step)
	b.Add(b, t.Mul(k, c))
	a.Add(a, t.Mul(k, b))
	c.Add(c, step)
	b.Add(b, t.Mul(k, c))
	c.Add(c, step)
	step.Mul(k, h)
	g.Add(g, step)
	e.Add(e, t.Mul(k, g))
	g.Add(g, step)
	i.Add(i, t.Mul(k, j))
}

// For w=k+u*x, form the moments of w, Q=w(w-1), Z=Q(2w-1).
// The signed sums of 1,j,j²,j³ below w are respectively w, Q/2,
// Z/6 and ((2w-1)Z-Q)/16. These identities hold even for negative w.
// k is local scratch from the current reduction.
func (s *workBD) edgeBD(edge *big.Int, f *deltaBD, k, u *big.Int, order int) {
	edge.SetInt64(0)
	s.timesBD(k, u, order)
	s.dotBD(edge, f[:4]...)
	quadratic := f[7].Sign() != 0 || f[8].Sign() != 0 || f[9].Sign() != 0
	if !quadratic && f[4].Sign() == 0 && f[5].Sign() == 0 && f[6].Sign() == 0 {
		return
	}
	k.Sub(k, big.NewInt(1))
	s.timesBD(k, u, order-1)
	p := s.part.SetInt64(0)
	s.dotBD(p, f[4:7]...)
	edge.Add(edge, p.Rsh(p, 1))
	if !quadratic {
		return
	}
	if f[9].Sign() != 0 {
		s.saved.Set(&s.m[0])
	}
	k.Lsh(k, 1)
	k.Add(k, big.NewInt(1))
	twice := s.aux.Lsh(u, 1)
	s.timesBD(k, twice, order-2)
	p.SetInt64(0)
	s.dotBD(p, f[7:9]...)
	edge.Add(edge, p.Quo(p, big.NewInt(6)))
	if f[9].Sign() != 0 {
		s.timesBD(k, twice, 1)
		p.Sub(&s.m[0], &s.saved)
		p.Rsh(p, 4)
		edge.Add(edge, s.tmp.Mul(p, f[9]))
	}
}

// A fixed cutoff avoids reducing tiny inputs. Here |a*x| <= 3*10^15.
func tinyBD(n, a int64, b *big.Int, d int64, c *[15]*big.Int) *big.Int {
	var out, x, y, row, value big.Int
	for i := int64(0); i < n; i++ {
		x.SetInt64(i)
		y.SetInt64(a * i)
		y.Add(&y, b)
		y.Div(&y, big.NewInt(d))
		value.Set(c[14])
		for j := 3; j >= 0; j-- {
			if i == 0 {
				row.Set(c[j*(j+3)/2])
			} else {
				row.Set(c[10+j])
				for degree := 3; degree >= j; degree-- {
					row.Mul(&row, &x)
					row.Add(&row, c[degree*(degree+1)/2+j])
				}
			}
			value.Mul(&value, &y)
			value.Add(&value, &row)
		}
		out.Add(&out, &value)
	}
	return &out
}

// fourthBD sums the supplied quartic at y=floor((a*x+b)/d), 0<=x<n.
// Fill a staircase with its final height, then correct the missing rows.
// The signed increments let the next problem exchange rows and columns.
func fourthBD(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	if n <= 4 {
		return tinyBD(n, a, b, d, &c)
	}

	// Evaluate pure x terms now. Delay construction of F until a
	// nonempty staircase actually requires a change of coordinates.
	var s workBD
	var total, edge, u, v, k, rem big.Int
	pure := [5]*big.Int{c[0], c[1], c[3], c[6], c[10]}
	rows := [4][]*big.Int{
		{c[2], c[4], c[7], c[11]}, {c[5], c[8], c[12]}, {c[9], c[13]}, {c[14]},
	}
	// Track both y degree and total degree of the y-dependent part.
	// After the first pass every substitution preserves the latter
	// bound, even if a higher pure x power was present initially.
	degree, order := 0, 0
	for j, row := range rows {
		for i := len(row) - 1; i >= 0; i-- {
			if row[i].Sign() != 0 {
				degree = j + 1
				if i+degree > order {
					order = i + degree
				}
				break
			}
		}
	}
	initial := order
	for i := 4; i > order; i-- {
		if pure[i].Sign() != 0 {
			initial = i
			break
		}
	}
	s.momentsBD(n, initial)
	s.dotBD(&total, pure[:]...)
	if degree == 0 {
		return &total
	}

	var cells [10]big.Int
	var f deltaBD
	v.DivMod(b, big.NewInt(d), &rem)
	offset := rem.Int64()
	first, negative := true, false
	for {
		// Nearest integer slope and a nondecreasing residual z.
		// The true height is u*x+v+z, or u*x+v-z after reflection.
		q, r := a/d, a%d
		if r < 0 {
			q--
			r += d
		}
		// floor((r*x+s)/d) = x-floor(((d-r)*x+d-1-s)/d).
		reflect := 2*r > d
		if reflect {
			q++
			r = d - r
			offset = d - 1 - offset
		}
		u.SetInt64(q)
		// Use a double word for the product. Since 0<=r,offset<d the
		// quotient is at most n-1 and fits a signed word.
		hi, lo := bits.Mul64(uint64(r), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(offset), 0)
		height, _ := bits.Div64(hi+carry, lo, uint64(d))
		h := int64(height)
		k.SetInt64(h)
		if reflect {
			k.Sub(&v, &k)
		} else {
			k.Add(&v, &k)
		}

		// Fill the residual all the way to h.
		if first {
			if q != 0 {
				for j, row := range rows[:degree] {
					s.timesBD(&k, &u, order-j)
					s.dotBD(&total, row...)
				}
			} else if k.Sign() != 0 {
				// A horizontal edge only needs one multiplication by k
				// per row of coefficients. The x moments stay intact.
				for j := degree - 1; j >= 0; j-- {
					s.dotBD(&edge, rows[j]...)
					edge.Mul(&edge, &k)
				}
				total.Add(&total, &edge)
			}
		} else {
			s.momentsBD(n, order)
			s.edgeBD(&edge, &f, &k, &u, order)
			if negative {
				total.Sub(&total, &edge)
			} else {
				total.Add(&total, &edge)
			}
		}
		if h == 0 {
			return &total
		}
		if first {
			for i := range cells {
				f[i] = &cells[i]
			}
			f.initBD(&c)
			first = false
		}

		// The missing rows subtract F(x,u*x+v+j), or add
		// F(x,u*x+v-1-j) on reflection.
		if reflect {
			v.Sub(&v, big.NewInt(1))
		} else {
			negative = !negative
		}
		if order == 2 {
			// The increment is affine in both coordinates.
			f[0].Add(f[0], s.tmp.Mul(&v, f[4]))
			f[1].Add(f[1], s.tmp.Mul(&u, f[4]))
		} else if order > 2 {
			f.moveBD(&s, &v, false)
			f.moveBD(&s, &u, true)
		}
		if reflect {
			for _, p := range f[4:7] {
				p.Neg(p)
			}
			f[9].Neg(f[9])
		}

		// z<=j exactly for x < floor((d*j+next)/r). Here r>0 and
		// next+d < 3*d <= 3*10^15. Finish a tiny row count directly.
		next := d - offset + r - 1
		if h <= 2 {
			s.momentsBD(next/r, order-1)
			edge.SetInt64(0)
			s.dotBD(&edge, f[:4]...)
			if h == 2 {
				f[0].Add(f[0], f[4])
				f[0].Add(f[0], f[7])
				f[0].Add(f[0], f[9])
				f[1].Add(f[1], f[5])
				f[1].Add(f[1], f[8])
				f[2].Add(f[2], f[6])
				s.momentsBD((next+d)/r, order-1)
				s.dotBD(&edge, f[:4]...)
			}
			if negative {
				return total.Sub(&total, &edge)
			}
			return total.Add(&total, &edge)
		}

		// Transpose the cubic increment. The next divisor r is at
		// most half of d, so the number of steps is logarithmic.
		f[1], f[4] = f[4], f[1]
		f[2], f[7] = f[7], f[2]
		f[3], f[9] = f[9], f[3]
		f[6], f[8] = f[8], f[6]
		n, a, d = h, d, r
		v.SetInt64(next / d)
		offset = next % d
	}
}
