package main

import "math/big"

// Division with a nonnegative remainder for the signed schedule inputs.
func splitPairAE(a, d int64) (int64, int64) {
	q, r := a/d, a%d
	if r < 0 {
		q--
		r += d
	}
	return q, r
}

func reducePairAE(l Line, span int64) Line {
	if l.D == 1 {
		return l
	}
	q, r := splitPairAE(l.A, l.D)
	k, s := splitPairAE(l.B, l.D)
	// If all discarded fractions fit between the endpoint residuals
	// of one integer line, even a fractional slope is affine here.
	if r <= (l.D-1-s)/span {
		return Line{q, k, 1}
	}
	if l.D-r <= s/span {
		return Line{q + 1, k, 1}
	}
	g := l.D
	for r != 0 {
		g, r = r, g%r
	}
	if g > 1 {
		// A remainder below g cannot change the reduced floor.
		l.A /= g
		l.B, _ = splitPairAE(l.B, g)
		l.D /= g
	}
	return l
}

// Orient the unrounded right-minus-left gap to be increasing, and
// multiply by S = d*e, where the two denominators in this order are
// d and e. The difference of the discarded fractions times S lies in
// [e-S,S-d]. The four cuts delimit five intervals, in order from
// strictly below through two unit bands around equality to strictly above.
// With an integer line both ambiguous intervals disappear.
func cutsPairAE(n int64, l, r Line) (cuts [4]int64, reversed bool) {
	d, e := l.D, r.D
	// Each product here is at most 10^18 and each difference of a
	// threshold and the intercept at most 3*10^18. Never form a*n.
	if max(d, e, l.A, -l.A, l.B, -l.B, r.A, -r.A, r.B, -r.B) <= 1000000000 {
		a, b, s := r.A*d-l.A*e, r.B*d-l.B*e, d*e
		if a < 0 {
			reversed = true
			a, b, d, e = -a, -b, e, d
		}
		for i, t := range [...]int64{e - s, 1 - d, e, s - d + 1} {
			if b < t {
				cuts[i] = n
				if a != 0 {
					cuts[i] = min(n, 1+(t-b-1)/a)
				}
			}
		}
		return
	}
	var a, b, s, tmp, last big.Int
	a.Mul(big.NewInt(r.A), big.NewInt(d))
	a.Sub(&a, tmp.Mul(big.NewInt(l.A), big.NewInt(e)))
	b.Mul(big.NewInt(r.B), big.NewInt(d))
	b.Sub(&b, tmp.Mul(big.NewInt(l.B), big.NewInt(e)))
	s.Mul(big.NewInt(d), big.NewInt(e))
	if a.Sign() < 0 {
		reversed = true
		a.Neg(&a)
		b.Neg(&b)
		d, e = e, d
	}
	last.Mul(&a, tmp.SetInt64(n-1)).Add(&last, &b)
	cut := func(t *big.Int) int64 {
		if t.Cmp(&b) <= 0 {
			return 0
		}
		if t.Cmp(&last) > 0 {
			return n
		}
		// The clipped threshold guarantees a positive slope and a
		// quotient in [0,n-2], even beyond the int64 product range.
		t.Sub(t, &b).Sub(t, big.NewInt(1))
		return 1 + t.Quo(t, &a).Int64()
	}
	cuts[0] = cut(tmp.Sub(big.NewInt(e), &s))
	cuts[1] = cut(tmp.SetInt64(1 - d))
	cuts[2] = cut(tmp.SetInt64(e))
	cuts[3] = cut(tmp.Add(&s, big.NewInt(1-d)))
	return
}

// Short bands use literal samples without building the two primitives.
func fewPairAE(ans *big.Int, lo, hi int64, l, r Line, below, above bool, same, diff [10]int64) {
	// At the start, both numerators fit in 64 bits. With |y|<=1000
	// even 64 cubic charges have magnitude <=64*10*2e6*1000^3.
	if hi <= 64 {
		var total int64
		for ; lo < hi; lo++ {
			y, _ := splitPairAE(l.A*lo+l.B, l.D)
			if y < -1000 || y > 1000 {
				break
			}
			z, _ := splitPairAE(r.A*lo+r.B, r.D)
			c := &same
			if below && z < y || above && z > y {
				c = &diff
			}
			total += c[0] + lo*(c[1]+lo*(c[3]+lo*c[6])) +
				y*(c[2]+lo*(c[4]+lo*c[7])+y*(c[5]+lo*c[8]+y*c[9]))
		}
		ans.Add(ans, big.NewInt(total))
	}
	// A short interval can also start near 10^15.
	var x, y, z, value, row, tmp big.Int
	for i := lo; i < hi; i++ {
		x.SetInt64(i)
		y.Mul(&x, tmp.SetInt64(l.A)).Add(&y, tmp.SetInt64(l.B)).Div(&y, tmp.SetInt64(l.D))
		z.Mul(&x, tmp.SetInt64(r.A)).Add(&z, tmp.SetInt64(r.B)).Div(&z, tmp.SetInt64(r.D))
		c := &same
		order := z.Cmp(&y)
		if below && order < 0 || above && order > 0 {
			c = &diff
		}
		value.SetInt64(0)
		for j := 3; j >= 0; j-- {
			row.SetInt64(c[6+j])
			for k := 2; k >= j; k-- {
				row.Mul(&row, &x).Add(&row, tmp.SetInt64(c[k*(k+1)/2+j]))
			}
			value.Mul(&value, &y).Add(&value, &row)
		}
		ans.Add(ans, &value)
	}
}

