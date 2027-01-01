package main

import (
	"math/big"
	"math/bits"
)

// Sum an ordinary polynomial on [0,n). The triangle and the sums of
// squares, cubes and fourth powers are unbounded even when n fits int64.
func pureV(n int64, c [5]*big.Int) *big.Int {
	var size, t, s, z, w big.Int
	size.SetInt64(n)
	out := new(big.Int).Mul(&size, c[0])
	if n == 1 || (c[1].Sign() == 0 && c[2].Sign() == 0 && c[3].Sign() == 0 && c[4].Sign() == 0) {
		return out
	}
	t.Mul(&size, z.SetInt64(n-1))
	t.Rsh(&t, 1)
	out.Add(out, z.Mul(&t, c[1]))
	if c[2].Sign() != 0 || c[4].Sign() != 0 {
		s.Mul(&t, z.SetInt64(2*n-1))
		s.Quo(&s, big.NewInt(3))
		out.Add(out, z.Mul(&s, c[2]))
		if c[4].Sign() != 0 {
			w.Mul(&t, big.NewInt(6))
			w.Sub(&w, big.NewInt(1))
			z.Mul(&s, &w)
			z.Quo(&z, big.NewInt(5))
			out.Add(out, w.Mul(&z, c[4]))
		}
	}
	if c[3].Sign() != 0 {
		w.Mul(&t, &t)
		out.Add(out, z.Mul(&w, c[3]))
	}
	return out
}

// Horner substitution y = u*x+v. Traverse each x row backwards to
// preserve both old coefficients needed by the next product.
func affineV(n, u int64, v *big.Int, c [15]*big.Int) *big.Int {
	var p [5]big.Int
	var step, z big.Int
	step.SetInt64(u)
	for j := 4; j >= 0; j-- {
		for i := 4 - j; i >= 0; i-- {
			if i < 4-j {
				p[i].Mul(&p[i], v)
			}
			if i > 0 && u != 0 {
				p[i].Add(&p[i], z.Mul(&step, &p[i-1]))
			}
			p[i].Add(&p[i], c[(i+j)*(i+j+1)/2+j])
		}
	}
	return pureV(n, [5]*big.Int{&p[0], &p[1], &p[2], &p[3], &p[4]})
}

// Each degree m is a polynomial in t whose coefficient i is the
// sum of binomial(m,i)*X^i*Y^(m-i). Shifting t by u shears Y to
// Y+u*X. Repeated synthetic division produces the Taylor coefficients
// without any factorials or extra moment buffers.
func shearV(u, tmp *big.Int, row ...*big.Int) {
	for start := len(row) - 2; start >= 0; start-- {
		for i := start; i < len(row)-1; i++ {
			row[i].Add(row[i], tmp.Mul(u, row[i+1]))
		}
	}
}

type stepV struct {
	n, h, u, w int64
	flip       bool
}

