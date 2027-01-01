package main

import (
	"math/big"
	"math/bits"
)

func floorAY(x, d int64) (int64, int64) {
	if x >= 0 && x < d {
		return 0, x
	}
	q, r := x/d, x%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// Split y into m*x+k+z. Reflect the staircase to keep the absolute
// residual slope at most one half. The offset d-1-b preserves ties.
func splitAY(n, a, b, d int64) (m, k, h, slope, offset int64, flip bool) {
	k, b = floorAY(b, d)
	if n == 1 {
		return 0, k, 0, 0, 0, false
	}
	m, a = floorAY(a, d)
	if a == 0 {
		return m, k, 0, 0, 0, false
	}
	flip = a+a > d
	if flip {
		m++
		a, b = d-a, d-1-b
	}
	// The numerator is below d*n <= 10^30 and the quotient below n.
	// The next intercept is below 2*d. All line parameters stay within
	// 2*10^15 and only the height numerator needs two words here.
	hi, lo := bits.Mul64(uint64(a), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	if hi+carry == 0 {
		h = int64(lo / uint64(d))
	} else {
		q, _ := bits.Div64(hi+carry, lo, uint64(d))
		h = int64(q)
	}
	// For 0 <= i < h the first x with |z| >= i+1 is
	// L(i) = floor((d*i + d-b+a-1)/a). This is the child line.
	return m, k, h, a, d - b + a - 1, flip
}

// Bound all ordinates by checking |a|*(n-1)+|b| <= limit*d.
// Both sides fit in 128 bits since limit never exceeds 10^9.
func fitsAY(n, a, b, d int64, degree int) bool {
	limit := [4]int64{0, 1e9, 1e6, 9000}[degree]
	if n > limit {
		return false
	}
	hi, lo := bits.Mul64(uint64(absAY(a)), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(absAY(b)), 0)
	hi += carry
	top, end := bits.Mul64(uint64(limit), uint64(d))
	return hi < top || hi == top && lo <= end
}

// Bound n and |y| by B. All child ordinates are positions in [1,n-1].
// Since |z|, |k| and |y| are at most B, |m*x| <= 3*B. Including partial
// sums, linear terms use at most 5*B^2, quadratic terms 5*B^3 and cubic
// terms 13*B^4. The respective limits are B=10^9, 10^6 and 9000.
func smallAY(n, a, b, d int64, degree int) [10]int64 {
	m, k, h, s, r, flip := splitAY(n, a, b, d)
	var f [10]int64
	if h > 0 {
		f = smallAY(h, d, r, s, degree)
	}
	x := n * (n - 1) / 2
	z := n*h - f[2]
	if flip {
		z = -z
	}
	y := m*x + k*n + z
	if degree == 1 {
		return [10]int64{n, x, y}
	}
	// Strip i misses L leading positions. Their first two power
	// sums are (L^2-L)/2 and (L^3-L^2-(L^2-L)/2)/3.
	dx := (f[5] - f[2]) / 2
	xz := x*h - dx
	if flip {
		xz = -xz
	}
	zz := n*h*h - 2*f[4] - f[2]
	xx := x * (2*n - 1) / 3
	xy := m*xx + k*x + xz
	yz := m*xz + k*z + zz
	yy := m*xy + k*y + yz
	if degree == 2 {
		return [10]int64{n, x, y, xx, xy, yy}
	}
	xxz := xx*h - (f[9]-f[5]-dx)/3
	xzz := x*h*h - f[8] + f[4] - dx
	zzz := n*h*h*h - 3*(f[7]+f[4]) - f[2]
	if flip {
		xxz, zzz = -xxz, -zzz
	}
	xxx := x * x
	xxy := m*xxx + k*xx + xxz
	xyz := m*xxz + k*xz + xzz
	xyy := m*xxy + k*xy + xyz
	yyy := m*xyy + k*yy + m*xyz + k*yz + m*xzz + k*zz + zzz
	return [10]int64{n, x, y, xx, xy, yy, xxx, xxy, xyy, yyy}
}

// A single set of moments and scratch integers serves the entire descent.
type momentsAY struct {
	n, x, y, xx, xy, yy, xxx, xxy, xyy, yyy big.Int
	m, k, tmp, top, hx, hh, dx              big.Int
}

func (w *momentsAY) valuesAY() [10]*big.Int {
	return [10]*big.Int{&w.n, &w.x, &w.y, &w.xx, &w.xy, &w.yy, &w.xxx, &w.xxy, &w.xyy, &w.yyy}
}

func (w *momentsAY) powersAY(n int64, degree int) {
	w.n.SetInt64(n)
	w.x.Mul(&w.n, w.tmp.SetInt64(n-1))
	w.x.Rsh(&w.x, 1)
	if degree >= 2 {
		w.xx.Mul(&w.x, w.tmp.SetInt64(2*n-1))
		w.xx.Quo(&w.xx, w.tmp.SetInt64(3))
	}
	if degree == 3 {
		w.xxx.Mul(&w.x, &w.x)
	}
}

// Subtract the missing prefixes from the full rectangle. Consume each
// child moment before overwriting its slot with a parent moment.
func (w *momentsAY) stripsAY(h int64, flip bool, degree int) {
	height := w.m.SetInt64(h)
	w.top.Mul(&w.n, height)
	if degree >= 2 {
		w.dx.Sub(&w.yy, &w.y)
		w.dx.Rsh(&w.dx, 1)
		w.hx.Mul(&w.x, height)
		w.hh.Mul(&w.top, height)
		if degree == 3 {
			three := w.k.SetInt64(3)
			w.tmp.Sub(&w.yyy, &w.yy)
			w.tmp.Sub(&w.tmp, &w.dx).Quo(&w.tmp, three)
			w.yyy.Add(&w.xxy, &w.xy)
			w.yyy.Mul(&w.yyy, three).Add(&w.yyy, &w.y)
			w.yyy.Sub(w.xxy.Mul(&w.hh, height), &w.yyy)
			w.xxy.Mul(&w.xx, height).Sub(&w.xxy, &w.tmp)
			w.xyy.Sub(&w.xyy, &w.xy).Add(&w.xyy, &w.dx)
			w.xyy.Sub(w.tmp.Mul(&w.hx, height), &w.xyy)
		}
		w.yy.Lsh(&w.xy, 1).Add(&w.yy, &w.y)
		w.yy.Sub(&w.hh, &w.yy)
		w.xy.Sub(&w.hx, &w.dx)
	}
	w.y.Sub(&w.top, &w.y)
	if flip {
		w.y.Neg(&w.y)
		w.xy.Neg(&w.xy)
		w.xxy.Neg(&w.xxy)
		w.yyy.Neg(&w.yyy)
	}
}

// Replace one factor z in a moment by y = z + m*x + k.
func (w *momentsAY) liftAY(dst, xp, p *big.Int) {
	if w.m.Sign() != 0 {
		dst.Add(dst, w.tmp.Mul(&w.m, xp))
	}
	if w.k.Sign() != 0 {
		dst.Add(dst, w.tmp.Mul(&w.k, p))
	}
}

func (w *momentsAY) fillAY(n, a, b, d int64, degree int) {
	m, k, h, s, r, flip := splitAY(n, a, b, d)
	// Positive height implies 0 < s <= d/2. No parent writes to the
	// workspace before recursion, so the bottom starts with zero z.
	if h > 0 {
		if fitsAY(h, d, r, s, degree) {
			f := smallAY(h, d, r, s, degree)
			w.y.SetInt64(f[2])
			w.xy.SetInt64(f[4])
			w.yy.SetInt64(f[5])
			w.xxy.SetInt64(f[7])
			w.xyy.SetInt64(f[8])
			w.yyy.SetInt64(f[9])
		} else {
			w.fillAY(h, d, r, s, degree)
		}
	}
	w.powersAY(n, degree)
	if h > 0 {
		w.stripsAY(h, flip, degree)
	}
	if m == 0 && k == 0 {
		return
	}
	w.m.SetInt64(m)
	w.k.SetInt64(k)
	if degree == 3 {
		w.liftAY(&w.yyy, &w.xyy, &w.yy) // y*z^2
		w.liftAY(&w.xyy, &w.xxy, &w.xy) // x*y*z
	}
	if degree >= 2 {
		w.liftAY(&w.yy, &w.xy, &w.y) // y*z
		if degree == 3 {
			w.liftAY(&w.yyy, &w.xyy, &w.yy) // y^2*z
			w.liftAY(&w.xxy, &w.xxx, &w.xx)
		}
		w.liftAY(&w.xy, &w.xx, &w.x)
	}
	w.liftAY(&w.y, &w.x, &w.n)
	if degree >= 2 {
		w.liftAY(&w.yy, &w.xy, &w.y)
		if degree == 3 {
			w.liftAY(&w.xyy, &w.xxy, &w.xy)
			w.liftAY(&w.yyy, &w.xyy, &w.yy)
		}
	}
}

func absAY(x int64) int64 {
	if x < 0 {
		return -x
	}
	return x
}

func solveAY(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if n == 1 {
		y, _ := floorAY(b, d)
		// 10^6*(1+20000+20000^2+20000^3) fits a signed word.
		if absAY(y) <= 20000 {
			return big.NewInt(c[0] + y*(c[2]+y*(c[5]+y*c[9])))
		}
	}
	degree := 1
	if c[6]|c[7]|c[8]|c[9] != 0 {
		degree = 3
	} else if c[3] != 0 || c[4] != 0 || c[5] != 0 {
		degree = 2
	}
	if c[2]|c[4]|c[5]|c[7]|c[8]|c[9] == 0 {
		a, b = 0, 0
	}
	if !fitsAY(n, a, b, d, degree) {
		return wideAY(n, a, b, d, c, degree)
	}
	f := smallAY(n, a, b, d, degree)
	// The moments fit a word but their weighted sum may need more.
	// Split each into a signed high half and unsigned low half. Each
	// accumulator stays below 10*10^6*2^32 in magnitude before carrying
	// at most 10^7 units from low to high.
	const mask = 1<<32 - 1
	var hi, lo int64
	for i, k := range c {
		hi += k * (f[i] >> 32)
		lo += k * (f[i] & mask)
	}
	hi += lo >> 32
	lo &= mask
	if hi >= -1<<31 && hi < 1<<31 {
		return big.NewInt((hi << 32) + lo)
	}
	var part big.Int
	total := big.NewInt(hi)
	return total.Lsh(total, 32).Add(total, part.SetInt64(lo))
}

func wideAY(n, a, b, d int64, c [10]int64, degree int) *big.Int {
	var w momentsAY
	if a == 0 && b == 0 {
		w.powersAY(n, degree)
	} else {
		w.fillAY(n, a, b, d, degree)
	}
	total := new(big.Int)
	for i, f := range w.valuesAY() {
		if c[i] != 0 {
			total.Add(total, w.tmp.Mul(f, w.m.SetInt64(c[i])))
		}
	}
	return total
}
