package main

import "math/big"

// Each schedule is affine plus a rounded residual. When the residual
// stays in a single strip for the entire job, discard it exactly. Use
// divisions to test travel without forming a product as large as 10^30.
func reduceD(n int64, l Line) Line {
	if l.D == 1 {
		return l
	}
	u, a := l.A/l.D, l.A%l.D
	v, b := l.B/l.D, l.B%l.D
	if a < 0 {
		u--
		a += l.D
	}
	if b < 0 {
		v--
		b += l.D
	}
	if a == 0 || n-1 <= (l.D-1-b)/a {
		return Line{u, v, 1}
	}
	if n-1 <= b/(l.D-a) {
		return Line{u + 1, v, 1}
	}
	return l
}

// E = d*r*(V-U), where U and V are the unrounded left and right
// lines. The remainders give E = d*r*(z-y) + error in [r-d*r,d*r-d].
// In increasing E order the five regions are
// z<y, z in {y-1,y}, z=y, z in {y,y+1}, z>y.
// Only the first two cuts are needed for y<=z. For a falling E return
// boundaries in descending column order. A cut gives the number of
// columns below its threshold for rising E, at or above it for falling E.
func cutsD(n int64, l, r Line, equal bool) ([4]int64, bool) {
	var cuts [4]int64
	count := 2
	if equal {
		count = 4
	}
	// Keep each product at most 2^61. A numerator uses at most three
	// such products plus one denominator and one, so it fits int64.
	if max(l.A, -l.A, l.B, -l.B, l.D, r.A, -r.A, r.B, -r.B, r.D) <= (1<<61)/max(l.D, r.D) {
		a := r.A*l.D - l.A*r.D
		b := r.B*l.D - l.B*r.D
		unit := l.D * r.D
		levels := [4]int64{r.D - unit, 1 - l.D, r.D, unit - l.D + 1}
		for i := 0; i < count; i++ {
			v := levels[i] - b - 1
			if a < 0 {
				v = b - levels[i]
			}
			if v >= 0 {
				cuts[i] = n
				if a != 0 {
					cuts[i] = min(n, v/max(a, -a)+1)
				}
			}
		}
		return cuts, a < 0
	}
	d, h := big.NewInt(l.D), big.NewInt(r.D)
	var a, b, u, t big.Int
	a.Mul(big.NewInt(r.A), d)
	a.Sub(&a, t.Mul(big.NewInt(l.A), h))
	b.Mul(big.NewInt(r.B), d)
	b.Sub(&b, t.Mul(big.NewInt(l.B), h))
	u.Mul(d, h)
	levels := [4]*big.Int{new(big.Int).Sub(h, &u), big.NewInt(1 - l.D), h, nil}
	if equal {
		levels[3] = new(big.Int).Add(&u, levels[1])
	}
	falling := a.Sign() < 0
	a.Abs(&a)
	one := big.NewInt(1)
	for i := 0; i < count; i++ {
		if falling {
			t.Sub(&b, levels[i])
		} else {
			t.Sub(levels[i], &b)
			t.Sub(&t, one)
		}
		if t.Sign() >= 0 {
			cuts[i] = n
			if a.Sign() != 0 {
				t.Quo(&t, &a)
				if t.IsInt64() && t.Int64() < n {
					cuts[i] = t.Int64() + 1
				}
			}
		}
	}
	return cuts, falling
}

// Twelve times the cubic prefix when the charge ignores both floors.
func prefixD(n int64, w *[15]int64) *big.Int {
	var sum, x, tmp big.Int
	a, b, c, d := w[0], w[1], w[3], w[6]
	x.SetInt64(n)
	sum.SetInt64(3 * d)
	for _, v := range [...]int64{4*c - 6*d, 6*(b-c) + 3*d, 12*a - 6*b + 2*c} {
		sum.Mul(&sum, &x)
		sum.Add(&sum, tmp.SetInt64(v))
	}
	return sum.Mul(&sum, &x)
}

