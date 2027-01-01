package main

import (
	"math/big"
	"math/bits"
)

// The strip weight P(x,t+1)-P(x,t) is quadratic even for a cubic invoice.
type stripBJ struct {
	base, x, t, xx, xt, tt big.Int
}

func divmodBJ(v, d int64) (int64, int64) {
	q, r := v/d, v%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// For 0 <= a,b < d the numerator is below n*d <= 10^30. The quotient
// is below n, so the high word is strictly below d and division is safe.
func heightBJ(n, a, b, d int64) (int64, int64) {
	if a == 0 || n == 1 {
		return 0, b
	}
	hi, lo := bits.Mul64(uint64(n-1), uint64(a))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	h, rem := bits.Div64(hi+carry, lo, uint64(d))
	return int64(h), int64(rem)
}

// Constant strip weights need only the area. Split off the signed affine
// part once. Twice the remaining area is nonnegative and at most n*(n-1),
// so the Euclidean descent needs only two machine words.
func addFloorBJ(total, tmp *big.Int, n, a, b, d, weight int64) {
	q, u := divmodBJ(a, d)
	r, s := divmodBJ(b, d)
	var twice big.Int
	twice.Mul(big.NewInt(q), big.NewInt(n-1)).Add(&twice, big.NewInt(2*r))
	twice.Mul(&twice, big.NewInt(n))

	var hi, lo uint64
	for u != 0 {
		h, rem := heightBJ(n, u, s, d)
		if h == 0 {
			break
		}
		// Count columns from the right and levels from the top. Level t
		// has floor((d*t+rem+u)/u) columns. Extract its affine part.
		// d*(h-1) < u*(n-1), hence q*(h-1) < n. Also rem+u < 2*10^15.
		q, r = d/u, 1+rem/u
		ph, pl := bits.Mul64(uint64(h), uint64(q*(h-1)+2*r))
		var carry uint64
		lo, carry = bits.Add64(lo, pl, 0)
		hi += ph + carry
		n, d, u, s = h, u, d%u, rem%u
	}
	if hi != 0 {
		twice.Add(&twice, tmp.SetUint64(hi).Lsh(tmp, 64))
	}
	if lo != 0 {
		twice.Add(&twice, tmp.SetUint64(lo))
	}
	twice.Rsh(&twice, 1).Mul(&twice, big.NewInt(weight))
	total.Add(total, &twice)
}

// Reuse powers of the row index across all six moments and the pure x terms.
type powersBJ struct {
	n     int64
	x, xx big.Int
}

func (p *powersBJ) prepareBJ(n int64, squares bool) {
	p.n = n
	if n <= 2_000_000 {
		// The largest product before division is below 8*10^18.
		x := n * (n - 1) / 2
		p.x.SetInt64(x)
		if squares {
			p.xx.SetInt64(x * (2*n - 1) / 3)
		}
		return
	}
	p.x.Mul(big.NewInt(n), big.NewInt(n-1)).Rsh(&p.x, 1)
	if squares {
		p.xx.Mul(&p.x, big.NewInt(2*n-1)).Quo(&p.xx, big.NewInt(3))
	}
}

func addProductBJ(total, tmp, a, b *big.Int) {
	if a.Sign() != 0 {
		total.Add(total, tmp.Mul(a, b))
	}
}

// Price all signed strips from t=0 up to w=q*x+r. For w<0 this means
// subtracting strips from w to -1. The usual power sums still telescope.
func (p *powersBJ) chargeBJ(total *big.Int, v, m *stripBJ, q, r int64, cubic bool, tmp *big.Int) {
	if q == 0 && r == 0 {
		return
	}
	Q, R := big.NewInt(q), big.NewInt(r)
	m.base.Mul(Q, &p.x).Add(&m.base, tmp.Mul(R, big.NewInt(p.n)))
	m.x.Mul(Q, &p.xx).Add(&m.x, tmp.Mul(R, &p.x))
	// Each column contributes w*(w-1)/2 to the first t moment.
	r1 := big.NewInt(r - 1)
	m.t.Mul(Q, &m.x).Add(&m.t, tmp.Mul(r1, &m.base)).Rsh(&m.t, 1)
	addProductBJ(total, tmp, &v.base, &m.base)
	addProductBJ(total, tmp, &v.x, &m.x)
	addProductBJ(total, tmp, &v.t, &m.t)
	if !cubic {
		return
	}

	m.xx.Mul(&p.x, &p.x).Mul(&m.xx, Q).Add(&m.xx, tmp.Mul(R, &p.xx))
	m.xt.Mul(Q, &m.xx).Add(&m.xt, tmp.Mul(r1, &m.x))
	// m.xt still contains twice the mixed moment. The second t moment
	// in a column is its first moment times (2*w-1)/3.
	m.tt.Mul(Q, &m.xt).Add(&m.tt, tmp.Mul(big.NewInt(2*r-1), &m.t)).Quo(&m.tt, big.NewInt(3))
	m.xt.Rsh(&m.xt, 1)
	addProductBJ(total, tmp, &v.xx, &m.xx)
	addProductBJ(total, tmp, &v.xt, &m.xt)
	addProductBJ(total, tmp, &v.tt, &m.tt)
}

// For residual level k, subtract v(j,q*j+r+k) over the missing columns j.
// A complemented residual instead adds v(j,q*j+r-1-k) there.
// Swap coordinates to make k the next index and j the strip variable.
func changeBJ(w, v *stripBJ, q, r int64, reverse, cubic bool, tmp *big.Int) {
	if reverse {
		r--
	}
	Q, R := big.NewInt(q), big.NewInt(r)
	if cubic {
		w.base.Mul(R, &v.tt).Add(&w.base, &v.t).Mul(&w.base, R).Add(&w.base, &v.base)
		w.x.Mul(big.NewInt(2*r), &v.tt).Add(&w.x, &v.t).Neg(&w.x)
		w.t.Mul(R, &v.xt).Add(&w.t, &v.x).Sub(&w.t, tmp.Mul(Q, &w.x))
		w.xx.Set(&v.tt)
		w.xt.Mul(big.NewInt(2*q), &v.tt).Add(&w.xt, &v.xt).Neg(&w.xt)
		w.tt.Mul(Q, &v.tt).Add(&w.tt, &v.xt).Mul(&w.tt, Q).Add(&w.tt, &v.xx)
	} else {
		w.base.Mul(R, &v.t).Add(&w.base, &v.base)
		w.x.Neg(&v.t)
		w.t.Mul(Q, &v.t).Add(&w.t, &v.x)
	}
	if !reverse {
		w.base.Neg(&w.base)
		w.t.Neg(&w.t)
		w.xx.Neg(&w.xx)
		w.tt.Neg(&w.tt)
	}
}

func solveBJ(n, a, b, d int64, c [10]int64) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	if n <= 64 {
		// Both endpoint numerators fit in 64*10^15. Monotonicity bounds
		// |y| by 2048 throughout if the endpoints pass. Every partial
		// sum then fits within 64*10*10^6*2048^3 < 2^63.
		last := (n-1)*a + b
		if b >= -2048*d && b < 2049*d && last >= -2048*d && last < 2049*d {
			var sum int64
			for x := int64(0); x < n; x++ {
				y, _ := divmodBJ(a*x+b, d)
				sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			}
			return total.SetInt64(sum)
		}
	}
	if n == 1 {
		y, _ := divmodBJ(b, d)
		Y := big.NewInt(y)
		total.SetInt64(c[9])
		for _, k := range [...]int{5, 2, 0} {
			total.Mul(total, Y).Add(total, big.NewInt(c[k]))
		}
		return total
	}

	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	flat := !cubic && c[4] == 0 && c[5] == 0
	var tmp big.Int
	var p powersBJ
	if !flat || c[1] != 0 || c[3] != 0 || c[6] != 0 {
		p.prepareBJ(n, !flat || c[3] != 0)
	}
	// Sum P(x,0) just once. The cube sum equals the square of the first sum.
	total.Mul(big.NewInt(n), big.NewInt(c[0]))
	if c[1] != 0 || c[6] != 0 {
		tmp.Mul(big.NewInt(c[6]), &p.x).Add(&tmp, big.NewInt(c[1])).Mul(&tmp, &p.x)
		total.Add(total, &tmp)
	}
	addProductBJ(total, &tmp, big.NewInt(c[3]), &p.xx)
	if flat {
		if c[2] != 0 {
			addFloorBJ(total, &tmp, n, a, b, d, c[2])
		}
		return total
	}

	var left, right, moments stripBJ
	v, w := &left, &right
	// Summing P(x,t+1)-P(x,t) up to y recovers P(x,y)-P(x,0).
	// These initial coefficients have magnitude at most five million.
	v.base.SetInt64(c[2] + c[5] + c[9])
	v.x.SetInt64(c[4] + c[8])
	v.t.SetInt64(2*c[5] + 3*c[9])
	v.xx.SetInt64(c[7])
	v.xt.SetInt64(2 * c[8])
	v.tt.SetInt64(3 * c[9])

	for {
		q, u := divmodBJ(a, d)
		r, s := divmodBJ(b, d)
		reverse := 2*u > d
		if reverse {
			// floor((d-1-z)/d) equals -floor(z/d) for every integer z.
			q++
			u, s = d-u, d-1-s
		}
		// Replace the residual floor by its maximum h <= n/2.
		// The correction at each level spans a prefix of the columns.
		h, _ := heightBJ(n, u, s, d)
		top := r + h
		if reverse {
			top = r - h
		}
		// The next b is below 1.5e15. Thus |q| <= 1e15+1,
		// |r| <= 1.5e15 and |top| <= 2e15, safe even when doubled.
		p.chargeBJ(total, v, &moments, q, top, cubic, &tmp)
		if h == 0 {
			return total
		}
		changeBJ(w, v, q, r, reverse, cubic, &tmp)
		v, w = w, v
		// At level t the shortfall has ceil((d*(t+1)-s)/u) columns.
		// Positive h implies 0 < u <= d/2, so each step halves the divisor.
		n, a, b, d = h, d, d-s+u-1, u
		if n == 1 {
			// Only the new row at x=0 remains. Its width is the first
			// column attaining level one, at most the old n-1.
			width := b / d
			p.prepareBJ(width, cubic)
			addProductBJ(total, &tmp, &v.base, big.NewInt(width))
			addProductBJ(total, &tmp, &v.t, &p.x)
			if cubic {
				addProductBJ(total, &tmp, &v.tt, &p.xx)
			}
			return total
		}
		p.prepareBJ(n, true)
	}
}
