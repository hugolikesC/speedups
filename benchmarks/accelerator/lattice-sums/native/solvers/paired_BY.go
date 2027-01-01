package main

import (
	"math/big"
	"math/bits"
)

// Cost in total degree order. The first ten entries describe a cubic.
type costBY [15]int64

func divideBY(a, d int64) (q, r int64) {
	q, r = a/d, a%d
	if r < 0 {
		q--
		r += d
	}
	return
}

// Residual steps are zero or one. Two endpoint bounds detect both
// possible straight lines without multiplying an index by a slope.
// Removing common factors tightens the remaining rounding bounds.
func reduceBY(l Line, n int64) Line {
	if l.D == 1 {
		return l
	}
	s, a := divideBY(l.A, l.D)
	t, b := divideBY(l.B, l.D)
	if a == 0 || n-1 <= (l.D-1-b)/a {
		return Line{s, t, 1}
	}
	if n-1 <= b/(l.D-a) {
		return Line{s + 1, t, 1}
	}
	g := l.D
	for a != 0 {
		g, a = a, g%a
	}
	if g != 1 {
		l.A /= g
		l.B, _ = divideBY(l.B, g)
		l.D /= g
	}
	return l
}

func offsetBY(l Line, x int64) *big.Int {
	y := new(big.Int).Mul(big.NewInt(l.A), big.NewInt(x))
	return y.Add(y, big.NewInt(l.B))
}

// Sum floors directly for charges linear in the rounded level. Only
// the initial integer part can have a step times length exceeding int64.
// The residual transpose has h <= n and (h-1)*(d/a) <= n. Its quotient
// therefore fits one word even when the dividend needs two.
func floorsBY(n, a, d int64, b *big.Int) *big.Int {
	var sum, rem, t, u big.Int
	sum.DivMod(b, big.NewInt(d), &rem)
	s, a := divideBY(a, d)
	sum.Lsh(&sum, 1)
	sum.Add(&sum, t.Mul(u.SetInt64(s), big.NewInt(n-1)))
	sum.Mul(&sum, u.SetInt64(n))
	phase := rem.Int64()
	for a != 0 {
		hi, lo := bits.Mul64(uint64(a), uint64(n))
		lo, carry := bits.Add64(lo, uint64(phase), 0)
		h, r := bits.Div64(hi+carry, lo, uint64(d))
		if h == 0 {
			break
		}
		n = int64(h)
		t.SetInt64(2*(int64(r)/a) + (n-1)*(d/a))
		sum.Add(&sum, t.Mul(&t, u.SetInt64(n)))
		a, phase, d = d%a, int64(r)%a, a
	}
	return sum.Rsh(&sum, 1)
}

// Rebase x = start + stride*i by shifting each fixed power of y
// in place, then scaling each i^k coefficient by stride^k. There is
// no pure fourth power of x. Coefficients before translation are at
// most 7*10^7, hence below 10^54 after the cubic change of variable.
func weightsBY(p costBY, start, stride int64) (out [15]*big.Int) {
	var values [15]big.Int
	for k, v := range p {
		out[k] = values[k].SetInt64(v)
	}
	if start == 0 && stride == 1 {
		return
	}
	var t big.Int
	x, h := big.NewInt(start), big.NewInt(stride)
	for j := 0; j <= 3; j++ {
		var row [4]*big.Int
		last := min(3, 4-j)
		for i := 0; i <= last; i++ {
			row[i] = out[(i+j)*(i+j+1)/2+j]
		}
		if start != 0 {
			for k := last - 1; k >= 0; k-- {
				for i := k; i < last; i++ {
					row[i].Add(row[i], t.Mul(row[i+1], x))
				}
			}
		}
		if stride != 1 {
			for i := 1; i <= last; i++ {
				for k := 0; k < i; k++ {
					row[i].Mul(row[i], h)
				}
			}
		}
	}
	return
}

