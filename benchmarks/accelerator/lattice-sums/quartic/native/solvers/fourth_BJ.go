package main

import (
	"math/big"
	"math/bits"
)

// A strip carries F(X,Y) = 8*(P(x,j+1)-P(x,j)) at odd cell centres
// X=2*x+1, Y=2*j+1. Summing from 0 to y telescopes. For negative y
// the oriented sum means the negative of the sum over y <= j < 0.
// The four rows hold the coefficients of 1,Y,Y^2,Y^3 in increasing X order.
type densityBJ [4][4]big.Int

func seedBJ(f *densityBJ, c *[15]*big.Int) {
	var t big.Int
	three := big.NewInt(3)
	a, b, h := &f[0], &f[1], &f[2]

	a[3].Set(c[11])
	t.Mul(three, c[11])
	a[2].Lsh(c[7], 1)
	a[2].Sub(&a[2], &t)
	a[1].Sub(c[4], c[7])
	a[1].Lsh(&a[1], 2)
	a[1].Add(&a[1], &t)
	a[1].Add(&a[1], c[13])
	a[0].Lsh(c[2], 3)
	a[0].Add(&a[0], t.Lsh(c[9], 1))
	for i := 1; i <= 3; i++ {
		a[0].Sub(&a[0], &a[i])
	}

	f[3][0].Lsh(c[14], 2)
	b[2].Lsh(c[12], 1)
	b[1].Sub(c[8], c[12])
	b[1].Lsh(&b[1], 2)
	b[0].Lsh(c[5], 3)
	b[0].Add(&b[0], &f[3][0])
	b[0].Sub(&b[0], &b[1])
	b[0].Sub(&b[0], &b[2])
	h[1].Mul(three, c[13])
	h[0].Mul(big.NewInt(6), c[9])
	h[0].Sub(&h[0], &h[1])
}

// Separate P(x,0). When the floor is affine, compute the entire sum
// by advancing the moments of x^i * (u*x+v)^j in place for successive j.
func baseBJ(out *big.Int, n int64, u, v *big.Int, c *[15]*big.Int, affine bool) {
	if affine && u.Sign() == 0 && v.Sign() == 0 {
		affine = false
	}
	if !affine && c[0].Sign() == 0 && c[1].Sign() == 0 && c[3].Sign() == 0 &&
		c[6].Sign() == 0 && c[10].Sign() == 0 {
		return
	}
	var m [5]big.Int
	var t, z big.Int
	m[0].SetInt64(n)
	m[1].Mul(&m[0], t.SetInt64(n-1))
	m[1].Rsh(&m[1], 1)
	m[2].Mul(&m[1], t.SetInt64(2*n-1))
	m[2].Quo(&m[2], t.SetInt64(3))
	if affine || c[6].Sign() != 0 {
		m[3].Mul(&m[1], &m[1])
	}
	if affine || c[10].Sign() != 0 {
		z.Mul(&m[1], t.SetInt64(6))
		z.Sub(&z, t.SetInt64(1))
		m[4].Mul(&m[2], &z)
		m[4].Quo(&m[4], t.SetInt64(5))
	}
	for j := 0; j <= 4; j++ {
		for i := 0; i+j <= 4; i++ {
			k := (i+j)*(i+j+1)/2 + j
			if c[k].Sign() != 0 {
				out.Add(out, t.Mul(&m[i], c[k]))
			}
			if affine && i+j < 4 {
				t.Mul(v, &m[i])
				m[i].Add(&t, z.Mul(u, &m[i+1]))
			}
		}
		if !affine {
			return
		}
	}
}

