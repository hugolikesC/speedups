package main

import "math/big"

// Euclidean division with d>0. The input integers and a shift of up to
// two denominators are at most 3*10^15 in magnitude.
func splitAY(v, d int64) (int64, int64) {
	q, r := v/d, v%d
	if r < 0 {
		q--
		r += d
	}
	return q, r
}

// Replace a line by an exactly equivalent rounded line on [0,n).
// The residual of an integer slope stays in [0,D) if it does so at
// both ends. Compare by division to avoid forming A*n in int64.
func reduceAY(l Line, n int64) Line {
	k, r := splitAY(l.A, l.D)
	h, s := splitAY(l.B, l.D)
	if r == 0 || n-1 <= (l.D-1-s)/r {
		return Line{k, h, 1}
	}
	if n-1 <= s/(l.D-r) {
		return Line{k + 1, h, 1}
	}
	// Dividing by gcd(A,D) loses no fractional information needed for
	// the floor. This also identifies equal rates in different units.
	g := l.D
	for r != 0 {
		g, r = r, g%r
	}
	b, _ := splitAY(l.B, g)
	return Line{l.A / g, b, l.D / g}
}

// Offset at the start of a subrange. Its magnitude is below 2*10^30.
func offsetAY(l Line, x int64) *big.Int {
	b := big.NewInt(l.B)
	if x != 0 {
		b.Add(b, new(big.Int).Mul(big.NewInt(l.A), big.NewInt(x)))
	}
	return b
}

// Avoid a pair of polynomial sums for a very short transition.
// Either coordinate can be large when the strip starts far from zero.
func tinyAY(lo, hi int64, l, r Line, eq bool, yes, no [10]int64) *big.Int {
	out := new(big.Int)
	y, z := offsetAY(l, lo), offsetAY(r, lo)
	compare := yes != no
	var x, u, v, value, part, t big.Int
	for i := lo; i < hi; i++ {
		x.SetInt64(i)
		u.Div(y, big.NewInt(l.D))
		c := yes
		if compare {
			v.Div(z, big.NewInt(r.D))
			if diff := u.Cmp(&v); diff > 0 || eq && diff != 0 {
				c = no
			}
		}
		value.SetInt64(c[9])
		for j := 2; j >= 0; j-- {
			part.SetInt64(c[6+j])
			for k := 2; k >= j; k-- {
				part.Mul(&part, &x)
				part.Add(&part, t.SetInt64(c[k*(k+1)/2+j]))
			}
			value.Mul(&value, &u)
			value.Add(&value, &part)
		}
		out.Add(out, &value)
		y.Add(y, t.SetInt64(l.A))
		z.Add(z, t.SetInt64(r.A))
	}
	return out
}

// Sum the x-only part over [0,n) in closed form.
func pureAY(n int64, p *[15]int64) *big.Int {
	v := new(big.Int).Mul(big.NewInt(n), big.NewInt(p[0]))
	if n <= 1 || p[1] == 0 && p[3] == 0 && p[6] == 0 {
		return v
	}
	var s, t big.Int
	s.Mul(big.NewInt(n), big.NewInt(n-1))
	s.Rsh(&s, 1)
	t.Mul(&s, big.NewInt(p[6]))
	t.Add(&t, big.NewInt(p[1]))
	v.Add(v, t.Mul(&t, &s))
	if p[3] != 0 {
		t.Mul(&s, big.NewInt(2*n-1))
		t.Quo(&t, big.NewInt(3))
		v.Add(v, t.Mul(&t, big.NewInt(p[3])))
	}
	return v
}

func sumAY(lo, hi int64, l Line, p [15]int64, fourth Quartic) *big.Int {
	if lo >= hi || p == [15]int64{} {
		return new(big.Int)
	}
	test := p
	test[0], test[1], test[3], test[6] = 0, 0, 0, 0
	if test == [15]int64{} || l.A == 0 && l.B == 0 {
		v := pureAY(hi, &p)
		if lo > 0 {
			v.Sub(v, pureAY(lo, &p))
		}
		return v
	}
	return fourth(hi-lo, l.A, offsetAY(l, lo), l.D, shiftAY(lo, &p))
}

