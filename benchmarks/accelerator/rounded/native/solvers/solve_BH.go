package main

import (
	"math/big"
	"math/bits"
)

// Positive d. Even the direct path has |x| <= 16*10^15.
func floorBH(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// After normalization 0 <= a,b < d and 0 <= n <= 10^15. Thus the dividend
// fits in 100 bits and the quotient cannot exceed n.
func heightBH(a, n, b, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(n))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	hi += carry
	if hi == 0 {
		return int64(lo / uint64(d)), int64(lo % uint64(d))
	}
	q, r := bits.Div64(hi, lo, uint64(d))
	return int64(q), int64(r)
}

// Sum y alone by reflecting the staircase. Each level contributes the
// length of its suffix, with the next denominator strictly smaller.
func linearBH(n, a, b, d int64, sum *big.Int) {
	var t big.Int
	for {
		u, ra := floorBH(a, d)
		v, rb := floorBH(b, d)
		if u != 0 || v != 0 {
			t.Mul(big.NewInt(u), big.NewInt(n-1)).Add(&t, big.NewInt(2*v))
			t.Mul(&t, big.NewInt(n)).Rsh(&t, 1)
			sum.Add(sum, &t)
		}
		n, b = heightBH(ra, n, rb, d)
		if n == 0 {
			return
		}
		a, d = d, ra
	}
}

// The bounded path sums y, xy and y² using machine integers. Here
// y = u*x + v + z, z = floor((a*x+b)/d) with normalized a and b.
// Level h-t covers the last L = floor((d*t+r)/a) positions. In the
// recursive call 0 <= L < n, preserving |u|*(n-1), |v|, n <= 10^6.
func momentsBH(n, u, v, a, b, d int64, second bool) (int64, int64, int64) {
	h, r := heightBH(a, n, b, d)
	var z, tl, ll int64
	if h > 0 {
		z, tl, ll = momentsBH(h, d/a, r/a, d%a, r%a, a, second)
	}
	tri := n * (n - 1) / 2
	y := z + u*tri + v*n
	if !second {
		return y, 0, 0
	}
	xz := ((2*n-1)*z - ll) / 2
	zz := (2*h-1)*z - 2*tl
	xy := xz + u*(tri*(2*n-1)/3) + v*tri
	// |y_i| <= 3e6. Expand y²-z² = (u*x+v)*(y+z). Each product
	// contributes at most 4e18 and zz at most 1e18, safely below 2^63.
	return y, xy, zz + u*(xy+xz) + v*(y+z)
}

func shortBH(n, a, b, d int64, c [10]int64) *big.Int {
	u, ra := floorBH(a, d)
	v, rb := floorBH(b, d)
	limit := int64(1000000) / n
	if u < -limit || u > limit || v < -1000000 || v > 1000000 {
		return nil
	}
	y, xy, yy := momentsBH(n, u, v, ra, rb, d, c[4] != 0 || c[5] != 0)
	tri := n * (n - 1) / 2
	// The three linear terms together have magnitude below 4e18.
	total := big.NewInt(c[0]*n + c[1]*tri + c[2]*y)
	var tmp big.Int
	for i, value := range [3]int64{tri * (2*n - 1) / 3, xy, yy} {
		if c[i+3] != 0 {
			total.Add(total, tmp.Mul(big.NewInt(value), big.NewInt(c[i+3])))
		}
	}
	if c[6] != 0 {
		tmp.Mul(big.NewInt(tri), big.NewInt(tri))
		total.Add(total, tmp.Mul(&tmp, big.NewInt(c[6])))
	}
	return total
}

// This workspace lives for one call. The four p registers hold a
// polynomial in x, to be summed on [0,n) without visiting its points.
type polynomialBH struct {
	p0, p1, p2, p3 big.Int
	tri, tmp       big.Int
}

func (p *polynomialBH) sumBH(n int64, total *big.Int) {
	t, tri := &p.tmp, &p.tri
	total.Add(total, t.Mul(&p.p0, big.NewInt(n)))
	if n == 1 || (p.p1.Sign() == 0 && p.p2.Sign() == 0 && p.p3.Sign() == 0) {
		return
	}
	tri.Mul(big.NewInt(n), big.NewInt(n-1)).Rsh(tri, 1)
	t.Mul(&p.p3, tri).Add(t, &p.p1).Mul(t, tri)
	total.Add(total, t)
	if p.p2.Sign() != 0 {
		t.Mul(&p.p2, tri).Mul(t, big.NewInt(2*n-1)).Quo(t, big.NewInt(3))
		total.Add(total, t)
	}
}

// dst = k*x + y. The addend must be separate from dst.
func affineBH(dst, x *big.Int, k int64, y *big.Int) {
	dst.Mul(x, big.NewInt(k)).Add(dst, y)
}

