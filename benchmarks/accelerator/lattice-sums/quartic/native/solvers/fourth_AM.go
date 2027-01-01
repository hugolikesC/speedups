package main

import (
	"math/big"
	"math/bits"
)

// Carry moments back up the Euclidean reductions. This keeps the input
// coefficients and the possibly very large initial offset out of the descent.
// For a height Y(x), m[j][i] is 360 times
//
//	sum_x x^i sum_{t=0}^{Y(x)-1} t^j,     i+j < order.
//
// A negative height denotes the negative of the sum from Y through -1.
// Only ten moments are needed, since taking a first difference in the
// second coordinate reduces the polynomial degree by one.
type workAM struct {
	order                int
	m                    [4][4]*big.Int
	row                  [5]big.Int
	slope, base          big.Int
	one, small, tmp, mul big.Int
}

func (w *workAM) addAM(dest, a, b *big.Int) {
	if a.Sign() != 0 && b.Sign() != 0 {
		dest.Add(dest, w.mul.Mul(a, b))
	}
}

// Begin a row with 30 times the power sums over [0,n). The common
// denominator avoids divisions at every level. Only 30*n and 2*n-1
// need fixed-width multiplication here.
func (w *workAM) powersAM(n int64, degree int) {
	r := &w.row
	r[0].SetInt64(30 * n)
	if degree == 0 {
		return
	}
	t := w.tmp.SetInt64(n)
	t.Mul(t, w.small.SetInt64(n-1))
	r[1].Mul(t, w.small.SetInt64(15))
	if degree < 2 {
		return
	}
	r[2].Mul(t, w.small.SetInt64(2*n-1))
	if degree >= 3 {
		r[3].Mul(&r[1], w.small.Rsh(t, 1))
	}
	if degree == 4 {
		w.small.SetInt64(3)
		w.small.Mul(&w.small, t).Sub(&w.small, &w.one)
		r[4].Mul(&r[2], &w.small)
	}
	r[2].Mul(&r[2], w.small.SetInt64(5))
}

// Multiply the current integrand by slope*x + base. In ascending order
// the next higher moment is still intact when it is read.
func (w *workAM) advanceAM(last int) {
	for i := 0; i <= last; i++ {
		r := &w.row[i]
		r.Mul(r, &w.base)
		w.addAM(r, &w.row[i+1], &w.slope)
	}
}

// Add the complete columns ending at W=slope*x+base. The successive
// integrands are W, T=W(W-1), U=T(W-1), V=UW. Twelve times the signed
// sums of 1,t,t^2,t^3 are 12W, 6T, 4U+2T, 3V respectively.
func (w *workAM) columnsAM(n int64) {
	w.powersAM(n, w.order)
	scale := [4]int64{12, 6, 4, 3}
	for j := 0; j < w.order; j++ {
		if j == 1 {
			w.base.Sub(&w.base, &w.one)
		}
		if j == 3 {
			w.base.Add(&w.base, &w.one)
		}
		w.advanceAM(w.order - 1 - j)
		for i := 0; i+j < w.order; i++ {
			w.addAM(w.m[j][i], &w.row[i], w.small.SetInt64(scale[j]))
			if j == 1 && i+2 < w.order {
				w.addAM(w.m[2][i], &w.row[i], w.small.SetInt64(2))
			}
		}
	}
}

// The residual rows have been summed with their axes exchanged. The
// missing contribution has sign -e and vertical coordinate B(x)+e*t
// where e is -1 for a falling residual and +1 otherwise.
func (w *workAM) transposeAM(falling bool) {
	for j := 0; j < w.order; j++ {
		for i := j + 1; i+j < w.order; i++ {
			w.m[i][j], w.m[j][i] = w.m[j][i], w.m[i][j]
		}
		if !falling || j%2 != 0 {
			for i := 0; i+j < w.order; i++ {
				z := w.m[j][i]
				z.Neg(z)
			}
		}
	}
	// Pascal's triangle in place. Each pass adds B(x) times the
	// previous power. Descending j protects that power until used.
	for pass := 1; pass < w.order; pass++ {
		for j := w.order - 1; j >= pass; j-- {
			for i := 0; i+j < w.order; i++ {
				z := w.m[j][i]
				w.addAM(z, w.m[j-1][i], &w.base)
				w.addAM(z, w.m[j-1][i+1], &w.slope)
			}
		}
	}
}

// With at most two missing rows, their lengths are available directly.
// Begin with the affine offset v and leave the edge at W.
// At most d+b < 3*d enters the fixed-width numerator.
func (w *workAM) tailAM(h, d, b, r int64, falling bool) {
	sign := int64(-12)
	if falling {
		sign = 12
	}
	for k := int64(0); k < h; k++ {
		if falling {
			w.base.Sub(&w.base, &w.one)
		}
		w.powersAM((d*k+b)/r, w.order-1)
		for j := 0; j < w.order; j++ {
			if j > 0 {
				w.advanceAM(w.order - 1 - j)
			}
			for i := 0; i+j < w.order; i++ {
				w.addAM(w.m[j][i], &w.row[i], w.small.SetInt64(sign))
			}
		}
		if !falling {
			w.base.Add(&w.base, &w.one)
		}
	}
}

