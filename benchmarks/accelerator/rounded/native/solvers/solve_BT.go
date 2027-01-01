package main

import (
	"math/big"
	"math/bits"
)

// Positive denominator. Keep the remainder nonnegative on descending lines.
func splitBT(z, d int64) (int64, int64) {
	q, r := z/d, z%d
	if r < 0 {
		q--
		r += d
	}
	return q, r
}

// With 0 <= a,b < d the product plus b fits 101 bits, and its quotient
// is at most n <= 10^15. The high word is therefore smaller than d.
func heightBT(n, a, b, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(n))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	hi += carry
	if hi == 0 {
		return int64(lo / uint64(d)), int64(lo % uint64(d))
	}
	q, r := bits.Div64(hi, lo, uint64(d))
	return int64(q), int64(r)
}

func triangleBT(t *big.Int, n int64) {
	hi, lo := bits.Mul64(uint64(n), uint64(n-1))
	if hi == 0 {
		t.SetUint64(lo >> 1)
	} else {
		t.Mul(big.NewInt(n), big.NewInt(n-1)).Rsh(t, 1)
	}
}

func solveBT(n, a, b, d int64, c [10]int64) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	if n <= 2 {
		y, _ := splitBT(b, d)
		stop := big.NewInt(y)
		total.SetInt64(c[9])
		for _, i := range [...]int{5, 2, 0} {
			total.Mul(total, stop).Add(total, big.NewInt(c[i]))
		}
		if n == 2 {
			// At x=1 the coefficients for each y power simply add.
			y, _ = splitBT(a+b, d)
			stop.SetInt64(y)
			term := big.NewInt(c[9])
			for _, v := range [...]int64{c[5] + c[8], c[2] + c[4] + c[7], c[0] + c[1] + c[3] + c[6]} {
				term.Mul(term, stop).Add(term, big.NewInt(v))
			}
			total.Add(total, term)
		}
		return total
	}

	// All values involving products of large inputs use big integers.
	// The shared temporary never aliases an argument of add.
	var tri, tmp, z big.Int
	add := func(dst, x, y *big.Int) {
		if x.Sign() != 0 && y.Sign() != 0 {
			dst.Add(dst, tmp.Mul(x, y))
		}
	}
	triangleBT(&tri, n)
	total.Mul(big.NewInt(n), big.NewInt(c[0]))
	add(total, &tri, big.NewInt(c[1]))
	if c[3] != 0 {
		z.Mul(&tri, big.NewInt(2*n-1)).Quo(&z, big.NewInt(3))
		add(total, &z, big.NewInt(c[3]))
	}
	if c[6] != 0 {
		add(total, z.Mul(&tri, &tri), big.NewInt(c[6]))
	}

	// For a single linear y term, count strips in reverse order.
	if c[4]|c[5]|c[7]|c[8]|c[9] == 0 {
		if c[2] == 0 {
			return total
		}
		var count big.Int
		for {
			u, ar := splitBT(a, d)
			v, br := splitBT(b, d)
			add(&count, &tri, big.NewInt(u))
			add(&count, big.NewInt(n), big.NewInt(v))
			n, b = heightBT(n, ar, br, d)
			if n == 0 {
				break
			}
			a, d = d, ar
			triangleBT(&tri, n)
		}
		add(total, &count, big.NewInt(c[2]))
		return total
	}

	// B_i denotes the binomial polynomial of order i. The remaining cost
	// is (p+qx+sB_2(x))y + (r+tx)B_2(y) + wB_3(y).
	p, q := big.NewInt(c[2]+c[5]+c[9]), big.NewInt(c[4]+c[7]+c[8])
	r, s := big.NewInt(2*c[5]+6*c[9]), big.NewInt(2*c[7])
	t, w := big.NewInt(2*c[8]), big.NewInt(6*c[9])
	var part, f0, f1, f2, g0, g1 big.Int
	positive := true
	for {
		u, ar := splitBT(a, d)
		v, br := splitBT(b, d)
		h, _ := heightBT(n-1, ar, br, d)
		if h == 0 && u == 0 && v == 0 {
			return total // Every remaining term contains a factor y.
		}
		// The new offset is below 2d. Hence |u| <= 10^15,
		// |v| <= 2*10^15 and |k| <= 3*10^15 throughout.
		k := v + h
		U := big.NewInt(u)
		// Sum B_i(x)*Y and B_i(x)*B_2(Y) on the upper line Y=ux+k.
		// The divisions in these moment formulas, including the halves
		// computed by shifts, are exact even for negative Y.
		f0.Mul(&tri, U)
		add(&f0, big.NewInt(n), big.NewInt(k))
		part.Mul(p, &f0)
		if q.Sign() != 0 || r.Sign() != 0 || t.Sign() != 0 || w.Sign() != 0 {
			f1.Mul(big.NewInt(2*n-1), U).Add(&f1, big.NewInt(3*k))
			f1.Mul(&f1, &tri).Quo(&f1, big.NewInt(3))
			add(&part, q, &f1)
			if r.Sign() != 0 || w.Sign() != 0 {
				g0.Mul(U, &f1)
				add(&g0, big.NewInt(k-1), &f0)
				g0.Rsh(&g0, 1)
				add(&part, r, &g0)
			}
		}
		if s.Sign() != 0 || t.Sign() != 0 || w.Sign() != 0 {
			f2.Mul(big.NewInt(3*n-1), U).Add(&f2, big.NewInt(4*k))
			f2.Mul(&f2, big.NewInt(n-2)).Mul(&f2, &tri).Quo(&f2, big.NewInt(12))
			add(&part, s, &f2)
			if t.Sign() != 0 || w.Sign() != 0 {
				g1.Mul(big.NewInt(u+k-1), &f1).Rsh(&g1, 1)
				add(&g1, U, &f2)
				add(&part, t, &g1)
				if w.Sign() != 0 {
					z.Mul(U, &g1)
					add(&z, big.NewInt(k-2), &g0)
					add(&part, w, z.Quo(&z, big.NewInt(3)))
				}
			}
		}
		if positive {
			total.Add(total, &part)
		} else {
			total.Sub(total, &part)
		}
		if h == 0 {
			return total
		}

		// Substitute y=ux+v+residual. Only terms in the residual survive.
		if r.Sign() != 0 {
			add(p, r, big.NewInt(v))
			add(q, r, U)
		}
		if t.Sign() != 0 {
			add(q, t, big.NewInt(u+v))
			add(s, t, big.NewInt(2*u))
		}
		if w.Sign() != 0 {
			z.Mul(big.NewInt(v), big.NewInt(v-1)).Rsh(&z, 1)
			add(p, w, &z)
			z.Mul(U, big.NewInt(u+2*v-1)).Rsh(&z, 1)
			add(q, w, &z)
			add(r, w, big.NewInt(v))
			add(s, w, z.Mul(U, U))
			add(t, w, U)
		}
		// At strip j the missing prefix has length L=(d*j+offset)//ar.
		// B_i(x)*B_k(residual) contributes B_(k-1)(j)*B_(i+1)(L).
		offset := d - br + ar - 1
		if h == 1 {
			length := offset / ar
			triangleBT(&tri, length)
			part.Mul(p, big.NewInt(length))
			add(&part, q, &tri)
			if s.Sign() != 0 {
				z.Mul(&tri, big.NewInt(length-2)).Quo(&z, big.NewInt(3))
				add(&part, s, &z)
			}
			if positive {
				return total.Sub(total, &part)
			}
			return total.Add(total, &part)
		}
		q, r = r, q
		s, w = w, s
		if h == 2 {
			s.SetInt64(0) // B_2(j) vanishes for j=0 and j=1.
		}
		positive = !positive
		n, a, b, d = h, d, offset, ar
		triangleBT(&tri, n)
	}
}
