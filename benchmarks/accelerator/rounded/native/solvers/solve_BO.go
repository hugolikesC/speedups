package main

import (
	"math/big"
	"math/bits"
)

// A register holds a signed value of magnitude below 2^62 or owns a
// big.Int. Wide registers can reuse their storage across reductions.
type regBO struct {
	v    int64
	wide *big.Int
}

func (z *regBO) bigBO() *big.Int {
	if z.wide == nil {
		z.wide = big.NewInt(z.v)
	}
	return z.wide
}

func (z *regBO) negBO() {
	if z.wide == nil {
		z.v = -z.v
	} else {
		z.wide.Neg(z.wide)
	}
}

func absBO(v int64) uint64 {
	mask := v >> 63
	return uint64((v ^ mask) - mask)
}

// Add k*x to z. Both summands must fit 62 magnitude bits before
// machine addition, so even the tentative result fits int64.
func (z *regBO) addBO(x *regBO, k int64, tmp *big.Int) {
	if k == 0 || x.wide == nil && x.v == 0 {
		return
	}
	if x.wide == nil && z.wide == nil {
		hi, lo := bits.Mul64(absBO(k), absBO(x.v))
		if hi == 0 && lo < 1<<62 {
			v := z.v + k*x.v
			if absBO(v) < 1<<62 {
				z.v = v
				return
			}
		}
	}
	if x.wide == nil {
		tmp.Mul(big.NewInt(k), big.NewInt(x.v))
	} else {
		tmp.Mul(big.NewInt(k), x.wide)
	}
	w := z.bigBO()
	w.Add(w, tmp)
}

// Accumulate x*y, using the same checked path for small factors.
func (z *regBO) productBO(x, y *regBO, tmp *big.Int) {
	if x.wide == nil {
		z.addBO(y, x.v, tmp)
	} else if y.wide == nil {
		z.addBO(x, y.v, tmp)
	} else {
		w := z.bigBO()
		w.Add(w, tmp.Mul(x.wide, y.wide))
	}
}

func (z *regBO) zeroBO() {
	z.v = 0
	if z.wide != nil {
		z.wide.SetInt64(0)
	}
}

// Set z to (p*x+q*y)/den. All divisions are exact power sum
// identities, valid for signed strip heights as well. Inputs are distinct
// from z, and y is optional when q is zero.
func (z *regBO) momentBO(x *regBO, p int64, y *regBO, q, den int64, tmp *big.Int) {
	z.zeroBO()
	z.addBO(x, p, tmp)
	if q != 0 {
		z.addBO(y, q, tmp)
	}
	if den != 1 {
		if z.wide == nil {
			z.v /= den
		} else {
			z.wide.Quo(z.wide, big.NewInt(den))
		}
	}
}

// Translate A+B*t+C*t² by k. The intermediate B+k*C is also
// the secant slope needed to update the constant term.
func translateBO(A, B, C *regBO, k int64, tmp *big.Int) {
	B.addBO(C, k, tmp)
	A.addBO(B, k, tmp)
	B.addBO(C, k, tmp)
}

func floorBO(v, d int64) (int64, int64) {
	q, r := v/d, v%d
	if r < 0 {
		q--
		r += d
	}
	return q, r
}

// For the small unweighted path the first doubled contribution is
// bounded by 2^20*(2^20*2^20+2*2^39) = 2^61. The remaining nonnegative
// contributions split at most n*(n+1)/2 cells. Dividends stay below
// 2^40*(2^20+1) because both n and d are nonincreasing. Reflecting
// the residual strips replaces the divisor by the slope remainder.
func countBO(n, a, b, d int64) int64 {
	var sum int64
	for {
		p, r := floorBO(a, d)
		q, s := floorBO(b, d)
		sum += n * (p*(n-1) + 2*q) / 2
		t := r*n + s
		if t < d {
			return sum
		}
		n, a, b, d = t/d, d, t%d, r
	}
}

