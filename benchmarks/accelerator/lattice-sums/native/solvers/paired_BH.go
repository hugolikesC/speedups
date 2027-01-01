package main

import "math/big"

// A charge after taking a discrete primitive can have degree four,
// but its degree in x alone is still at most three.
type chargeBH [15]int64

func quotientBH(a, d int64) int64 {
	q := a / d
	if a%d < 0 {
		q--
	}
	return q
}

// Substitute an exact affine schedule on [l,r) whenever the residual
// from the nearest integer slope stays in one floor cell. The span
// guard ensures the last-cell test uses values of magnitude below 2*d.
func flattenBH(l, r int64, line Line) Line {
	a, b, d := line.A, line.B, line.D
	if d == 1 {
		return line
	}
	u := quotientBH(a+d/2, d)
	z := a - u*d
	if z != 0 && r-l-1 > (d-1)/max(z, -z) {
		return line
	}
	var v, phase int64
	if l == 0 || z == 0 {
		v = quotientBH(b, d)
		phase = b - v*d
	} else {
		var t, k, rem big.Int
		t.SetInt64(z).Mul(&t, k.SetInt64(l)).Add(&t, k.SetInt64(b))
		t.DivMod(&t, k.SetInt64(d), &rem)
		// |z|<=d/2, |b|<=2*10^15, so |v|<=2.5*10^15+1.
		v, phase = t.Int64(), rem.Int64()
	}
	if last := phase + z*(r-l-1); last >= 0 && last < d {
		return Line{u, v, 1}
	}
	return line
}

// Discard a common factor of slope and divisor, flooring the intercept
// first. The discarded fraction cannot carry an integer numerator into
// the next quotient. This also tightens both comparisons near a tie.
func canonicalBH(n int64, line Line) Line {
	line = flattenBH(0, n, line)
	if line.D > 1 {
		g := line.D
		for t := max(line.A, -line.A) % g; t != 0; {
			g, t = t, g%t
		}
		if g > 1 {
			return Line{line.A / g, quotientBH(line.B, g), line.D / g}
		}
	}
	return line
}

// Denominators d,r give unrounded gap G/(d*r) = right-left.
// A nonnegative floor gap requires G >= r-d*r. A negative one
// requires G <= -d. The two positive-side cutoffs follow by symmetry.
// This uses the full discrete resolution of the fractions. When one
// line is integral, both uncertainty bands have zero width.
//
// Return x boundaries in order of increasing gap, possibly right to
// left. The four inner cuts separate the possible floor gaps into
// negative, {-1,0}, zero, {0,1}, and positive, respectively.
func cutsBH(n int64, left, right Line, equal bool) (cuts [6]int64) {
	d, r := left.D, right.D
	count := 2
	if equal {
		count = 4
	}
	cuts[5] = n
	// A shared denominator cancels. Otherwise this path bounds
	// |offset|+|threshold| below 6*10^18 even after flattening.
	if d == r || max(d, r) <= 1024 {
		m, k, unit := d, r, int64(0)
		if d == r {
			m, k, unit = 1, 1, d
		} else {
			unit = d * r
		}
		slope := right.A*m - left.A*k
		offset := right.B*m - left.B*k
		if slope < 0 {
			cuts[0], cuts[5] = n, 0
		}
		step := max(slope, -slope)
		thresholds := [4]int64{k - unit, 1 - m, k, unit - m + 1}
		for i, t := range thresholds[:count] {
			distance := t - offset
			if slope < 0 {
				distance = 1 - distance
			}
			if distance > 0 {
				cuts[i+1] = n
				if step != 0 {
					cuts[i+1] = min(n, 1+(distance-1)/step)
				}
			}
		}
		return
	}
	// For large cross-products compute only the cuts, never slope*n.
	var slope, offset, unit, tmp, one, bigD, bigR big.Int
	bigD.SetInt64(d)
	bigR.SetInt64(r)
	one.SetInt64(1)
	unit.Mul(&bigD, &bigR)
	slope.SetInt64(right.A).Mul(&slope, &bigD)
	slope.Sub(&slope, tmp.SetInt64(left.A).Mul(&tmp, &bigR))
	offset.SetInt64(right.B).Mul(&offset, &bigD)
	offset.Sub(&offset, tmp.SetInt64(left.B).Mul(&tmp, &bigR))
	rev := slope.Sign() < 0
	if rev {
		cuts[0], cuts[5] = n, 0
		slope.Neg(&slope)
	}
	var thresholds [4]big.Int
	thresholds[0].Sub(&bigR, &unit)
	thresholds[1].Sub(&one, &bigD)
	if equal {
		thresholds[2].Set(&bigR)
		thresholds[3].Sub(&unit, &bigD).Add(&thresholds[3], &one)
	}
	for i := 0; i < count; i++ {
		tmp.Sub(&thresholds[i], &offset)
		if rev {
			tmp.Sub(&one, &tmp)
		}
		if tmp.Sign() > 0 {
			cuts[i+1] = n
			if slope.Sign() != 0 {
				tmp.Sub(&tmp, &one).Quo(&tmp, &slope)
				if tmp.IsInt64() && tmp.Int64() < n-1 {
					cuts[i+1] = tmp.Int64() + 1
				}
			}
		}
	}
	return
}