// Shift x to start at zero so each interval needs just one callback.
// No polynomial here has an x^4 term. Repeated synthetic division in
// each y column introduces powers at most lo^3. All translated coefficients
// are below 10^54 since the unshifted ones are below 10^8.
func shiftAY(lo int64, p *[15]int64) [15]*big.Int {
	var a [15]big.Int
	var q [15]*big.Int
	for i, v := range p {
		q[i] = a[i].SetInt64(v)
	}
	if lo != 0 {
		s := big.NewInt(lo)
		var term big.Int
		for j := 0; j <= 3; j++ {
			maxDegree := 4
			if j == 0 {
				maxDegree = 3
			}
			for low := j; low < maxDegree; low++ {
				for degree := maxDegree - 1; degree >= low; degree-- {
					i := degree*(degree+1)/2 + j
					v := q[i+degree+1]
					if v.Sign() != 0 {
						q[i].Add(q[i], term.Mul(v, s))
					}
				}
			}
		}
	}
	return q
}

func fixedAY(lo, hi int64, l Line, c [10]int64, fourth Quartic) *big.Int {
	if hi-lo == 1 && c != [10]int64{} {
		return tinyAY(lo, hi, l, l, true, c, c)
	}
	var p [15]int64
	copy(p[:], c[:])
	return sumAY(lo, hi, l, p, fourth)
}

// In this strip z=y or y-1. Construct F with the backward difference
// F(x,t)-F(x,t-1) = 12*(same(x,t)-lower(x,t)) for every signed t.
// Then 12*same(x,y)-F(x,y)+F(x,z) is twelve times the chosen charge.
// Folding the base into the y polynomial avoids a third callback.
func bandAY(lo, hi int64, l, r Line, same, lower [10]int64, fourth Quartic) *big.Int {
	if hi-lo <= 4 {
		return tinyAY(lo, hi, l, r, true, same, lower)
	}
	var d [10]int64
	for i, v := range same {
		d[i] = v - lower[i]
	}
	f := [15]int64{0, 0, 12*d[0] + 6*d[2] + 2*d[5], 0,
		12*d[1] + 6*d[4] + 2*d[8], 6*d[2] + 6*d[5] + 3*d[9], 0,
		12*d[3] + 6*d[7], 6*d[4] + 6*d[8], 4*d[5] + 6*d[9],
		0, 12 * d[6], 6 * d[7], 4 * d[8], 3 * d[9]}
	var g [15]int64
	for i, v := range f {
		g[i] = -v
		if i < 10 {
			g[i] += 12 * same[i]
		}
	}
	var total big.Int
	total.Set(sumAY(lo, hi, l, g, fourth))
	total.Add(&total, sumAY(lo, hi, r, f, fourth))
	return total.Quo(&total, big.NewInt(12))
}

// A single exceptional remainder occurs on an arithmetic progression.
// The reduced A is coprime to D. Find the first x attaining that phase,
// then x advances by D and y by A. Only the baseline needs a rounded
// sum. The correction is a cubic on an integer line.
func phaseAY(n int64, l Line, rem int64, usual, rare [10]int64, fourth Quartic) *big.Int {
	out := fixedAY(0, n, l, usual, fourth)
	d := big.NewInt(l.D)
	inv := new(big.Int).ModInverse(big.NewInt(l.A), d)
	inv.Mul(inv, big.NewInt(rem-l.B))
	start := inv.Mod(inv, d).Int64()
	if start >= n {
		return out
	}
	count := 1 + (n-1-start)/l.D
	for i, v := range usual {
		rare[i] -= v
	}
	if rare == ([10]int64{rare[0]}) {
		return out.Add(out, new(big.Int).Mul(big.NewInt(rare[0]), big.NewInt(count)))
	}
	if count == 1 {
		return out.Add(out, tinyAY(start, start+1, l, l, true, rare, rare))
	}
	var p [15]int64
	copy(p[:], rare[:])
	q := shiftAY(start, &p)
	// Substitute x=start+D*i. Combined powers of start and D have
	// degree at most three, keeping coefficients below 10^54.
	for degree := 1; degree <= 3; degree++ {
		for j := 0; j < degree; j++ {
			v := q[degree*(degree+1)/2+j]
			for k := j; k < degree; k++ {
				v.Mul(v, d)
			}
		}
	}
	y := offsetAY(l, start)
	return out.Add(out, fourth(count, l.A, y.Div(y, d), 1, q))
}

