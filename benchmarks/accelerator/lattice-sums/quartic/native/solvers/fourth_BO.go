package main

import (
	"math/big"
	"math/bits"
)

// Keep the cubic forward difference D(x,y) = P(x,y+1)-P(x,y).
// Rows in increasing powers of y are A..D, E..G, H..I and J.
// A strip exchange transposes these ten coefficients by moving only
// pointers. The initial edge reads input pointers directly. The first
// exchange replaces all of them with private coefficient storage.
type diffBO [10]*big.Int

type workBO struct {
	powers                        [5]big.Int
	temp, acc, left, right, prior big.Int
	l, m, p, q, r                 big.Int
}

func macBO(dst, a, b, temp *big.Int) {
	if a.Sign() != 0 && b.Sign() != 0 {
		dst.Add(dst, temp.Mul(a, b))
	}
}

// Power sums on [0,n). In the small branch the largest product
// s2*(6*s1-1) is below n^5 <= 2^60.
func (w *workBO) momentsBO(n int64, fourth bool) {
	s := &w.powers
	s[0].SetInt64(n)
	if n <= 4096 {
		t := n * (n - 1) / 2
		square := t * (2*n - 1) / 3
		s[1].SetInt64(t)
		s[2].SetInt64(square)
		s[3].SetInt64(t * t)
		if fourth {
			s[4].SetInt64(square * (6*t - 1) / 5)
		}
		return
	}
	s[1].Mul(&s[0], w.temp.SetInt64(n-1))
	s[1].Rsh(&s[1], 1)
	s[2].Mul(&s[1], w.temp.SetInt64(2*n-1))
	s[2].Quo(&s[2], big.NewInt(3))
	s[3].Mul(&s[1], &s[1])
	if fourth {
		w.temp.Mul(&s[1], big.NewInt(6))
		w.temp.Sub(&w.temp, big.NewInt(1))
		s[4].Mul(&s[2], &w.temp)
		s[4].Quo(&s[4], big.NewInt(5))
	}
}

// Initially sum the original y-dependent terms on t=u*x+r by Horner
// substitution. Later, sum the discrete primitive. With D=X+Y*y+Z*y^2+J*y^3
// and X,Y,Z polynomials in x, its value in units of 1/12 is
// t*(12X+(t-1)*(6Y-2Z+t*(4Z+3(t-1)*J))). This identity works at
// negative t as well. Expand just the cubic inside the first factor.
func (w *workBO) edgeBO(f *diffBO, u, r *big.Int, original bool) *big.Int {
	w.acc.SetInt64(0)
	if u.Sign() == 0 && r.Sign() == 0 {
		return &w.acc
	}
	tmp := &w.temp
	rm := r
	if original {
		w.l.Set(f[7])
		macBO(&w.l, r, f[9], tmp)
		w.m.Set(f[8])
		macBO(&w.m, u, f[9], tmp)
		w.p.Set(f[4])
		w.q.Set(f[5])
		w.r.Set(f[6])
	} else {
		rm = w.prior.Sub(r, big.NewInt(1))
		w.left.Mul(big.NewInt(3), f[9])
		w.l.Lsh(f[7], 2)
		macBO(&w.l, rm, &w.left, tmp)
		w.m.Lsh(f[8], 2)
		macBO(&w.m, u, &w.left, tmp)
		w.p.Mul(f[4], big.NewInt(6))
		w.p.Sub(&w.p, tmp.Lsh(f[7], 1))
		w.q.Mul(f[5], big.NewInt(6))
		w.q.Sub(&w.q, tmp.Lsh(f[8], 1))
		w.r.Mul(f[6], big.NewInt(6))
	}
	macBO(&w.p, r, &w.l, tmp)
	macBO(&w.q, u, &w.l, tmp)
	macBO(&w.q, r, &w.m, tmp)
	macBO(&w.r, u, &w.m, tmp)

	middle := [3]*big.Int{&w.p, &w.q, &w.r}
	for k := 0; k < 4; k++ {
		if original {
			w.left.Set(f[k])
		} else {
			w.left.Mul(f[k], big.NewInt(12))
		}
		if k < 3 {
			macBO(&w.left, rm, middle[k], tmp)
		}
		if k > 0 {
			macBO(&w.left, u, middle[k-1], tmp)
		}
		if w.left.Sign() == 0 {
			continue
		}
		w.right.Mul(r, &w.powers[k])
		macBO(&w.right, u, &w.powers[k+1], tmp)
		macBO(&w.acc, &w.left, &w.right, tmp)
	}
	return &w.acc
}

// Shift y by the linear polynomial v+u*x via repeated Horner steps.
// Each descending pass updates one fewer row, giving multiplicities
// 1,2,3 in the linear term and 1,3 in the quadratic term.
func (w *workBO) shiftBO(f *diffBO, u, v *big.Int, flip bool) {
	tmp := &w.temp
	for pass := 0; pass < 3; pass++ {
		macBO(f[7], v, f[9], tmp)
		macBO(f[8], u, f[9], tmp)
		if pass == 2 {
			break
		}
		macBO(f[4], v, f[7], tmp)
		macBO(f[5], u, f[7], tmp)
		macBO(f[5], v, f[8], tmp)
		macBO(f[6], u, f[8], tmp)
		if pass == 1 {
			continue
		}
		for i := 0; i < 3; i++ {
			macBO(f[i], v, f[4+i], tmp)
			macBO(f[i+1], u, f[4+i], tmp)
		}
	}
	if flip {
		for _, i := range [...]int{4, 5, 6, 9} {
			f[i].Neg(f[i])
		}
	}
}