// Direct Horner evaluation on a fixed short prefix. Even after a
// strict comparison shift both numerators have magnitude <= 9*10^15.
func briefBH(n int64, left, right Line, equal bool, yes, no [10]int64) *big.Int {
	out := new(big.Int)
	var value, k, level big.Int
	var small int64
	for x := int64(0); x < n; x++ {
		y := quotientBH(left.A*x+left.B, left.D)
		z := quotientBH(right.A*x+right.B, right.D)
		w := no
		if y == z || !equal && y < z {
			w = yes
		}
		a := w[0] + x*(w[1]+x*(w[3]+x*w[6]))
		b := w[2] + x*(w[4]+x*w[7])
		c := w[5] + x*w[8]
		if y >= -4096 && y <= 4096 {
			// At most 8*10 terms, each bounded by 10^6 * 4096^3.
			small += a + y*(b+y*(c+y*w[9]))
			continue
		}
		level.SetInt64(y)
		value.SetInt64(w[9])
		for _, v := range [...]int64{c, b, a} {
			value.Mul(&value, &level).Add(&value, k.SetInt64(v))
		}
		out.Add(out, &value)
	}
	return out.Add(out, k.SetInt64(small))
}

// Pure x charges need no floor work. Use differences of the cubic
// power sums with triangular numbers at the endpoints.
func plainXBH(l, r int64, w chargeBH) *big.Int {
	total := new(big.Int)
	var a, b, d, k, t big.Int
	total.SetInt64(w[0]).Mul(total, k.SetInt64(r-l))
	if w[1] == 0 && w[3] == 0 && w[6] == 0 {
		return total
	}
	a.SetInt64(l).Mul(&a, k.SetInt64(l-1)).Rsh(&a, 1)
	b.SetInt64(r).Mul(&b, k.SetInt64(r-1)).Rsh(&b, 1)
	d.Sub(&b, &a)
	if w[1] != 0 {
		total.Add(total, t.Mul(&d, k.SetInt64(w[1])))
	}
	if w[6] != 0 {
		t.Add(&b, &a).Mul(&t, &d).Mul(&t, k.SetInt64(w[6]))
		total.Add(total, &t)
	}
	if w[3] != 0 {
		a.Mul(&a, k.SetInt64(2*l-1))
		b.Mul(&b, k.SetInt64(2*r-1))
		t.Sub(&b, &a).Quo(&t, k.SetInt64(3)).Mul(&t, k.SetInt64(w[3]))
		total.Add(total, &t)
	}
	return total
}