// Evaluate one interval with at most one call. Translate x by
// the smaller boundary using successive Horner updates for each power
// of the rounded variable. No polynomial here has a pure x^4 term.
func pieceD(start, stop int64, l Line, w [15]int64, fourth Quartic) *big.Int {
	if start == stop || w == ([15]int64{}) {
		return new(big.Int)
	}
	if start > stop {
		start, stop = stop, start
	}
	n := stop - start
	if w == ([15]int64{w[0]}) {
		return new(big.Int).Mul(big.NewInt(n), big.NewInt(w[0]))
	}
	if w == ([15]int64{0: w[0], 1: w[1], 3: w[3], 6: w[6]}) {
		sum := prefixD(stop, &w)
		if start != 0 {
			sum.Sub(sum, prefixD(start, &w))
		}
		return sum.Quo(sum, big.NewInt(12))
	}
	moves := [...][2]int{
		{3, 6}, {1, 3}, {0, 1}, {3, 6}, {1, 3}, {3, 6},
		{7, 11}, {4, 7}, {2, 4}, {7, 11}, {4, 7}, {7, 11},
		{8, 12}, {5, 8}, {8, 12}, {9, 13},
	}
	b := big.NewInt(l.B)
	var x, tmp big.Int
	if start != 0 {
		x.SetInt64(start)
		b.Add(b, tmp.Mul(&x, big.NewInt(l.A)))
	}
	// Each initial weight is at most 64*10^6. After any partial shift
	// it is at most 64*10^6*(1+start)^3, below 2^63 here and 10^53
	// on the full domain. The shifted intercept stays below 2*10^30.
	small := start <= 4096
	if small && start != 0 {
		for _, v := range moves {
			w[v[0]] += start * w[v[1]]
		}
	}
	var vals [15]big.Int
	var p [15]*big.Int
	for i, v := range w {
		p[i] = vals[i].SetInt64(v)
	}
	if !small {
		for _, v := range moves {
			t, s := p[v[0]], p[v[1]]
			if s.Sign() != 0 {
				t.Add(t, tmp.Mul(&x, s))
			}
		}
	}
	// Keep an independent result even if the callback reuses its storage.
	return tmp.Set(fourth(n, l.A, b, l.D, p))
}

func plainD(start, stop int64, l Line, c [10]int64, fourth Quartic) *big.Int {
	// A few isolated positions need no translated coefficients.
	lo, hi := min(start, stop), max(start, stop)
	if hi-lo <= 3 && c != ([10]int64{c[0]}) {
		return shortD(lo, hi, l, l, true, c, c)
	}
	var w [15]int64
	copy(w[:], c[:])
	return pieceD(start, stop, l, w, fourth)
}

// For x <= 4096 the numerator fits even after a one-level shift.
func tinyFloorD(x int64, l Line) int64 {
	v := l.A*x + l.B
	q := v / l.D
	if v%l.D < 0 {
		q--
	}
	return q
}

// A crossing strip often consists of just one or two positions.
// Use exact floors and nested evaluation for these tiny ranges.
func shortD(lo, hi int64, l, r Line, equal bool, yes, no [10]int64) *big.Int {
	var total, x, y, z, u, v, charge, part big.Int
	for i := lo; i < hi; i++ {
		if i <= 4096 {
			j := tinyFloorD(i, l)
			if -4096 <= j && j <= 4096 {
				k := tinyFloorD(i, r)
				c := &no
				if j == k || (!equal && j < k) {
					c = &yes
				}
				// At most ten terms, each bounded by 2*10^6*4096^3.
				point := c[0] + i*(c[1]+i*(c[3]+i*c[6])) +
					j*(c[2]+i*(c[4]+i*c[7])+j*(c[5]+i*c[8]+j*c[9]))
				total.Add(&total, u.SetInt64(point))
				continue
			}
		}
		x.SetInt64(i)
		y.Mul(&x, u.SetInt64(l.A))
		y.Add(&y, u.SetInt64(l.B))
		y.Div(&y, u.SetInt64(l.D))
		z.Mul(&x, u.SetInt64(r.A))
		z.Add(&z, u.SetInt64(r.B))
		z.Div(&z, u.SetInt64(r.D))
		c := &no
		cmp := y.Cmp(&z)
		if cmp == 0 || (!equal && cmp < 0) {
			c = &yes
		}
		charge.SetInt64(0)
		for j := 3; j >= 0; j-- {
			part.SetInt64(0)
			for k := 3 - j; k >= 0; k-- {
				index := (k+j)*(k+j+1)/2 + j
				part.Mul(&part, &x)
				part.Add(&part, v.SetInt64(c[index]))
			}
			charge.Mul(&charge, &y)
			charge.Add(&charge, &part)
		}
		total.Add(&total, &charge)
	}
	return &total
}

