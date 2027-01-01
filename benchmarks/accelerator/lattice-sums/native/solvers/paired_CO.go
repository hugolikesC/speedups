package main

import "math/big"

func divCO(a, d int64) (int64, int64) {
	p, r := a/d, a%d
	if r < 0 {
		p--
		r += d
	}
	return p, r
}

// Write the numerator as d*(p*x+q) + r*x+s, with r,s in [0,d).
// The floor of the residual advances by zero or one each step. Testing
// the last point by division detects constant increments without forming
// a machine-width r*(n-1).
func linearCO(n, a, d, s int64) (int64, bool) {
	if n == 1 {
		return 0, true
	}
	p, r := divCO(a, d)
	if r <= (d-1-s)/(n-1) {
		return p, true
	}
	return p + 1, d-r <= s/(n-1)
}

func reduceCO(n int64, l Line) Line {
	q, s := divCO(l.B, l.D)
	if p, ok := linearCO(n, l.A, l.D, s); ok {
		return Line{p, q, 1}
	}
	// Removing a common factor of A and D also permits rounding B down.
	g, h := l.D, max(l.A, -l.A)
	for h != 0 {
		g, h = h, g%h
	}
	if g > 1 {
		b, _ := divCO(l.B, g)
		return Line{l.A / g, b, l.D / g}
	}
	return l
}

// A prefix of at most four points, or a short strip anywhere in the
// schedule. Evaluate in the original variables with two Horner loops.
func tinyCO(out *big.Int, lo, hi int64, left, right Line, equal bool, yes, no [10]int64) {
	var y, z, x, v, row big.Int
	for i := lo; i < hi; i++ {
		x.SetInt64(i)
		y.Mul(big.NewInt(left.A), &x)
		y.Add(&y, big.NewInt(left.B)).Div(&y, big.NewInt(left.D))
		z.Mul(big.NewInt(right.A), &x)
		z.Add(&z, big.NewInt(right.B)).Div(&z, big.NewInt(right.D))
		c := no
		if cmp := y.Cmp(&z); cmp == 0 || !equal && cmp < 0 {
			c = yes
		}
		v.SetInt64(0)
		for j := 3; j >= 0; j-- {
			row.SetInt64(c[6+j])
			for k := 2; k >= j; k-- {
				row.Mul(&row, &x).Add(&row, big.NewInt(c[k*(k+1)/2+j]))
			}
			v.Mul(&v, &y).Add(&v, &row)
		}
		out.Add(out, &v)
	}
}

// Every coefficient is at most 2*10^6 before taking a primitive.
// F(x,t)-F(x,t-1) = 12*delta(x,t), including at negative t.
func primitiveCO(c [10]int64) [15]int64 {
	return [15]int64{
		0, 0, 12*c[0] + 6*c[2] + 2*c[5],
		0, 12*c[1] + 6*c[4] + 2*c[8], 6*c[2] + 6*c[5] + 3*c[9],
		0, 12*c[3] + 6*c[7], 6*c[4] + 6*c[8], 4*c[5] + 6*c[9],
		0, 12 * c[6], 6 * c[7], 4 * c[8], 3 * c[9],
	}
}