// A stride is either one or the complete reduced period. In the
// latter case the level changes by exactly A on each successive term.
func totalBY(l Line, start, n, stride int64, p costBY, fourth Quartic) *big.Int {
	if n == 0 || p == [15]int64{} {
		return new(big.Int)
	}
	if p == [15]int64{p[0]} {
		return new(big.Int).Mul(big.NewInt(n), big.NewInt(p[0]))
	}
	// The primitive below only uses this routine on spans longer than
	// three points. Short calls here contain only cubic charges.
	if n <= 3 {
		return tinyBY(start, n, stride, l, l, p, p, p)
	}
	b := offsetBY(l, start)
	if stride != 1 {
		b.Div(b, big.NewInt(l.D))
		l.D = 1
	}
	if p == [15]int64{p[0], 0, p[2]} {
		z := floorsBY(n, l.A, l.D, b)
		z.Mul(z, big.NewInt(p[2]))
		return z.Add(z, new(big.Int).Mul(big.NewInt(n), big.NewInt(p[0])))
	}
	return fourth(n, l.A, b, l.D, weightsBY(p, start, stride))
}

func diffBY(a, b costBY) costBY {
	for i := range a {
		a[i] -= b[i]
	}
	return a
}

// For parallel lines with a positive gap, the floors differ just when
// (A*x+B) mod D < gap. A negative gap exchanges the alternatives.
// A single exceptional residue gives one progression since gcd(A,D)=1.
func singleBY(n int64, l, r Line, equal, other costBY, fourth Quartic) *big.Int {
	gap, d := l.B-r.B, l.D
	if gap < 0 {
		gap += d
		equal, other = other, equal
	}
	target := int64(0)
	if gap == d-1 && (gap != 1 || other == [15]int64{}) {
		target = d - 1
		equal, other = other, equal
	} else if gap != 1 {
		return nil
	}
	modulus := big.NewInt(d)
	inverse := new(big.Int).ModInverse(big.NewInt(l.A), modulus)
	first := new(big.Int).Mul(inverse, big.NewInt(target-l.B))
	start := first.Mod(first, modulus).Int64()
	result := totalBY(l, 0, n, 1, equal, fourth)
	if start < n {
		count := 1 + (n-1-start)/d
		result.Add(result, totalBY(l, start, count, d, diffBY(other, equal), fourth))
	}
	return result
}

// For up to three points inspect the rounded values directly.
func tinyBY(start, n, stride int64, l, r Line, less, equal, more costBY) *big.Int {
	var sum, row, v, t big.Int
	for point := int64(0); point < n; point++ {
		i := start + point*stride
		y := offsetBY(l, i)
		y.Div(y, big.NewInt(l.D))
		p := equal
		if l != r {
			z := offsetBY(r, i)
			z.Div(z, big.NewInt(r.D))
			switch y.Cmp(z) {
			case -1:
				p = less
			case 1:
				p = more
			}
		}
		// Ten terms of magnitude <= 2*10^6 * 4096^3 fit together.
		if i <= 4096 && y.BitLen() <= 12 {
			h := y.Int64()
			s := p[0] + i*(p[1]+i*(p[3]+i*p[6])) +
				h*(p[2]+i*(p[4]+i*p[7])+h*(p[5]+i*p[8]+h*p[9]))
			sum.Add(&sum, t.SetInt64(s))
			continue
		}
		x := big.NewInt(i)
		v.SetInt64(0)
		for j := 3; j >= 0; j-- {
			row.SetInt64(p[6+j])
			for k := 2 - j; k >= 0; k-- {
				row.Mul(&row, x)
				row.Add(&row, t.SetInt64(p[(k+j)*(k+j+1)/2+j]))
			}
			v.Mul(&v, y)
			v.Add(&v, &row)
		}
		sum.Add(&sum, &v)
	}
	return &sum
}

// On this strip z is either y or y-sign. For delta=equal-other,
// choose F with F(y)-F(y-sign)=12*delta(x,y). This identity also
// holds for negative y. The charge times 12 is then
// (12*equal(x,y)-F(x,y)) + F(x,z), two single-schedule totals.
func stripBY(lo, hi int64, l, r Line, sign int64, equal, other costBY, fourth Quartic) *big.Int {
	if hi-lo <= 3 {
		return tinyBY(lo, hi-lo, 1, l, r, other, equal, other)
	}
	if l.D == r.D && l.A == r.A {
		if z := singleBY(hi-lo, l, r, equal, other, fourth); z != nil {
			return z
		}
	}
	a := diffBY(equal, other)
	f := costBY{
		2:  sign*(12*a[0]+2*a[5]) + 6*a[2],
		4:  sign*(12*a[1]+2*a[8]) + 6*a[4],
		5:  sign*(6*a[2]+3*a[9]) + 6*a[5],
		7:  sign*12*a[3] + 6*a[7],
		8:  sign*6*a[4] + 6*a[8],
		9:  sign*4*a[5] + 6*a[9],
		11: sign * 12 * a[6], 12: sign * 6 * a[7], 13: sign * 4 * a[8], 14: sign * 3 * a[9],
	}
	for i := range equal {
		equal[i] = 12*equal[i] - f[i]
	}
	z := totalBY(l, lo, hi-lo, 1, equal, fourth)
	z.Add(z, totalBY(r, lo, hi-lo, 1, f, fourth))
	return z.Quo(z, big.NewInt(12))
}