// Power sums of X=1,3,...,2n-1. Products involving n^2 or more
// stay in big integers. X^4 is unnecessary for a horizontal edge.
func momentsBJ(m *[5]big.Int, n int64, fourth bool, t, z *big.Int) {
	m[0].SetInt64(n)
	m[1].Mul(&m[0], &m[0])
	z.Lsh(&m[1], 1)
	z.Sub(z, t.SetInt64(1))
	m[3].Mul(&m[1], z)
	z.Lsh(z, 1)
	z.Add(z, t.SetInt64(1))
	m[2].Mul(&m[0], z)
	m[2].Quo(&m[2], t.SetInt64(3))
	if fourth {
		z.Mul(&m[1], t.SetInt64(48))
		z.Sub(z, t.SetInt64(40))
		t.Mul(z, &m[1])
		t.Add(t, z.SetInt64(7))
		m[4].Mul(t, &m[0])
		m[4].Quo(&m[4], t.SetInt64(15))
	}
}

// Multiply a univariate polynomial by Q=w+u*X into a disjoint buffer.
func linearBJ(out, in *[4]big.Int, k int, w, u, tmp *big.Int) {
	out[0].Mul(w, &in[0])
	for i := 1; i <= k; i++ {
		out[i].Mul(w, &in[i])
		out[i].Add(&out[i], tmp.Mul(u, &in[i-1]))
	}
	out[k+1].Mul(u, &in[k])
}