func solveBH(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if n <= 16 {
		// The endpoint numerators bound the entire line. With |y| <= 2048
		// even 16*10*10^6*2048^3 fits int64. The checks also fit since
		// 2048*d <= 2.048e18 and |a*x+b| <= 16e15.
		end, limit := a*(n-1)+b, 2048*d
		if min(b, end) >= -limit && max(b, end) <= limit {
			var sum int64
			for x := int64(0); x < n; x++ {
				y, _ := floorBH(a*x+b, d)
				sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			}
			return big.NewInt(sum)
		}
	}

	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	if !cubic && n <= 1000000 && (c[2] != 0 || c[4] != 0 || c[5] != 0) {
		if total := shortBH(n, a, b, d, c); total != nil {
			return total
		}
	}
	total := new(big.Int)
	var p polynomialBH
	if !cubic && c[4] == 0 && c[5] == 0 {
		p.p0.SetInt64(c[0])
		p.p1.SetInt64(c[1])
		p.p2.SetInt64(c[3])
		p.p3.SetInt64(c[6])
		p.sumBH(n, total)
		if c[2] != 0 {
			var y big.Int
			linearBH(n, a, b, d, &y)
			total.Add(total, y.Mul(&y, big.NewInt(c[2])))
		}
		return total
	}

	// Carry six times the residual price in the integral basis
	// A*y + 2*B*x*y + 6*C*x²*y + D*y² + 6*E*x*y² + 2*F*y³.
	A, B, C := big.NewInt(6*c[2]), big.NewInt(3*c[4]), big.NewInt(c[7])
	D, E, F := big.NewInt(6*c[5]), big.NewInt(c[8]), big.NewInt(3*c[9])
	var K, W, M, N, Q, t big.Int
	for first := true; ; first = false {
		u, ra := floorBH(a, d)
		v, rb := floorBH(b, d)
		sign := int64(1)
		if 2*ra > d {
			// Complement the remainder, preserving integer ties.
			u, ra, rb, sign = u+1, d-ra, d-1-rb, -1
		}
		h, _ := heightBH(ra, n-1, rb, d)
		z := v + sign*h
		// Each new intercept d-rb+ra-1 is below 2*10^15. Thus u,v,h
		// and their small multiples fit int64. Products use big.Int.
		affineBH(&K, D, u, B)
		if cubic {
			affineBH(&W, F, u, E)
			M.Add(E, &W)
			affineBH(&M, &M, u, C)
			affineBH(&p.p3, E, 2, &W)
			affineBH(&p.p3, &p.p3, u, t.Mul(C, big.NewInt(3)))
			p.p3.Mul(&p.p3, big.NewInt(2*u))
		} else {
			p.p3.SetInt64(0)
		}

		// Charge the top affine line y = u*x+z everywhere first.
		affineBH(&p.p0, F, 2*z, D)
		affineBH(&p.p0, &p.p0, z, A)
		p.p0.Mul(&p.p0, big.NewInt(z))
		affineBH(&p.p1, &W, 3*z, &K)
		affineBH(&p.p1, &p.p1, 2*z, t.Mul(A, big.NewInt(u)))
		p.p2.Add(B, &K).Mul(&p.p2, big.NewInt(u))
		if cubic {
			p.p2.Add(&p.p2, t.Mul(&M, big.NewInt(6*z)))
		}
		if first {
			p.p0.Add(&p.p0, big.NewInt(6*c[0]))
			p.p1.Add(&p.p1, big.NewInt(6*c[1]))
			p.p2.Add(&p.p2, big.NewInt(6*c[3]))
			p.p3.Add(&p.p3, big.NewInt(6*c[6]))
		}
		p.sumBH(n, total)
		if h == 0 {
			return total.Quo(total, big.NewInt(6))
		}

		// Subtract each level's increment on the prefix before it starts.
		// At level zero the increment is sign*(Q + 2*N*x + 6*M*x²).
		q := 2*v + sign
		affineBH(&Q, D, q, A)
		if cubic {
			affineBH(&N, &W, 3*q, &K)
			t.Mul(big.NewInt(6*v), big.NewInt(v+sign)).Add(&t, big.NewInt(2))
			Q.Add(&Q, t.Mul(&t, F))
			A.Sub(&N, &M).Sub(A, &Q)
			B.Mul(&W, big.NewInt(3)).Sub(B, D).Sub(B, t.Mul(F, big.NewInt(3*q)))
			C.Neg(F)
			D.Mul(&M, big.NewInt(3)).Sub(D, &N)
			E.Neg(&W)
			F.Neg(&M)
			if sign < 0 {
				C.Neg(C)
				F.Neg(F)
			}
		} else {
			A.Sub(&K, &Q)
			B.Neg(D)
			D.Neg(&K)
		}
		if sign < 0 {
			A.Neg(A)
			D.Neg(D)
		}
		// h>0 implies 0 < ra <= d/2, even on negative input slopes.
		n, a, b, d = h, d, d-rb+ra-1, ra
	}
}