// Collapse an affine charge by substituting y=A*x+B through Horner
// evaluation in y. Each coefficient remains a polynomial in x.
func straightPairAE(ans *big.Int, lo, hi int64, l Line, c [10]int64) {
	var poly [4]big.Int
	var tmp, first, last, moment big.Int
	a, b := big.NewInt(l.A), big.NewInt(l.B)
	highest := 3
	if l.A == 0 && l.B == 0 {
		highest = 0
	}
	for j := highest; j >= 0; j-- {
		for i := 3 - j; i >= 0; i-- {
			p := &poly[i]
			k := i + j
			tmp.Mul(p, b)
			p.Add(&tmp, big.NewInt(c[k*(k+1)/2+j]))
			if i > 0 && l.A != 0 {
				p.Add(p, tmp.Mul(&poly[i-1], a))
			}
		}
	}
	first.Mul(big.NewInt(lo), tmp.SetInt64(lo-1)).Rsh(&first, 1)
	last.Mul(big.NewInt(hi), tmp.SetInt64(hi-1)).Rsh(&last, 1)
	ans.Add(ans, tmp.Mul(&poly[0], big.NewInt(hi-lo)))
	moment.Sub(&last, &first)
	ans.Add(ans, tmp.Mul(&poly[1], &moment))
	if poly[3].Sign() != 0 {
		moment.Mul(&moment, tmp.Add(&last, &first))
		ans.Add(ans, tmp.Mul(&poly[3], &moment))
	}
	if poly[2].Sign() != 0 {
		moment.Mul(&last, tmp.SetInt64(2*hi-1))
		moment.Sub(&moment, tmp.Mul(&first, big.NewInt(2*lo-1)))
		moment.Quo(&moment, big.NewInt(3))
		ans.Add(ans, tmp.Mul(&poly[2], &moment))
	}
}

// Translate x by lo once per sum. Within each power of t, repeated
// adjacent additions generate the binomial expansion. No pure x^4 term
// occurs, so the largest translated coefficient is below 10^54.
func sumPairAE(lo, hi int64, l Line, c [15]int64, fourth Quartic) *big.Int {
	if c == [15]int64{} {
		return new(big.Int)
	}
	var data [15]big.Int
	var args [15]*big.Int
	for i, v := range c {
		args[i] = data[i].SetInt64(v)
	}
	b := big.NewInt(l.B)
	if lo != 0 {
		var tmp big.Int
		step := big.NewInt(lo)
		b.Add(b, tmp.Mul(step, big.NewInt(l.A)))
		for j := 0; j <= 3; j++ {
			for start := 3; start >= j; start-- {
				for k := start; k <= 3; k++ {
					i := k*(k+1)/2 + j
					if data[i+k+1].Sign() != 0 {
						data[i].Add(&data[i], tmp.Mul(step, &data[i+k+1]))
					}
				}
			}
		}
	}
	return fourth(hi-lo, l.A, b, l.D, args)
}