// Parallel normalized lines have the same A and D. If the two floors
// can differ by one, a single interval of D possible remainders decides.
func parallelAY(n int64, l, r Line, eq bool, yes, no [10]int64, fourth Quartic) *big.Int {
	diff := r.B - l.B
	if diff <= -l.D || eq && diff >= l.D {
		return fixedAY(0, n, l, no, fourth)
	}
	if diff == 0 || !eq && diff > 0 {
		return fixedAY(0, n, l, yes, fourth)
	}
	if diff > 0 {
		r.B -= r.D
		yes, no = no, yes
	}
	// The lower charge applies when (A*x+B) mod D is below this gap.
	gap := l.B - r.B
	if gap == 1 {
		return phaseAY(n, l, 0, yes, no, fourth)
	}
	if gap == l.D-1 {
		return phaseAY(n, l, l.D-1, no, yes, fourth)
	}
	return bandAY(0, n, l, r, yes, no, fourth)
}

// First index where a*x+b reaches threshold on an increasing line,
// or drops strictly below it on a decreasing line. Clamp before narrowing.
func cutAY(n int64, a, b, threshold *big.Int) int64 {
	var q, t big.Int
	if a.Sign() > 0 {
		q.Sub(threshold, b)
		q.Sub(&q, t.SetInt64(1))
		q.Div(&q, a)
	} else {
		q.Sub(b, threshold)
		q.Div(&q, t.Neg(a))
	}
	if q.Sign() < 0 {
		return 0
	}
	if !q.IsInt64() || q.Int64() >= n-1 {
		return n
	}
	return q.Int64() + 1
}

// pairedAY splits a comparison into at most two ambiguous strips plus
// the definite parts. It uses at most five calls, independent of n.
func pairedAY(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// Normalize to y <= z or y == z without changing the left input
	// to either cost polynomial.
	if relation == ">" || relation == ">=" || relation == "!=" {
		yes, no = no, yes
	}
	eq := relation == "==" || relation == "!="
	if relation == "<" || relation == ">=" {
		right.B -= right.D
	}
	if n <= 4 {
		return tinyAY(0, n, left, right, eq, yes, no)
	}
	l := reduceAY(left, n)
	if yes == no {
		return fixedAY(0, n, l, yes, fourth)
	}
	r := reduceAY(right, n)
	if l.A == r.A && l.D == r.D {
		return parallelAY(n, l, r, eq, yes, no, fourth)
	}

	// The unrounded right minus left difference is (a*x+b)/d.
	// If either line is integer-valued, floor of this expression gives
	// the exact rounded difference after the indicated ceiling adjustment.
	var a, b, d, t big.Int
	u, v := big.NewInt(l.D), big.NewInt(r.D)
	a.Mul(big.NewInt(r.A), u)
	a.Sub(&a, t.Mul(big.NewInt(l.A), v))
	b.Mul(big.NewInt(r.B), u)
	b.Sub(&b, t.Mul(big.NewInt(l.B), v))
	d.Mul(u, v)
	exact := l.D == 1 || r.D == 1
	if r.D == 1 {
		b.Add(&b, t.SetInt64(l.D-1))
	}

	// Outside the two unit strips the order is certain. On the negative
	// strip z equals y or y-1. On the positive strip z equals y or y+1.
	mid := cutAY(n, &a, &b, big.NewInt(0))
	low, high := mid, mid
	if !exact {
		low = cutAY(n, &a, &b, t.Sub(big.NewInt(1), &d))
	}
	if eq {
		high = cutAY(n, &a, &b, &d)
	}
	lo, hi := min(low, high), max(low, high)
	out := new(big.Int)
	if eq && lo > 0 && hi < n {
		// Two exterior intervals have the same charge. Pay it for the
		// entire domain once and retain only the correction inside.
		out.Set(fixedAY(0, n, l, no, fourth))
		for i, v := range no {
			yes[i] -= v
		}
		no = [10]int64{}
	} else {
		before, after := no, yes
		if eq {
			after = no
		}
		if a.Sign() < 0 {
			before, after = after, before
		}
		if lo > 0 {
			out.Add(out, fixedAY(0, lo, l, before, fourth))
		}
		if hi < n {
			out.Add(out, fixedAY(hi, n, l, after, fourth))
		}
	}
	if low != mid {
		out.Add(out, bandAY(min(low, mid), max(low, mid), l, r, yes, no, fourth))
	}
	if high != mid {
		x0, x1 := min(mid, high), max(mid, high)
		if exact {
			out.Add(out, fixedAY(x0, x1, l, yes, fourth))
		} else {
			r.B -= r.D
			out.Add(out, bandAY(x0, x1, l, r, no, yes, fourth))
		}
	}
	return out
}