// At most two missing rows. Their indices are 0 and optionally 1,
// so the shifted cubic needs no multiplication by powers of the row.
func (w *workBO) tailBO(f *diffBO, h, start, a, d int64) *big.Int {
	w.acc.SetInt64(0)
	for z := int64(0); z < h; z++ {
		w.momentsBO((start+z*d)/a, false)
		for i := 0; i < 4; i++ {
			macBO(&w.acc, f[i], &w.powers[i], &w.temp)
		}
		if z == 1 {
			for k, i := range [...]int{0, 1, 2, 0, 1, 0} {
				macBO(&w.acc, f[4+k], &w.powers[i], &w.temp)
			}
		}
	}
	return w.acc.Mul(&w.acc, big.NewInt(12))
}

func (w *workBO) differenceBO(f *diffBO, c *[15]*big.Int) {
	// Forward differences of y, y^2, y^3 and y^4.
	f[0].Add(c[2], c[5])
	f[0].Add(f[0], c[9])
	f[0].Add(f[0], c[14])
	f[1].Add(c[4], c[8])
	f[1].Add(f[1], c[13])
	f[2].Add(c[7], c[12])
	f[3].Set(c[11])
	f[4].Lsh(c[5], 1)
	macBO(f[4], big.NewInt(3), c[9], &w.temp)
	macBO(f[4], big.NewInt(4), c[14], &w.temp)
	f[5].Lsh(c[8], 1)
	macBO(f[5], big.NewInt(3), c[13], &w.temp)
	f[6].Lsh(c[12], 1)
	f[7].Mul(c[9], big.NewInt(3))
	macBO(f[7], big.NewInt(6), c[14], &w.temp)
	f[8].Mul(c[13], big.NewInt(3))
	f[9].Lsh(c[14], 2)
}

func fourthBO(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	if n <= 3 {
		// At x=0,1,2 every power of x is zero, one or a bit shift.
		// The only machine product involving a has magnitude <= 2*10^15.
		var y, value, shifted big.Int
		for x := int64(0); x < n; x++ {
			y.SetInt64(x * a)
			y.Add(&y, b)
			y.Div(&y, big.NewInt(d))
			value.Set(c[14])
			for j := 3; j >= 0; j-- {
				value.Mul(&value, &y)
				for i := 0; i+j <= 4; i++ {
					degree := i + j
					coefficient := c[degree*(degree+1)/2+j]
					if x == 2 && i > 0 {
						coefficient = shifted.Lsh(coefficient, uint(i))
					}
					value.Add(&value, coefficient)
					if x == 0 {
						break
					}
				}
			}
			total.Add(total, &value)
		}
		return total
	}
	need4 := c[11].Sign() != 0 || c[12].Sign() != 0 || c[13].Sign() != 0 || c[14].Sign() != 0
	var w workBO
	w.momentsBO(n, need4 || c[10].Sign() != 0)
	// Terms free of y contribute only in the initial sum.
	for k, i := range [...]int{0, 1, 3, 6, 10} {
		macBO(total, c[i], &w.powers[k], &w.temp)
	}
	var space [10]big.Int
	var f diffBO
	nonzero := false
	for i, j := range [...]int{2, 4, 7, 11, 5, 8, 12, 9, 13, 14} {
		f[i] = c[j]
		if c[j].Sign() != 0 {
			nonzero = true
		}
	}
	if !nonzero {
		return total
	}
	original := true
	var v, rem big.Int
	v.DivMod(b, big.NewInt(d), &rem)
	beta := rem.Int64()
	var u, r big.Int
	negative := false
	for {
		// y = q*x+v +/- floor((a*x+beta)/d), 0 <= a <= d/2.
		// Reflect a large positive remainder about the next integer.
		q := a / d
		a %= d
		if a < 0 {
			q--
			a += d
		}
		flip := a+a > d
		if flip {
			q++
			a = d - a
			beta = d - 1 - beta
		}
		u.SetInt64(q)
		// The numerator may require 100 bits. Its quotient is at most
		// n-1, so the high limb is strictly smaller than d.
		hi, lo := bits.Mul64(uint64(a), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(beta), 0)
		height, _ := bits.Div64(hi+carry, lo, uint64(d))
		h := int64(height)
		r.SetInt64(h)
		if flip {
			r.Sub(&v, &r)
		} else {
			r.Add(&v, &r)
		}
		edge := w.edgeBO(&f, &u, &r, original)
		if negative {
			total.Sub(total, edge)
		} else {
			total.Add(total, edge)
		}
		if original {
			if h == 0 {
				return total
			}
			// Detach every coefficient before any in-place operations.
			for i := range f {
				f[i] = &space[i]
			}
			w.differenceBO(&f, &c)
			total.Mul(total, big.NewInt(12))
			original = false
		} else if h == 0 {
			break
		}

		// Level z+1 is absent for the first L(z)=(d*z+start)//a
		// columns. Subtract their differences at q*x+v+z. With a
		// reflected residual add the differences at q*x+v-1-z.
		start := d - beta + a - 1
		if flip {
			v.Sub(&v, big.NewInt(1))
		} else {
			negative = !negative
		}
		w.shiftBO(&f, &u, &v, flip)
		if h <= 2 {
			tail := w.tailBO(&f, h, start, a, d)
			if negative {
				total.Sub(total, tail)
			} else {
				total.Add(total, tail)
			}
			break
		}
		// Transpose the cubic. Its primitive over the missing columns
		// is now the next polynomial in z and L(z). The denominator
		// at least halves, and start < 2*d fits in int64.
		f[1], f[4] = f[4], f[1]
		f[2], f[7] = f[7], f[2]
		f[3], f[9] = f[9], f[3]
		f[6], f[8] = f[8], f[6]
		n, a, d = h, d, a
		v.SetInt64(start / d)
		beta = start % d
		w.momentsBO(n, need4)
	}
	return total.Quo(total, big.NewInt(12))
}
