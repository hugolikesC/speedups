package rounded

import (
	"math/big"
	"math/bits"
)

// A register holds a signed value of magnitude below 2^62 or owns a
// big.Int. Wide registers can reuse their storage across reductions.
type register struct {
	v    int64
	wide *big.Int
}

func (z *register) asBig() *big.Int {
	if z.wide == nil {
		z.wide = big.NewInt(z.v)
	}
	return z.wide
}

func (z *register) negate() {
	if z.wide == nil {
		z.v = -z.v
	} else {
		z.wide.Neg(z.wide)
	}
}

func magnitude(v int64) uint64 {
	mask := v >> 63
	return uint64((v ^ mask) - mask)
}

// Add k*x to z. Both summands must fit 62 magnitude bits before
// machine addition, so even the tentative result fits int64.
func (z *register) addMultiple(x *register, k int64, tmp *big.Int) {
	if k == 0 || x.wide == nil && x.v == 0 {
		return
	}
	if x.wide == nil && z.wide == nil {
		hi, lo := bits.Mul64(magnitude(k), magnitude(x.v))
		if hi == 0 && lo < 1<<62 {
			v := z.v + k*x.v
			if magnitude(v) < 1<<62 {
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
	w := z.asBig()
	w.Add(w, tmp)
}

// Accumulate x*y, using the same checked path for small factors.
func (z *register) addProduct(x, y *register, tmp *big.Int) {
	if x.wide == nil {
		z.addMultiple(y, x.v, tmp)
	} else if y.wide == nil {
		z.addMultiple(x, y.v, tmp)
	} else {
		w := z.asBig()
		w.Add(w, tmp.Mul(x.wide, y.wide))
	}
}

func (z *register) clear() {
	z.v = 0
	if z.wide != nil {
		z.wide.SetInt64(0)
	}
}

// Set z to (p*x+q*y)/den. All divisions are exact power sum
// identities, valid for signed strip heights as well. Inputs are distinct
// from z, and y is optional when q is zero.
func (z *register) setMoment(x *register, p int64, y *register, q, den int64, tmp *big.Int) {
	z.clear()
	z.addMultiple(x, p, tmp)
	if q != 0 {
		z.addMultiple(y, q, tmp)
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
func translate(A, B, C *register, k int64, tmp *big.Int) {
	B.addMultiple(C, k, tmp)
	A.addMultiple(B, k, tmp)
	B.addMultiple(C, k, tmp)
}

func floor(v, d int64) (int64, int64) {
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
func countUnits(n, a, b, d int64) int64 {
	var sum int64
	for {
		p, r := floor(a, d)
		q, s := floor(b, d)
		sum += n * (p*(n-1) + 2*q) / 2
		t := r*n + s
		if t < d {
			return sum
		}
		n, a, b, d = t/d, d, t%d, r
	}
}

func exact(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// For at most eight positions the two endpoint numerators are
	// bounded by 8*10^15. With |y| <= 4096 all partial totals fit,
	// since 8*10*10^6*4096^3 < 2^63.
	if n <= 8 && magnitude(b) <= uint64(4096*d) && magnitude(a*(n-1)+b) <= uint64(4096*d) {
		var sum int64
		for x := int64(0); x < n; x++ {
			y, _ := floor(a*x+b, d)
			sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
				y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
		}
		return big.NewInt(sum)
	}

	// P(x,y) is P(x,0) plus signed strips from 0 to y. Their weights
	// P(x,j+1)-P(x,j) are A+B*x+C*j+D*x*x+E*x*j+F*j*j.
	A := register{v: c[2] + c[5] + c[9]}
	B := register{v: c[4] + c[8]}
	C := register{v: 2*c[5] + 3*c[9]}
	D := register{v: c[7]}
	E := register{v: 2 * c[8]}
	F := register{v: 3 * c[9]}
	quadratic := D.v != 0 || E.v != 0 || F.v != 0
	weighted := quadratic || B.v != 0 || C.v != 0

	var total, x1, x2, x3, count, sx, sj, sxx, sxj, sjj register
	var tmp big.Int
	for first := true; ; first = false {
		m := n - 1
		size := register{v: n}
		if n <= 1<<20 {
			// The larger numerator is below n³, at most 2^60.
			x1 = register{v: n * m / 2}
			x2 = register{v: x1.v * (2*n - 1) / 3}
		} else {
			x1.setMoment(&size, m, nil, 0, 2, &tmp)
			if weighted || first && c[3] != 0 {
				x2.setMoment(&x1, 2*n-1, nil, 0, 3, &tmp)
			}
		}
		if quadratic || first && c[6] != 0 {
			x3.clear()
			x3.addProduct(&x1, &x1, &tmp)
		}
		if first {
			total.addMultiple(&size, c[0], &tmp)
			total.addMultiple(&x1, c[1], &tmp)
			total.addMultiple(&x2, c[3], &tmp)
			total.addMultiple(&x3, c[6], &tmp)
			if !weighted && A.v == 0 {
				return total.asBig()
			}
			if !weighted && n <= 1<<20 && magnitude(a) <= 1<<20 && magnitude(b) <= 1<<39 && d <= 1<<40 {
				count.v = countUnits(n, a, b, d)
				total.addMultiple(&count, A.v, &tmp)
				return total.asBig()
			}
		}

		// y = p*x+q plus or minus a residual floor. Complementing its
		// numerator uses -floor(u/d) = floor((d-1-u)/d).
		p, r := floor(a, d)
		q, s := floor(b, d)
		reverse := 2*r > d
		if reverse {
			p++
			r, s = d-r, d-1-s
		}
		// Sum strips up to w=p*x+q. In each column sum j = w(w-1)/2
		// and sum j² = (2w-1) times sum j divided by three.
		if p != 0 || q != 0 {
			count.setMoment(&x1, p, &size, q, 1, &tmp)
			total.addProduct(&A, &count, &tmp)
			if weighted {
				sx.setMoment(&x2, p, &x1, q, 1, &tmp)
				sj.setMoment(&sx, p, &count, q-1, 2, &tmp)
				total.addProduct(&B, &sx, &tmp)
				total.addProduct(&C, &sj, &tmp)
				if quadratic {
					sxx.setMoment(&x3, p, &x2, q, 1, &tmp)
					sxj.setMoment(&sxx, p, &sx, q-1, 2, &tmp)
					sjj.setMoment(&sxj, 2*p, &sj, 2*q-1, 3, &tmp)
					total.addProduct(&D, &sxx, &tmp)
					total.addProduct(&E, &sxj, &tmp)
					total.addProduct(&F, &sjj, &tmp)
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
			return total.asBig()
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
			B.addMultiple(&C, p, &tmp)
			if quadratic {
				translate(&D, &E, &F, p, &tmp)
				B.addMultiple(&E, k, &tmp)
				translate(&A, &C, &F, k, &tmp)
				translate(&A, &B, &D, m, &tmp)
				C.addMultiple(&E, m, &tmp)
				D, F = F, D
			} else {
				A.addMultiple(&C, k, &tmp)
				A.addMultiple(&B, m, &tmp)
			}
			B, C = C, B
			B.negate()
			if !reverse {
				C.negate()
			}
		}
		if reverse {
			A.negate()
			if quadratic {
				D.negate()
				F.negate()
			}
		}
		// b' < 2*d. Thus |p|, |q| <= 2*10^15, and k, 2*p,
		// 2*q-1, 2*n-1 and every other scalar factor fit int64.
		n, a, b, d = h, d, int64(rem)+r, r
	}
}