func pairedBY(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	var eq, other costBY
	copy(eq[:], yes[:])
	copy(other[:], no[:])
	// Normalize to <=, >= or equality. eq is the charge for a tie.
	switch relation {
	case "<", ">", "!=":
		eq, other = other, eq
	}
	if eq == other || left == right {
		return totalBY(left, 0, n, 1, eq, fourth)
	}
	less, more := other, other
	switch relation {
	case "<=", ">":
		less = eq
	case ">=", "<":
		more = eq
	}
	if n <= 3 {
		return tinyBY(0, n, 1, left, right, less, eq, more)
	}
	left = reduceBY(left, n)
	right = reduceBY(right, n)
	if left == right {
		return totalBY(left, 0, n, 1, eq, fourth)
	}

	// Orient the unrounded difference to increase with x. Reverse
	// the order of alternatives, but always evaluate cost at left.
	var slope, bias, m, t big.Int
	d, r := big.NewInt(left.D), big.NewInt(right.D)
	slope.Mul(big.NewInt(left.A), r)
	slope.Sub(&slope, t.Mul(big.NewInt(right.A), d))
	bias.Mul(big.NewInt(left.B), r)
	bias.Sub(&bias, t.Mul(big.NewInt(right.B), d))
	m.Mul(d, r)
	sign := int64(1)
	if slope.Sign() < 0 {
		sign = -1
		less, more = more, less
		slope.Neg(&slope)
		bias.Neg(&bias)
		d, r = r, d
	}

	// T = M*(U-V) + r-1, with M=d*r. The possible remainders
	// imply T-M+1 <= M*(floor(U)-floor(V)) <= T+M-(d+r-1).
	// Comparing this interval to multiples of M leaves five cases:
	// strict less, less or tie, tie, greater or tie, strict greater.
	bias.Add(&bias, t.SetInt64(r.Int64()-1))
	w := big.NewInt(left.D + right.D - 1)
	var z big.Int
	cutBY := func(target *big.Int) int64 {
		if target.Cmp(&bias) <= 0 {
			return 0
		}
		if slope.Sign() == 0 {
			return n
		}
		z.Sub(target, &bias)
		if z.IsInt64() && slope.IsInt64() {
			return min(n, (z.Int64()-1)/slope.Int64()+1)
		}
		z.Sub(&z, big.NewInt(1))
		z.Quo(&z, &slope)
		if !z.IsInt64() || z.Int64() >= n {
			return n
		}
		return z.Int64() + 1
	}
	a, b, c, e := int64(0), int64(0), n, n
	if less != eq {
		a = cutBY(t.Sub(w, &m))
		b = cutBY(big.NewInt(0))
	}
	if more != eq {
		c = cutBY(w)
		e = cutBY(&m)
	}
	// Ties can join either adjacent uncertain interval. A common
	// outer charge is cheaper to sum once across the whole domain.
	if less == more && a < b {
		b = c
	} else if less == more && c < e {
		c = b
	}
	result := new(big.Int)
	if a > 0 && e < n && less == more {
		result = totalBY(left, 0, n, 1, less, fourth)
		eq = diffBY(eq, less)
		less, more = costBY{}, costBY{}
	} else {
		if a > 0 {
			result = totalBY(left, 0, a, 1, less, fourth)
		}
		if e < n {
			result.Add(result, totalBY(left, e, n-e, 1, more, fourth))
		}
	}
	if a < b {
		result.Add(result, stripBY(a, b, left, right, -sign, eq, less, fourth))
	}
	if b < c {
		result.Add(result, totalBY(left, b, c-b, 1, eq, fourth))
	}
	if c < e {
		result.Add(result, stripBY(c, e, left, right, sign, eq, more, fourth))
	}
	return result
}