// Translate P(x,t) to P(x+lo,t) independently in each row of equal
// t-degree. The primitive contains no x^4. With lo < 10^15 and unshifted
// coefficients below 10^8 all shifted coefficients have magnitude < 10^55.
func weightsCO(c [15]int64, lo int64) [15]*big.Int {
	var values [15]big.Int
	var w [15]*big.Int
	for i, v := range c {
		w[i] = values[i].SetInt64(v)
	}
	if lo != 0 {
		k := big.NewInt(lo)
		var product big.Int
		for _, row := range [][]int{{0, 1, 3, 6}, {2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
			for i := 0; i+1 < len(row); i++ {
				for j := len(row) - 2; j >= i; j-- {
					to, from := w[row[j]], w[row[j+1]]
					to.Add(to, product.Mul(from, k))
				}
			}
		}
	}
	return w
}

// On an affine span, substitute t=a*x+b in place on private weights.
// Each monomial of positive t-degree feeds two terms one row lower.
// Sum the resulting univariate quartic with its five power sums.
func affineCO(n, a int64, b *big.Int, w [15]*big.Int) *big.Int {
	slope := big.NewInt(a)
	var tmp big.Int
	for j := 4; j > 0; j-- {
		for k := j; k <= 4; k++ {
			i := k*(k+1)/2 + j
			if w[i].Sign() == 0 {
				continue
			}
			w[i-1-k].Add(w[i-1-k], tmp.Mul(w[i], b))
			w[i-1].Add(w[i-1], tmp.Mul(w[i], slope))
		}
	}
	s := big.NewInt(n)
	ans := new(big.Int).Mul(s, w[0])
	s.Mul(s, big.NewInt(n-1)).Rsh(s, 1)
	tmp.Mul(w[6], s).Add(&tmp, w[1])
	ans.Add(ans, tmp.Mul(&tmp, s))
	if w[3].Sign() != 0 || w[10].Sign() != 0 {
		t := new(big.Int).Mul(s, big.NewInt(2*n-1))
		t.Quo(t, big.NewInt(3))
		ans.Add(ans, tmp.Mul(w[3], t))
		if w[10].Sign() != 0 {
			tmp.Mul(s, big.NewInt(6)).Sub(&tmp, big.NewInt(1))
			tmp.Mul(&tmp, t).Quo(&tmp, big.NewInt(5))
			ans.Add(ans, tmp.Mul(&tmp, w[10]))
		}
	}
	return ans
}

func sumCO(lo, hi int64, l Line, c [15]int64, fourth Quartic) *big.Int {
	if c == [15]int64{c[0]} {
		return new(big.Int).Mul(big.NewInt(c[0]), big.NewInt(hi-lo))
	}
	// The shifted intercept has magnitude at most 10^30 + 3*10^15.
	b := new(big.Int).Mul(big.NewInt(l.A), big.NewInt(lo))
	b.Add(b, big.NewInt(l.B))
	n, w := hi-lo, weightsCO(c, lo)
	if l.D == 1 || c == [15]int64{0: c[0], 1: c[1], 3: c[3], 6: c[6]} {
		return affineCO(n, l.A, b, w)
	}
	if n <= l.D {
		var q, rem big.Int
		q.DivMod(b, big.NewInt(l.D), &rem)
		if p, ok := linearCO(n, l.A, l.D, rem.Int64()); ok {
			return affineCO(n, p, &q, w)
		}
	}
	return fourth(n, l.A, b, l.D, w)
}

// Find the first index with gap >= threshold after orienting the gap
// to increase. Bracket the quotient, so its conversion fits in [0,n).
func cutCO(n int64, start, end, slope, threshold *big.Int) int64 {
	if start.Cmp(threshold) >= 0 {
		return 0
	}
	if end.Cmp(threshold) < 0 {
		return n
	}
	var z big.Int
	z.Sub(threshold, start)
	z.Sub(&z, big.NewInt(1))
	return 1 + z.Quo(&z, slope).Int64()
}

// On a negative strip z=y or y-1. Charging 12*yes(y)-F(y)+F(z)
// pays yes at equality and no otherwise, in units of 1/12.
// On a positive strip z=y or y+1, use 12*no(y)+F(y)-F(z-1).
func stripCO(out *big.Int, lo, hi int64, left, right Line, negative bool, yes, no, delta [10]int64, fourth Quartic) {
	if lo == hi {
		return
	}
	if hi-lo <= 4 {
		tinyCO(out, lo, hi, left, right, true, yes, no)
		return
	}
	f := primitiveCO(delta)
	g := f
	var scaled big.Int
	if negative {
		for i, x := range yes {
			g[i] -= 12 * x
		}
		scaled.Sub(sumCO(lo, hi, right, f, fourth), sumCO(lo, hi, left, g, fourth))
	} else {
		for i, x := range no {
			g[i] += 12 * x
		}
		right.B -= right.D
		scaled.Sub(sumCO(lo, hi, left, g, fourth), sumCO(lo, hi, right, f, fourth))
	}
	out.Add(out, scaled.Quo(&scaled, big.NewInt(12)))
}

// Reduction made A and D coprime. For an exceptional residue, solve
// A*x+B = target (mod D) for its first hit. On x=first+D*i the floor
// advances by exactly A. The change in rate is only cubic in i.
func residueCO(out *big.Int, n int64, l Line, target int64, special, base [10]int64) {
	if special == base {
		return
	}
	d := big.NewInt(l.D)
	root := new(big.Int).ModInverse(big.NewInt(l.A), d)
	root.Mul(root, big.NewInt(target-l.B)).Mod(root, d)
	first := root.Int64()
	if first >= n {
		return
	}
	var change [15]int64
	for i := range base {
		change[i] = special[i] - base[i]
	}
	w := weightsCO(change, first)
	step := big.NewInt(1)
	for _, row := range [][]int{{1, 4, 8}, {3, 7}, {6}} {
		step.Mul(step, d)
		for _, j := range row {
			w[j].Mul(w[j], step)
		}
	}
	b := new(big.Int).Mul(root, big.NewInt(l.A))
	b.Add(b, big.NewInt(l.B)).Div(b, d)
	out.Add(out, affineCO(1+(n-1-first)/l.D, l.A, b, w))
}

func pairedCO(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	out := new(big.Int)
	if n == 0 || yes == [10]int64{} && no == [10]int64{} {
		return out
	}
	// Reduce to <= or ==. Decrementing the second floor is exact and
	// leaves |B| <= 2*10^15. The polynomials always refer to the first.
	equal := relation == "==" || relation == "!="
	if relation == ">" || relation == ">=" || relation == "!=" {
		yes, no = no, yes
	}
	if relation == "<" || relation == ">=" {
		right.B -= right.D
	}
	if n <= 4 {
		tinyCO(out, 0, n, left, right, equal, yes, no)
		return out
	}
	left = reduceCO(n, left)
	addCO := func(lo, hi int64, c [10]int64) {
		if lo >= hi || c == [10]int64{} {
			return
		}
		var p [15]int64
		copy(p[:], c[:])
		out.Add(out, sumCO(lo, hi, left, p, fourth))
	}
	if yes == no {
		addCO(0, n, yes)
		return out
	}
	right = reduceCO(n, right)
	if left.A == right.A && left.D == right.D {
		gap := right.B - left.B
		dist := max(gap, -gap)
		if gap == 0 || !equal && gap > 0 {
			addCO(0, n, yes)
			return out
		}
		if dist >= left.D {
			addCO(0, n, no)
			return out
		}
		// A gap of one misses equality once per period. A gap of
		// D-1 hits it once. Either way, charge the common rate first.
		if dist == 1 || dist == left.D-1 {
			if dist == 1 {
				yes, no = no, yes
			}
			target := int64(0)
			if (gap > 0) == (dist == 1) {
				target = left.D - 1
			}
			if left.D == 2 {
				// The other outcome is itself one progression.
				residueCO(out, n, left, 1-target, no, [10]int64{})
				no = [10]int64{}
			} else {
				addCO(0, n, no)
			}
			residueCO(out, n, left, target, yes, no)
			return out
		}
	}

	// G = (V-U)*width with U,V the two unfloored lines. When the
	// left side is integral, <= means G>=0 and == means 0<=G<width.
	// For integral V, use the last numerator in V's floor cell instead.
	d, r := big.NewInt(left.D), big.NewInt(right.D)
	var width, start, end, slope, tmp big.Int
	width.Mul(d, r)
	slope.Mul(big.NewInt(right.A), d)
	slope.Sub(&slope, tmp.Mul(big.NewInt(left.A), r))
	start.Mul(big.NewInt(right.B), d)
	start.Sub(&start, tmp.Mul(big.NewInt(left.B), r))
	exact := left.D == 1 || right.D == 1
	if right.D == 1 {
		start.Add(&start, big.NewInt(left.D-1))
	}
	end.Add(&start, tmp.Mul(&slope, big.NewInt(n-1)))

	// Work in increasing order of G for the cuts, then map back to
	// ordinary x. No sum needs a negative step or a reversed polynomial.
	// G <= -width forces y > z, G >= 0 implies y <= z, and G >= width
	// forces y < z. Only the open unit strips can mix outcomes.
	low, high := &start, &end
	reverse := slope.Sign() < 0
	if reverse {
		low, high = high, low
		slope.Neg(&slope)
	}
	mid := cutCO(n, low, high, &slope, new(big.Int))
	lo, hi := mid, mid
	if !exact {
		lo = cutCO(n, low, high, &slope, tmp.Sub(big.NewInt(1), &width))
	}
	if equal {
		hi = cutCO(n, low, high, &slope, &width)
	}
	if reverse {
		lo, mid, hi = n-hi, n-mid, n-lo
	}

	var delta [10]int64
	for i := range delta {
		delta[i] = yes[i] - no[i]
	}
	if equal {
		// Both outside pieces reject equality. Pay that rate once
		// over the entire domain and apply only the difference inside.
		if lo != 0 || hi != n {
			addCO(0, n, no)
			yes, no = delta, [10]int64{}
		}
	} else if reverse {
		addCO(0, lo, yes)
		addCO(hi, n, no)
	} else {
		addCO(0, lo, no)
		addCO(hi, n, yes)
	}
	if lo == hi {
		return out
	}
	if exact {
		addCO(lo, hi, yes)
		return out
	}
	stripCO(out, lo, mid, left, right, !reverse, yes, no, delta, fourth)
	stripCO(out, mid, hi, left, right, reverse, yes, no, delta, fourth)
	return out
}