// Translate x by l independently in each coefficient of t^j using
// synthetic division. Each unshifted coefficient is below 6*10^7 in
// magnitude, and at most three shifts keep it below 10^54.
func intervalBH(l, r int64, line Line, w chargeBH, fourth Quartic) *big.Int {
	if l > r {
		l, r = r, l
	}
	if l == r || w == [15]int64{} {
		return new(big.Int)
	}
	if line.A == 0 && line.D == 1 && line.B >= -256 && line.B <= 256 {
		// Even 5*6*10^7*256^4 fits int64. Fold a constant level.
		y := line.B
		p := chargeBH{
			0: w[0] + y*(w[2]+y*(w[5]+y*(w[9]+y*w[14]))),
			1: w[1] + y*(w[4]+y*(w[8]+y*w[13])),
			3: w[3] + y*(w[7]+y*w[12]), 6: w[6] + y*w[11],
		}
		return plainXBH(l, r, p)
	}
	if w == (chargeBH{0: w[0], 1: w[1], 3: w[3], 6: w[6]}) {
		return plainXBH(l, r, w)
	}
	var terms [15]big.Int
	var c [15]*big.Int
	for i, v := range w {
		c[i] = terms[i].SetInt64(v)
	}
	b := big.NewInt(line.B)
	if l != 0 {
		var origin, tmp big.Int
		origin.SetInt64(l)
		b.Add(b, tmp.SetInt64(line.A).Mul(&tmp, &origin))
		for i, row := range [4][4]int{{0, 1, 3, 6}, {2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
			degree := min(3, 4-i)
			for start := degree - 1; start >= 0; start-- {
				for j := start; j < degree; j++ {
					c[row[j]].Add(c[row[j]], tmp.Mul(&origin, c[row[j+1]]))
				}
			}
		}
	}
	return fourth(r-l, line.A, b, line.D, c)
}

// On a band, right's level z is y or y-1. For a primitive F with
// F(y)-F(y-1) = scale*(same(y)-other(y)), the two separate sums
// scale*same(y)-F(y) and F(z) give exactly the requested selection.
// If the difference depends only on x, F is just that difference
// times the level. Otherwise 12 clears all cubic sum denominators.
func bandBH(l, r, n int64, left, right Line, same, other chargeBH, fourth Quartic) *big.Int {
	if l > r {
		l, r = r, l
	}
	x, y := left, right
	if l != 0 || r != n {
		x, y = flattenBH(l, r, left), flattenBH(l, r, right)
	}
	if x.D == 1 || y.D == 1 {
		// Equal levels now reduce to a single linear inequality.
		cuts := cutsBH(r, x, y, false)
		cut := max(l, cuts[2])
		if cuts[0] > cuts[5] {
			same, other = other, same
		}
		out := intervalBH(l, cut, x, other, fourth)
		return out.Add(out, intervalBH(cut, r, x, same, fourth))
	}
	var v [10]int64
	for i := range v {
		v[i] = same[i] - other[i]
	}
	scale := int64(1)
	f := chargeBH{2: v[0], 4: v[1], 7: v[3], 11: v[6]}
	if v[2] != 0 || v[4] != 0 || v[5] != 0 || v[7] != 0 || v[8] != 0 || v[9] != 0 {
		scale = 12
		f = chargeBH{
			2: 12*v[0] + 6*v[2] + 2*v[5], 4: 12*v[1] + 6*v[4] + 2*v[8],
			5: 6*v[2] + 6*v[5] + 3*v[9], 7: 12*v[3] + 6*v[7],
			8: 6*v[4] + 6*v[8], 9: 4*v[5] + 6*v[9],
			11: 12 * v[6], 12: 6 * v[7], 13: 4 * v[8], 14: 3 * v[9],
		}
	}
	for i := range same {
		same[i] = scale*same[i] - f[i]
	}
	out := intervalBH(l, r, left, same, fourth)
	out.Add(out, intervalBH(l, r, right, f, fourth))
	if scale != 1 {
		out.Quo(out, big.NewInt(scale))
	}
	return out
}

func pairedBH(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// Reduce to <= or == without changing the schedule used for costs.
	if relation == ">" || relation == ">=" || relation == "!=" {
		yes, no = no, yes
	}
	equal := relation == "==" || relation == "!="
	if relation == "<" || relation == ">=" {
		right.B -= right.D
	}
	if n <= 8 {
		return briefBH(n, left, right, equal, yes, no)
	}
	var hit, miss chargeBH
	copy(hit[:], yes[:])
	copy(miss[:], no[:])
	left = canonicalBH(n, left)
	if yes == no {
		return intervalBH(0, n, left, hit, fourth)
	}
	right = canonicalBH(n, right)
	if left == right {
		return intervalBH(0, n, left, hit, fourth)
	}
	cuts := cutsBH(n, left, right, equal)
	first, low, mid, upper, high, last := cuts[0], cuts[1], cuts[2], cuts[3], cuts[4], cuts[5]
	// A large slope may skip the entire equality region in one step.
	if low == last || equal && low == high {
		return intervalBH(0, n, left, miss, fourth)
	}
	if mid == first && (!equal || upper == last) {
		return intervalBH(0, n, left, hit, fourth)
	}
	total := new(big.Int)
	if first != low {
		total.Add(total, intervalBH(first, low, left, miss, fourth))
	}
	if equal {
		if high != last {
			total.Add(total, intervalBH(high, last, left, miss, fourth))
		}
		// Absorb an equality plateau into a neighboring band, without
		// another callback. The upper band uses level z-1 and swaps
		// the charges, so it too has the form expected by bandBH.
		if low != mid {
			mid = upper
		} else if upper == high {
			total.Add(total, intervalBH(mid, upper, left, hit, fourth))
			return total
		}
		if upper != high {
			rightMinus := right
			rightMinus.B -= right.D
			total.Add(total, bandBH(mid, high, n, left, rightMinus, miss, hit, fourth))
		}
	} else if mid != last {
		total.Add(total, intervalBH(mid, last, left, hit, fourth))
	}
	if low != mid {
		total.Add(total, bandBH(low, mid, n, left, right, hit, miss, fourth))
	}
	return total
}