// fourthBJ sums P(x,floor((a*x+b)/d)) for 0 <= x < n. Each reduction
// removes an affine edge and transposes its correction. The next divisor
// is at most half the old one. The number of live big integers is fixed.
func fourthBJ(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	ans := new(big.Int)
	if n == 0 {
		return ans
	}
	var top, u, w, t, z, v big.Int
	if c[2].Sign() == 0 && c[4].Sign() == 0 && c[5].Sign() == 0 &&
		c[7].Sign() == 0 && c[8].Sign() == 0 && c[9].Sign() == 0 &&
		c[11].Sign() == 0 && c[12].Sign() == 0 && c[13].Sign() == 0 && c[14].Sign() == 0 {
		baseBJ(ans, n, &u, &top, &c, false)
		return ans
	}
	top.DivMod(b, t.SetInt64(d), &z)
	if n <= 2 {
		// At x=0 only the pure y terms survive. At x=1 all x powers agree.
		ans.Set(c[14])
		for _, i := range [...]int{9, 5, 2, 0} {
			ans.Add(t.Mul(ans, &top), c[i])
		}
		if n == 2 {
			top.Add(b, t.SetInt64(a))
			top.Div(&top, t.SetInt64(d))
			v.Set(c[14])
			for j := 3; j >= 0; j-- {
				v.Mul(&v, &top)
				for k := j; k <= 4; k++ {
					v.Add(&v, c[k*(k+1)/2+j])
				}
			}
			ans.Add(ans, &v)
		}
		return ans
	}

	// All scratch storage is private and reused between reductions.
	var one, two densityBJ
	cur, next := &one, &two
	var m [5]big.Int
	var l, s, middle, delta [4]big.Int
	three, six, scale := big.NewInt(3), big.NewInt(6), big.NewInt(192)
	first := true
	rem := z.Int64()
	for {
		// y = step*x + top + sign*(f(x)-h), f=floor((r*x+rem)/d).
		// Reflection uses -floor(t/d)=floor((d-1-t)/d), with sign=-1
		// for the reflected case and +1 otherwise.
		step, r := a/d, a%d
		if r < 0 {
			step--
			r += d
		}
		reflected := r+r > d
		if reflected {
			step++
			r, rem = d-r, d-1-rem
		}
		// h < n <= 10^15, so this 128-by-64 division always fits.
		hi, lo := bits.Mul64(uint64(r), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(rem), 0)
		hh, rr := bits.Div64(hi+carry, lo, uint64(d))
		h, rest := int64(hh), int64(rr)
		u.SetInt64(step)
		if reflected {
			top.Sub(&top, t.SetInt64(h))
		} else {
			top.Add(&top, t.SetInt64(h))
		}
		if first {
			baseBJ(ans, n, &u, &top, &c, h == 0)
			if h == 0 {
				return ans
			}
			seedBJ(cur, &c)
			ans.Mul(ans, scale)
			first = false
		}
		w.Lsh(&top, 1)
		w.Sub(&w, &u)
		// With F=A+B*Y+C*Y^2+D*Y^3, let L=C+QD, S=3L-C,
		// M=B+QL and T=QS. Then F(X,Q)=A+QM, and the coefficients
		// of F(X,Q+Y) above its constant term are B+T, S-C and D.
		l[0].Mul(&w, &cur[3][0])
		l[1].Mul(&u, &cur[3][0])
		for i := 0; i < 2; i++ {
			l[i].Add(&l[i], &cur[2][i])
			s[i].Mul(&l[i], three)
			s[i].Sub(&s[i], &cur[2][i])
			next[i][2].Sub(&s[i], &cur[2][i])
		}
		linearBJ(&middle, &l, 1, &w, &u, &t)
		linearBJ(&delta, &s, 1, &w, &u, &t)
		for i := 0; i < 3; i++ {
			middle[i].Add(&middle[i], &cur[1][i])
			next[i][1].Add(&delta[i], &cur[1][i])
		}
		// Reuse L's buffer for Q*M, then M's buffer for Q*T.
		edge, change := &l, &middle
		linearBJ(edge, &middle, 2, &w, &u, &t)
		linearBJ(change, &delta, 2, &w, &u, &t)
		next[0][3].Set(&cur[3][0])
		momentsBJ(&m, n, step != 0, &t, &z)

		// Q=2*(step*x+top). The sums of odd powers give
		// 24*sum_{j from 0 to Q/2 exclusive} F(X,2*j+1)
		//   = Q * (6*(A+F(X,Q)) - 2*S - Q*T).
		// Eight times the polynomial difference went into F, so
		// the fixed accumulator scale is 24*8 at every depth.
		for i := 0; i < 4; i++ {
			next[i][0].Add(&cur[0][i], &edge[i])
			z.Add(&cur[0][i], &next[i][0])
			z.Mul(&z, six)
			z.Sub(&z, &change[i])
			if i < 2 {
				z.Sub(&z, t.Lsh(&s[i], 1))
			}
			v.Mul(&w, &m[i])
			if step != 0 {
				v.Add(&v, t.Mul(&u, &m[i+1]))
			}
			ans.Add(ans, t.Mul(&z, &v))
		}
		if h == 0 {
			break
		}

		// Peel cells back from the affine edge. Strip k spans f(x)<h-k,
		// so transpose to -F(X,Q-Z), or +F(X,Q+Z) if reflected, where
		// Z=2*k+1. We already wrote the new coefficients transposed.
		if !reflected {
			for i := 0; i < 4; i++ {
				next[i][0].Neg(&next[i][0])
			}
			for i := 0; i < 2; i++ {
				next[i][2].Neg(&next[i][2])
			}
		}
		// The prefix length is floor((-d*k+d*h-rem+r-1)/r).
		// Since d*h-rem+r-1 = r*n-rest-1, we get the next intercept
		// and remainder without forming the potentially huge product.
		if h <= 2 {
			// For one or two strips sum directly at Z=1 and Z=3.
			// Here rest+k*d < 2*d fits in int64.
			v.SetInt64(0)
			for k := int64(0); k < h; k++ {
				length := n - 1 - (rest+k*d)/r
				momentsBJ(&m, length, false, &t, &z)
				for j := 0; j < 4; j++ {
					z.Set(&next[j][3-j])
					for i := 2 - j; i >= 0; i-- {
						if k == 1 {
							z.Mul(&z, three)
						}
						z.Add(&z, &next[j][i])
					}
					v.Add(&v, t.Mul(&z, &m[j]))
				}
			}
			ans.Add(ans, v.Mul(&v, big.NewInt(24)))
			break
		}
		cur, next = next, cur
		top.SetInt64(n - 1 - rest/r)
		rem = r - 1 - rest%r
		n, a, d = h, -d, r
	}
	return ans.Quo(ans, scale)
}