func plainPairAE(ans *big.Int, lo, hi int64, l Line, c [10]int64, fourth Quartic) {
	if lo >= hi || c == [10]int64{} {
		return
	}
	if c[2]|c[4]|c[5]|c[7]|c[8]|c[9] == 0 {
		l = Line{0, 0, 1}
		if c[1]|c[3]|c[6] == 0 {
			ans.Add(ans, new(big.Int).Mul(big.NewInt(hi-lo), big.NewInt(c[0])))
			return
		}
	}
	// A globally nonintegral schedule may become affine after a cut.
	// Remove the nearest integral slope and test the residual endpoints.
	span := hi - lo - 1
	if l.D > 1 && span < l.D {
		u, r := splitPairAE(l.A, l.D)
		if 2*r > l.D {
			u++
			r -= l.D
		}
		if span == 0 || max(r, -r) <= (l.D-1)/span {
			var intercept, phase big.Int
			intercept.Mul(big.NewInt(r), big.NewInt(lo)).Add(&intercept, big.NewInt(l.B))
			intercept.DivMod(&intercept, big.NewInt(l.D), &phase)
			// |r*span|<D. The absolute intercept is at most
			// lo/2 + |B|/D + 1, so both conversions fit.
			last := phase.Int64() + r*span
			if 0 <= last && last < l.D {
				l = Line{u, intercept.Int64(), 1}
			}
		}
	}
	if l.D == 1 {
		straightPairAE(ans, lo, hi, l, c)
		return
	}
	var w [15]int64
	copy(w[:], c[:])
	ans.Add(ans, sumPairAE(lo, hi, l, w, fourth))
}

// Throughout a band z equals y or y+sign. Choose the discrete primitive
// P with P(x,t+sign)-P(x,t) = 12*(diff-same)(x,t). The full charge is
// then (12*same-P)(x,y) + P(x,z) in scaled units. This works for either
// orientation and for negative heights, with just two rounded sums.
func bandPairAE(ans *big.Int, lo, hi int64, l, r Line, sign int64, same, diff [10]int64, fourth Quartic) {
	if hi-lo <= 4 {
		fewPairAE(ans, lo, hi, l, r, true, true, same, diff)
		return
	}
	v := diff
	for i, a := range same {
		v[i] -= a
	}
	// Differences are bounded by 2*10^6. Before translation even
	// the combined left coefficient is below 65*10^6 in magnitude.
	p := [15]int64{
		2:  sign*(12*v[0]+2*v[5]) - 6*v[2],
		4:  sign*(12*v[1]+2*v[8]) - 6*v[4],
		5:  sign*(6*v[2]+3*v[9]) - 6*v[5],
		7:  12*sign*v[3] - 6*v[7],
		8:  6 * (sign*v[4] - v[8]),
		9:  4*sign*v[5] - 6*v[9],
		11: 12 * sign * v[6], 12: 6 * sign * v[7], 13: 4 * sign * v[8], 14: 3 * sign * v[9],
	}
	var q [15]int64
	for i, a := range p {
		q[i] = -a
	}
	for i, a := range same {
		q[i] += 12 * a
	}
	u := sumPairAE(lo, hi, l, q, fourth)
	w := sumPairAE(lo, hi, r, p, fourth)
	var band big.Int
	band.Add(u, w).Quo(&band, big.NewInt(12))
	ans.Add(ans, &band)
}

func pairedAE(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	ans := new(big.Int)
	if n == 0 {
		return ans
	}
	// Normalize so equality pays yes. Below and above say which
	// strict orders of the right floor instead pay no.
	if relation == "<" || relation == ">" || relation == "!=" {
		yes, no = no, yes
	}
	below := relation != "<" && relation != ">="
	above := relation != ">" && relation != "<="
	if n <= 8 {
		fewPairAE(ans, 0, n, left, right, below, above, yes, no)
		return ans
	}
	uniform := yes == no || left == right
	left = reducePairAE(left, n-1)
	if !uniform {
		right = reducePairAE(right, n-1)
	}
	if uniform || left == right {
		plainPairAE(ans, 0, n, left, yes, fourth)
		return ans
	}
	cuts, reversed := cutsPairAE(n, left, right)
	sign := int64(1)
	if reversed {
		below, above = above, below
		sign = -1
	}
	a, b, c, d := cuts[0], cuts[1], cuts[2], cuts[3]
	// Attach the certain equality interval to either neighboring band.
	// This avoids a separate callback while preserving the unit gap.
	if below && a < b {
		b = c
	} else if above && c < d {
		c = b
	}
	if !below {
		a, b = 0, 0
	}
	if !above {
		c, d = n, n
	}
	if a == d {
		plainPairAE(ans, 0, n, left, no, fourth)
		return ans
	}
	if a != 0 && d != n {
		// Two disjoint tails with identical charges can be paid once
		// over the full range. Only the central correction remains.
		plainPairAE(ans, 0, n, left, no, fourth)
		for i := range yes {
			yes[i] -= no[i]
		}
		no = [10]int64{}
	} else {
		plainPairAE(ans, 0, a, left, no, fourth)
		plainPairAE(ans, d, n, left, no, fourth)
	}
	if a < b {
		bandPairAE(ans, a, b, left, right, -sign, yes, no, fourth)
	}
	plainPairAE(ans, b, c, left, yes, fourth)
	if c < d {
		bandPairAE(ans, c, d, left, right, sign, yes, no, fourth)
	}
	return ans
}