func solveBO(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// For at most eight positions the two endpoint numerators are
	// bounded by 8*10^15. With |y| <= 4096 all partial totals fit,
	// since 8*10*10^6*4096^3 < 2^63.
	if n <= 8 && absBO(b) <= uint64(4096*d) && absBO(a*(n-1)+b) <= uint64(4096*d) {
		var sum int64
		for x := int64(0); x < n; x++ {
			y, _ := floorBO(a*x+b, d)
			sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
				y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
		}
		return big.NewInt(sum)
	}

	// P(x,y) is P(x,0) plus signed strips from 0 to y. Their weights
	// P(x,j+1)-P(x,j) are A+B*x+C*j+D*x*x+E*x*j+F*j*j.
	A := regBO{v: c[2] + c[5] + c[9]}
	B := regBO{v: c[4] + c[8]}
	C := regBO{v: 2*c[5] + 3*c[9]}
	D := regBO{v: c[7]}
	E := regBO{v: 2 * c[8]}
	F := regBO{v: 3 * c[9]}
	quadratic := D.v != 0 || E.v != 0 || F.v != 0
	weighted := quadratic || B.v != 0 || C.v != 0

	var total, x1, x2, x3, count, sx, sj, sxx, sxj, sjj regBO
	var tmp big.Int
	for first := true; ; first = false {
		m := n - 1
		size := regBO{v: n}
		if n <= 1<<20 {
			// The larger numerator is below n³, at most 2^60.
			x1 = regBO{v: n * m / 2}
			x2 = regBO{v: x1.v * (2*n - 1) / 3}
		} else {
			x1.momentBO(&size, m, nil, 0, 2, &tmp)
			if weighted || first && c[3] != 0 {
				x2.momentBO(&x1, 2*n-1, nil, 0, 3, &tmp)
			}
		}
		if quadratic || first && c[6] != 0 {
			x3.zeroBO()
			x3.productBO(&x1, &x1, &tmp)
		}
		if first {
			total.addBO(&size, c[0], &tmp)
			total.addBO(&x1, c[1], &tmp)
			total.addBO(&x2, c[3], &tmp)
			total.addBO(&x3, c[6], &tmp)
			if !weighted && A.v == 0 {
				return total.bigBO()
			}
			if !weighted && n <= 1<<20 && absBO(a) <= 1<<20 && absBO(b) <= 1<<39 && d <= 1<<40 {
				count.v = countBO(n, a, b, d)
				total.addBO(&count, A.v, &tmp)
				return total.bigBO()
			}
		}

		// y = p*x+q plus or minus a residual floor. Complementing its
		// numerator uses -floor(u/d) = floor((d-1-u)/d).
		p, r := floorBO(a, d)
		q, s := floorBO(b, d)
		reverse := 2*r > d
		if reverse {
			p++
			r, s = d-r, d-1-s
		}
		// Sum strips up to w=p*x+q. In each column sum j = w(w-1)/2
		// and sum j² = (2w-1) times sum j divided by three.
		if p != 0 || q != 0 {
			count.momentBO(&x1, p, &size, q, 1, &tmp)
			total.productBO(&A, &count, &tmp)
			if weighted {
				sx.momentBO(&x2, p, &x1, q, 1, &tmp)
				sj.momentBO(&sx, p, &count, q-1, 2, &tmp)
				total.productBO(&B, &sx, &tmp)
				total.productBO(&C, &sj, &tmp)
				if quadratic {
					sxx.momentBO(&x3, p, &x2, q, 1, &tmp)
					sxj.momentBO(&sxx, p, &sx, q-1, 2, &tmp)
					sjj.momentBO(&sxj, 2*p, &sj, 2*q-1, 3, &tmp)
					total.productBO(&D, &sxx, &tmp)
					total.productBO(&E, &sxj, &tmp)
					total.productBO(&F, &sjj, &tmp)
				}
			}
		}

		// r*m+s < d*n < 2^100, so the two-word dividend fits and
		// its quotient is below n. A positive height implies 0<r<=d/2.
		hi, lo := bits.Mul64(uint64(r), uint64(m))
		lo, carry := bits.Add64(lo, uint64(s), 0)
		var height, rem uint64
		if hi+carry == 0 {
			height, rem = lo/uint64(d), lo%uint64(d)
		} else {
			height, rem = bits.Div64(hi+carry, lo, uint64(d))
		}
		h := int64(height)
		if h == 0 {
			return total.bigBO()
		}

		// Reverse columns and number residual rows from the top.
		// For row u and offset v=m-x, r*v <= d*u+rem. Substitute
		// j=p*x+k-u (or p*x+k+u with negative weight on reversal)
		// before x=m-v. This avoids forming p*m in a machine word.
		if weighted {
			k := q + h - 1
			if reverse {
				k = q - h
			}
			B.addBO(&C, p, &tmp)
			if quadratic {
				translateBO(&D, &E, &F, p, &tmp)
				B.addBO(&E, k, &tmp)
				translateBO(&A, &C, &F, k, &tmp)
				translateBO(&A, &B, &D, m, &tmp)
				C.addBO(&E, m, &tmp)
				D, F = F, D
			} else {
				A.addBO(&C, k, &tmp)
				A.addBO(&B, m, &tmp)
			}
			B, C = C, B
			B.negBO()
			if !reverse {
				C.negBO()
			}
		}
		if reverse {
			A.negBO()
			if quadratic {
				D.negBO()
				F.negBO()
			}
		}
		// b' < 2*d. Thus |p|, |q| <= 2*10^15, and k, 2*p,
		// 2*q-1, 2*n-1 and every other scalar factor fit int64.
		n, a, b, d = h, d, int64(rem)+r, r
	}
}