// On this interval z equals y or y-1. Let P pay for a tie, Q otherwise.
// Choose F(t)-F(t-1)=12*(P(t)-Q(t)), with F(0)=12*P(0) for each x.
// Then F(z)+(12*P-F)(y) pays exactly 12 times the desired amount.
// Absorbing P into these two sums avoids a third pass over the strip.
func bandD(start, stop int64, l, r Line, p, q [10]int64, fourth Quartic) *big.Int {
	if start > stop {
		start, stop = stop, start
	}
	if stop-start <= 3 {
		return shortD(start, stop, l, r, true, p, q)
	}
	var d [10]int64
	for i := range d {
		d[i] = p[i] - q[i]
	}
	// d is always the original branch difference or its negative.
	// Each branch and difference has magnitude at most 2*10^6 per term.
	f := [15]int64{
		12 * p[0], 12 * p[1], 12*d[0] + 6*d[2] + 2*d[5],
		12 * p[3], 12*d[1] + 6*d[4] + 2*d[8], 6*(d[2]+d[5]) + 3*d[9],
		12 * p[6], 12*d[3] + 6*d[7], 6 * (d[4] + d[8]), 4*d[5] + 6*d[9],
		0, 12 * d[6], 6 * d[7], 4 * d[8], 3 * d[9],
	}
	var g [15]int64
	for i, v := range f {
		g[i] = -v
		if i < 10 {
			g[i] += 12 * p[i]
		}
	}
	var total big.Int
	total.Set(pieceD(start, stop, r, f, fourth))
	total.Add(&total, pieceD(start, stop, l, g, fourth))
	return total.Quo(&total, big.NewInt(12))
}

// Normalize to y<=z or y==z by complementing the branches and, for
// a strict inequality, shifting the right schedule one level down.
func pairedD(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	l := reduceD(n, left)
	if yes == no {
		return plainD(0, n, l, yes, fourth)
	}
	r := reduceD(n, right)
	equal := relation == "==" || relation == "!="
	if relation == ">" || relation == ">=" || relation == "!=" {
		yes, no = no, yes
	}
	if relation == "<" || relation == ">=" {
		r.B -= r.D
	}
	if n <= 3 {
		return shortD(0, n, l, r, equal, yes, no)
	}

	// Equal slopes with matching denominators need only a phase check.
	if l.A == r.A && l.D == r.D {
		if equal && r.B > l.B {
			r.B -= r.D
			yes, no = no, yes
		}
		if r.B >= l.B {
			return plainD(0, n, l, yes, fourth)
		}
		if r.B <= l.B-l.D {
			return plainD(0, n, l, no, fourth)
		}
		return bandD(0, n, l, r, yes, no, fourth)
	}

	cuts, falling := cutsD(n, l, r, equal)
	first, last := int64(0), n
	if falling {
		first, last = last, first
	}
	begin, end := cuts[0], cuts[1]
	if equal {
		end = cuts[3]
	}
	if equal && begin == end {
		return plainD(0, n, l, no, fourth)
	}

	var total big.Int
	if equal && first != begin && end != last {
		// Both outside runs pay no. Charge that once over the whole
		// schedule and add only the difference at ties.
		total.Set(plainD(0, n, l, no, fourth))
		for i := range yes {
			yes[i] -= no[i]
		}
		no = [10]int64{}
	} else {
		if first != begin {
			total.Set(plainD(first, begin, l, no, fourth))
		}
		if end != last {
			after := yes
			if equal {
				after = no
			}
			total.Add(&total, plainD(end, last, l, after, fourth))
		}
	}
	if begin == end {
		return &total
	}
	if !equal {
		return total.Add(&total, bandD(begin, end, l, r, yes, no, fourth))
	}

	// Merge guaranteed ties into a neighboring mixed strip, if present.
	if begin == cuts[1] && cuts[2] == end {
		return total.Add(&total, plainD(begin, end, l, yes, fourth))
	}
	if begin != cuts[1] {
		total.Add(&total, bandD(begin, cuts[2], l, r, yes, no, fourth))
		begin = cuts[2]
	}
	if begin != end {
		// Where z is y or y+1, test z-1 instead and reverse the charge.
		r.B -= r.D
		total.Add(&total, bandD(begin, end, l, r, no, yes, fourth))
	}
	return &total
}