// Use X=2*x+1, Y=2*y. Differences of Y powers on the odd midpoint
// grid give an integral axis exchange. Column moments do not depend on
// the possibly large cost coefficients. Contract them at the end.
func fourthV(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	pure := [5]*big.Int{c[0], c[1], c[3], c[6], c[10]}
	degree := 4
	for degree > 0 {
		j := degree * (degree + 1) / 2
		k := j + degree
		for k > j && c[k].Sign() == 0 {
			k--
		}
		if k > j {
			break
		}
		degree--
	}
	if degree == 0 {
		return pureV(n, pure)
	}

	var w, rem, z, t big.Int
	if b.IsInt64() {
		offset := b.Int64()
		q, r := offset/d, offset%d
		if r < 0 {
			q--
			r += d
		}
		w.SetInt64(q)
		rem.SetInt64(r)
	} else {
		w.DivMod(b, z.SetInt64(d), &rem)
	}
	if n <= 2 {
		// At x=0 only pure y powers survive. At x=1 all powers
		// of x contribute the same weight for each fixed power of y.
		out := new(big.Int).Set(c[14])
		for _, k := range [...]int{9, 5, 2, 0} {
			out.Add(z.Mul(out, &w), c[k])
		}
		if n == 2 {
			z.Add(b, t.SetInt64(a))
			w.Div(&z, t.SetInt64(d))
			var value big.Int
			for j := 4; j >= 0; j-- {
				value.Mul(&value, &w)
				for m := j; m <= 4; m++ {
					value.Add(&value, c[m*(m+1)/2+j])
				}
			}
			out.Add(out, &value)
		}
		return out
	}
	// Only the first intercept needs a big quotient. Later numerators'
	// constant parts are between 1 and d+a-1, below 2*10^15.
	v, r := int64(0), rem.Int64()
	// d < 2^50. Each positive-height step halves the divisor or
	// better, so there is room for every step and the base case.
	var path [52]stepV
	depth := 0
	for {
		u := a / d
		a %= d
		if a < 0 {
			a += d
			u--
		}
		flip := 2*a > d
		if flip {
			// Reflect -floor(t/d) = floor((d-1-t)/d).
			u, a, v, r = -u-1, d-a, -v, d-1-r
		}
		// a<=d/2, r<d, so the 128-bit quotient is <= n/2
		// and the high limb is strictly smaller than d.
		hi, lo := bits.Mul64(uint64(a), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(r), 0)
		hh, _ := bits.Div64(hi+carry, lo, uint64(d))
		h := int64(hh)
		if depth == 0 {
			if h == 0 {
				if flip {
					u = -u
				}
				return affineV(n, u, &w, c)
			}
			if flip {
				w.Neg(&w)
			}
			w.Lsh(&w, 1)
			w.Sub(&w, z.SetInt64(u))
		}
		path[depth] = stepV{n, h, u, 2*v - u, flip}
		depth++
		if h == 0 {
			break
		}
		// For residual level k<h, the first location above k is
		// floor((d*k + d-r+a-1)/a). Its divisor at least halves.
		off := d - r + a - 1
		if h == 1 {
			// Only k=0 survives. Encode its prefix length as a
			// constant Y and avoid division and shear at the next level.
			path[depth] = stepV{n: 1, w: 2 * (off / a)}
			depth++
			break
		}
		n, a, d = h, d, a
		v, r = off/d, off%d
	}

	var m [10]big.Int
	// A,B,C,D hold X^0..X^3 times Y, E,F,G carry Y², H,I
	// carry Y³ and J carries Y⁴, all binomially weighted.
	A, B, C, D := &m[0], &m[1], &m[2], &m[3]
	E, F, G, H, I, J := &m[4], &m[5], &m[6], &m[7], &m[8], &m[9]
	var N, U, W, p, q, s, s3, s4, edge, l, k, j big.Int
	one, three := big.NewInt(1), big.NewInt(3)
	for depth > 0 {
		depth--
		step := path[depth]
		N.SetInt64(step.n)
		if depth == 0 {
			W.Set(&w)
		} else {
			W.SetInt64(step.w)
		}
		if step.h > 0 {
			// Remove each missing strip from the top rectangle. For
			// T=2*k+1, differences of Y^j are 2,4T,6T²+2,8T³+8T.
			// For V=2*length, prefix sums of X^i are V/2, V²/4,
			// (V³-V)/6, (V⁴-2V²)/8. Combine them and rotate pointers.
			if degree >= 3 {
				H.Sub(A, H)
				C.Neg(C.Add(C, A))
				if degree == 4 {
					z.Lsh(E, 1)
					J.Sub(&z, J)
					G.Neg(G.Add(G, &z))
					z.Lsh(B, 1)
					I.Sub(&z, I)
					D.Neg(D.Add(D, &z))
				}
			}
			A.Neg(A)
			E.Neg(E)
			B.Neg(B)
			F.Neg(F)
			B, C, D, E, G, H, I, J = E, H, J, B, I, C, G, D
			// Translate the strip differences by W. Their pure X
			// component vanishes since a difference kills constants.
			if W.Sign() != 0 && degree >= 2 {
				k.Mul(&W, A)
				if degree >= 3 {
					l.Mul(z.Mul(three, B), &W)
					if degree == 4 {
						z.Add(t.Mul(three, E), j.Lsh(&k, 1))
						j.Mul(&W, &z)
						z.Add(&j, t.Lsh(H, 1))
						J.Add(J, t.Lsh(j.Mul(&W, &z), 1))
						z.Add(t.Lsh(F, 1), &l)
						I.Add(I, t.Lsh(j.Mul(&W, &z), 1))
						G.Add(G, t.Lsh(z.Mul(&W, C), 2))
					}
					j.Mul(&W, z.Add(E, &k))
					H.Add(H, t.Mul(three, &j))
					F.Add(F, &l)
				}
				E.Add(E, z.Lsh(&k, 1))
			}
		}
		// Add the full horizontal edge, then apply the shear. The
		// five pure X moments are N,p,N*q/3,s3,(N*q/3)*(3q-4)/5.
		p.Mul(&N, &N)
		q.Sub(q.Lsh(&p, 2), one)
		if degree >= 3 {
			s3.Mul(&p, z.Sub(t.Lsh(&p, 1), one))
		}
		edge.Add(&W, z.SetInt64(2*step.h))
		if edge.Sign() != 0 {
			k.Mul(&edge, &N)
			A.Add(A, &k)
			if degree >= 2 {
				B.Add(B, z.Lsh(t.Mul(&N, &k), 1))
				l.Mul(&edge, &k)
				E.Add(E, &l)
				if degree >= 3 {
					C.Add(C, z.Mul(&q, &k))
					F.Add(F, z.Mul(three, t.Mul(&N, &l)))
					k.Mul(&edge, &l)
					H.Add(H, &k)
					if degree == 4 {
						D.Add(D, z.Lsh(t.Mul(&s3, &edge), 2))
						G.Add(G, z.Lsh(t.Mul(&q, &l), 1))
						I.Add(I, z.Lsh(t.Mul(&N, &k), 2))
						J.Add(J, z.Mul(&edge, &k))
					}
				}
			}
		}
		if step.u != 0 {
			U.SetInt64(step.u)
			A.Add(A, z.Mul(&U, &p))
			if degree >= 2 {
				s.Quo(z.Mul(&N, &q), three)
				shearV(&U, &z, E, B, &s)
			}
			if degree >= 3 {
				shearV(&U, &z, H, F, C, &s3)
			}
			if degree == 4 {
				t.Sub(z.Mul(three, &q), big.NewInt(4))
				s4.Quo(z.Mul(&t, &s), big.NewInt(5))
				shearV(&U, &z, J, I, G, D, &s4)
			}
		}
		if step.flip {
			A.Neg(A)
			B.Neg(B)
			C.Neg(C)
			D.Neg(D)
			H.Neg(H)
			I.Neg(I)
		}
	}

	// Undo centering in descending X order. Each divisor removes
	// binomial(i+j,j) and the 2^(i+j) coordinate scale exactly.
	D.Sub(D, z.Lsh(t.Add(C, A), 2))
	D.Add(D, z.Mul(big.NewInt(6), B))
	C.Sub(C, z.Mul(three, t.Sub(B, A)))
	B.Sub(B, z.Lsh(A, 1))
	G.Sub(G, z.Lsh(F, 2))
	G.Add(G, z.Mul(big.NewInt(6), E))
	F.Sub(F, z.Mul(three, E))
	I.Sub(I, z.Lsh(H, 2))
	moments := [...]*big.Int{A, B, C, D, E, F, G, H, I, J}
	index := [...]int{2, 4, 7, 11, 5, 8, 12, 9, 13, 14}
	den := [...]int64{2, 8, 24, 64, 4, 24, 96, 8, 64, 16}
	out := pureV(path[0].n, pure)
	for i, raw := range moments {
		weight := c[index[i]]
		if weight.Sign() != 0 {
			t.Quo(raw, z.SetInt64(den[i]))
			out.Add(out, z.Mul(&t, weight))
		}
	}
	return out
}