// Write Y = p*x + v + e*floor((r*x+s)/d) with r <= d/2 and
// 0 <= s < d. Complete the residual to its largest value h. Each
// residual level k<h needs a correction on a prefix of length
// floor((d*k+d-s+r-1)/r). This gives the next problem on [0,h).
// Only the outer level uses a big quotient and leaves its complete
// columns to the caller, which can evaluate P on the linear edge.
func (w *workAM) reduceAM(n, a, s, d, v int64, outer *big.Int) bool {
	p, r := a/d, a%d
	if r < 0 {
		r += d
		p--
	}
	falling := 2*r > d
	if falling {
		p++
		r, s = d-r, d-1-s
	}
	// The numerator fits in 100 bits. The quotient is less than n
	// because r and s are both less than d, so Div64 cannot overflow.
	hi, lo := bits.Mul64(uint64(r), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(s), 0)
	height, _ := bits.Div64(hi+carry, lo, uint64(d))
	h := int64(height)
	if h > 0 && outer != nil {
		var cells [10]big.Int
		pos := 0
		for j := 0; j < w.order; j++ {
			for i := 0; i+j < w.order; i++ {
				w.m[j][i] = &cells[pos]
				pos++
			}
		}
	}
	b := d - s + r - 1 // less than 2*d, and h>0 implies r>0
	if h > 2 {
		w.reduceAM(h, d, b%r, r, b/r, nil)
	}
	w.slope.SetInt64(p)
	if outer == nil {
		w.base.SetInt64(v)
	} else {
		w.base.Set(outer)
	}
	if h > 0 && h <= 2 {
		w.tailAM(h, d, b, r, falling)
	} else if h > 2 {
		if falling {
			// The removed layers run from p*x+v-1 down to p*x+v-h.
			w.base.Sub(&w.base, &w.one)
			w.transposeAM(true)
			w.base.Sub(&w.base, w.small.SetInt64(h-1))
		} else {
			w.transposeAM(false)
			w.base.Add(&w.base, w.small.SetInt64(h))
		}
	}
	if outer == nil {
		w.columnsAM(n)
	}
	return h > 0
}

// For a few samples use Horner's rule in each variable. Here |a*x|
// is at most 3*10^15, while offsets and all data products stay wide.
func tinyAM(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	ans := new(big.Int)
	if n == 0 {
		return ans
	}
	var x, y, z, part, den big.Int
	den.SetInt64(d)
	// At x=0 only the five pure powers of y survive.
	y.Div(b, &den)
	ans.Set(c[14])
	for j := 3; j >= 0; j-- {
		ans.Mul(ans, &y).Add(ans, c[j*(j+3)/2])
	}
	for k := int64(1); k < n; k++ {
		x.SetInt64(k)
		y.Add(b, z.SetInt64(k*a)).Div(&y, &den)
		z.Set(c[14])
		for j := 3; j >= 0; j-- {
			part.Set(c[10+j])
			for deg := 3; deg >= j; deg-- {
				part.Mul(&part, &x).Add(&part, c[deg*(deg+1)/2+j])
			}
			z.Mul(&z, &y).Add(&z, &part)
		}
		ans.Add(ans, &z)
	}
	return ans
}

func fourthAM(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	if n <= 4 {
		return tinyAM(n, a, b, d, c)
	}
	var w workAM
	w.one.SetInt64(1)
	degree, maxY := 0, 0
	for k := 1; k <= 4; k++ {
		for j := 0; j <= k; j++ {
			if c[k*(k+1)/2+j].Sign() != 0 {
				degree = k
				if j > 0 {
					w.order = k
					if j > maxY {
						maxY = j
					}
				}
			}
		}
	}
	correction := false
	if w.order != 0 {
		var quotient, rem big.Int
		quotient.DivMod(b, w.small.SetInt64(d), &rem)
		correction = w.reduceAM(n, a, rem.Int64(), d, 0, &quotient)
		if !correction && w.slope.Sign() == 0 && w.base.Sign() == 0 {
			maxY = 0
		}
	}
	// The complete edge contributes x^i * W^j. For the correction
	// each power y^j uses the j coefficients of (t+1)^j - t^j.
	diff := [5][4]int64{1: {1}, 2: {1, 2}, 3: {1, 3, 3}, 4: {1, 4, 6, 4}}
	w.powersAM(n, degree)
	ans := new(big.Int)
	var extra, delta big.Int
	last := degree
	for j := 0; j <= maxY; j++ {
		if j > 0 {
			last = w.order - j
			w.advanceAM(last)
		}
		for i := 0; i <= last; i++ {
			k := i + j
			weight := c[k*(k+1)/2+j]
			if weight.Sign() == 0 {
				continue
			}
			w.addAM(ans, &w.row[i], weight)
			if correction && j > 0 {
				delta.Set(w.m[0][i])
				for t := 1; t < j; t++ {
					w.addAM(&delta, w.m[t][i], w.small.SetInt64(diff[j][t]))
				}
				w.addAM(&extra, &delta, weight)
			}
		}
	}
	if correction {
		ans.Mul(ans, w.small.SetInt64(12)).Add(ans, &extra)
		return ans.Quo(ans, w.small.SetInt64(360))
	}
	return ans.Quo(ans, w.small.SetInt64(30))
}
