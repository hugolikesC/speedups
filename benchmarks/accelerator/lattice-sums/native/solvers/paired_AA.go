package main

import "math/big"

// Positive d. All arguments here are bounded input words or their
// differences, so correcting a negative remainder cannot underflow.
func floorAA(a, d int64) int64 {
	q := a / d
	if a%d < 0 {
		q--
	}
	return q
}

// Remove common slope factors even when the intercept is not divisible.
// On a short job the residual floor may also be identically 0 or x.
// Test the last column by division to avoid a potentially wide product.
func reduceAA(l Line, n int64) Line {
	g, h := l.A, l.D
	if g < 0 {
		g = -g
	}
	for h != 0 {
		g, h = h, g%h
	}
	if g > 1 {
		l.A, l.B, l.D = l.A/g, floorAA(l.B, g), l.D/g
	}
	if l.D >= n {
		u, v := floorAA(l.A, l.D), floorAA(l.B, l.D)
		a, b := l.A-u*l.D, l.B-v*l.D
		if a <= (l.D-1-b)/(n-1) {
			return Line{u, v, 1}
		}
		if l.D-a <= b/(n-1) {
			return Line{u + 1, v, 1}
		}
	}
	return l
}

func deltaAA(p, q [10]int64) [10]int64 {
	for i := range p {
		p[i] -= q[i]
	}
	return p
}

// A shifted intercept can exceed one machine word, but stays below 10^31.
func offsetAA(l Line, first int64) *big.Int {
	z := new(big.Int).Mul(big.NewInt(l.A), big.NewInt(first))
	return z.Add(z, big.NewInt(l.B))
}

// Substitute x=first+step*j. All input coefficients are below 10^8,
// the x degree is at most three, and first and step are at most 10^15.
// Thus even the shifted coefficients are below 10^55. No pointer
// returned here is written again after it reaches the callback.
func weightsAA(c [15]int64, first, step int64) (w [15]*big.Int) {
	var store [15]big.Int
	for i, v := range c {
		w[i] = store[i].SetInt64(v)
	}
	if first == 0 && step == 1 {
		return
	}
	var p big.Int
	x, m := big.NewInt(first), big.NewInt(step)
	// Rows contain coefficients of increasing powers of x at fixed t.
	for _, row := range [][]int{{0, 1, 3, 6}, {2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
		for low := len(row) - 2; low >= 0; low-- {
			for j := low; j < len(row)-1; j++ {
				a, b := w[row[j]], w[row[j+1]]
				if b.Sign() != 0 {
					a.Add(a, p.Mul(x, b))
				}
			}
		}
		if step != 1 {
			for j := 1; j < len(row); j++ {
				for k := 0; k < j; k++ {
					v := w[row[j]]
					v.Mul(v, m)
				}
			}
		}
	}
	return
}

func plainAA(first, n int64, l Line, c [10]int64, fourth Quartic) *big.Int {
	if n == 0 || c == [10]int64{} {
		return new(big.Int)
	}
	if c == [10]int64{c[0]} {
		return new(big.Int).Mul(big.NewInt(n), big.NewInt(c[0]))
	}
	var w [15]int64
	copy(w[:], c[:])
	return fourth(n, l.A, offsetAA(l, first), l.D, weightsAA(w, first, 1))
}

// Direct evaluation for tiny jobs or isolated ambiguous positions.
func tinyAA(first, n int64, l, r Line, equal bool, yes, no [10]int64) *big.Int {
	// In the first eight positions both numerators fit within 9*10^15.
	// With |y|<=2048 even an accumulated premium fits int64 since
	// 8*10*2,000,000*2048^3 < 2^61.
	if first+n <= 8 {
		var sum int64
		for x := first; x < first+n; x++ {
			y := floorAA(l.A*x+l.B, l.D)
			if y < -2048 || y > 2048 {
				break
			}
			z := floorAA(r.A*x+r.B, r.D)
			c := no
			if y == z || !equal && y < z {
				c = yes
			}
			sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			if x+1 == first+n {
				return big.NewInt(sum)
			}
		}
	}
	ans := new(big.Int)
	x, y, z := big.NewInt(first), offsetAA(l, first), offsetAA(r, first)
	var a, b, t, row, value big.Int
	for j := int64(0); j < n; j++ {
		a.Div(y, big.NewInt(l.D))
		b.Div(z, big.NewInt(r.D))
		cmp := a.Cmp(&b)
		c := no
		if cmp == 0 || (!equal && cmp < 0) {
			c = yes
		}
		value.SetInt64(0)
		for i := 3; i >= 0; i-- {
			row.SetInt64(0)
			for k := 3 - i; k >= 0; k-- {
				row.Mul(&row, &a)
				row.Add(&row, t.SetInt64(c[(i+k)*(i+k+1)/2+k]))
			}
			value.Mul(&value, x)
			value.Add(&value, &row)
		}
		ans.Add(ans, &value)
		x.Add(x, t.SetInt64(1))
		y.Add(y, t.SetInt64(l.A))
		z.Add(z, t.SetInt64(r.A))
	}
	return ans
}

// On this interval z equals y or y-1. Let F(t)-F(t-1) be twelve times
// (yes-no)(x,t), valid also for negative t. Then F(z)-F(y)+12*yes(x,y)
// selects the right charge. One shifted call per line suffices.
func bandAA(first, n int64, l, r Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n <= 2 {
		return tinyAA(first, n, l, r, false, yes, no)
	}
	c := deltaAA(yes, no)
	f := [15]int64{
		2: 12*c[0] + 6*c[2] + 2*c[5], 4: 12*c[1] + 6*c[4] + 2*c[8],
		5: 6*c[2] + 6*c[5] + 3*c[9], 7: 12*c[3] + 6*c[7],
		8: 6*c[4] + 6*c[8], 9: 4*c[5] + 6*c[9],
		11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9],
	}
	w := weightsAA(f, first, 1)
	ans := fourth(n, r.A, offsetAA(r, first), r.D, w)
	if no == [10]int64{} {
		// F(y)-12*yes(x,y) = F(y-1) in this case.
		l.B -= l.D
	} else if yes != [10]int64{} {
		for k, v := range yes {
			f[k] -= 12 * v
		}
		w = weightsAA(f, first, 1)
	}
	other := fourth(n, l.A, offsetAA(l, first), l.D, w)
	return ans.Sub(ans, other).Quo(ans, big.NewInt(12))
}

// For parallel reduced lines, the only uncertain case is a gap of
// 1..d-1 numerator units. A tie occurs precisely on residues >= gap.
func parallelAA(n int64, l, r Line, equal bool, yes, no [10]int64, fourth Quartic) *big.Int {
	if equal && r.B > l.B {
		yes, no = no, yes
		r.B -= r.D
	}
	gap, d := l.B-r.B, l.D
	if gap <= 0 {
		return plainAA(0, n, l, yes, fourth)
	}
	if gap >= d {
		return plainAA(0, n, l, no, fourth)
	}
	diff := deltaAA(yes, no)
	if n%d == 0 && diff == [10]int64{diff[0]} {
		// Coprimality gives every residue once per full period.
		count := n / d * (d - gap)
		ans := plainAA(0, n, l, no, fourth)
		return ans.Add(ans, new(big.Int).Mul(big.NewInt(count), big.NewInt(diff[0])))
	}
	if gap == 1 || gap == d-1 {
		// One exceptional residue. Substitute x=x0+d*j, y=y0+a*j
		// just there. All other positions use a single background sum.
		if gap == 1 {
			gap, yes, no = 0, no, yes
		}
		ans := plainAA(0, n, l, no, fourth)
		mod := big.NewInt(d)
		inv := new(big.Int).ModInverse(big.NewInt(l.A), mod)
		inv.Mul(inv, big.NewInt(gap-l.B))
		x0 := inv.Mod(inv, mod).Int64()
		if x0 >= n {
			return ans
		}
		count := 1 + (n-1-x0)/d
		diff = deltaAA(yes, no)
		if diff == [10]int64{diff[0]} {
			return ans.Add(ans, new(big.Int).Mul(big.NewInt(count), big.NewInt(diff[0])))
		}
		y0 := offsetAA(l, x0)
		y0.Div(y0, mod)
		var c [15]int64
		copy(c[:], diff[:])
		return ans.Add(ans, fourth(count, l.A, y0, 1, weightsAA(c, x0, d)))
	}
	return bandAA(0, n, l, r, yes, no, fourth)
}

// Return cut positions in increasing gap order, without reordering
// any actual schedule. Each cut counts gaps strictly below its target.
func cutsAA(n int64, l, r Line, equal bool) (lo, mid, upper, hi int64, reverse bool) {
	// For factors of magnitude <=2^30, |base| and |slope| are at
	// most 2^61, with thresholds bounded by 2^60. A falling line
	// uses the complementary prefix to avoid multiplying by n.
	if min(l.A, l.B, r.A, r.B) >= -1<<30 && max(l.A, l.B, r.A, r.B, l.D, r.D) <= 1<<30 {
		slope := r.A*l.D - l.A*r.D
		base := r.B*l.D - l.B*r.D
		reverse = slope < 0
		smallCutAA := func(target int64) int64 {
			if reverse {
				return n - min(n, max(int64(0), 1+floorAA(base-target, -slope)))
			}
			return min(n, max(int64(0), -floorAA(base-target, slope)))
		}
		lo, mid = smallCutAA(r.D*(1-l.D)), smallCutAA(1-l.D)
		if equal {
			upper, hi = smallCutAA(r.D), smallCutAA(l.D*(r.D-1)+1)
		}
		return
	}

	// Write d=l.D, e=r.D and G=d*e*(right-left) before rounding.
	// If their numerator remainders are u,v, then
	// G = d*e*(z-y) + d*v - e*u. Thus y<=z must be false below
	// e*(1-d), true above -d and uncertain only between those cuts.
	d, e := big.NewInt(l.D), big.NewInt(r.D)
	var slope, base, tmp big.Int
	slope.Mul(d, big.NewInt(r.A))
	slope.Sub(&slope, tmp.Mul(e, big.NewInt(l.A)))
	base.Mul(d, big.NewInt(r.B))
	base.Sub(&base, tmp.Mul(e, big.NewInt(l.B)))
	reverse = slope.Sign() < 0
	if reverse {
		base.Add(&base, tmp.Mul(&slope, big.NewInt(n-1)))
		slope.Neg(&slope)
	}
	// Count positions with G below a threshold, in increasing gap order.
	// The slope is now strictly positive because the lines are reduced.
	cutAA := func(target *big.Int) int64 {
		var q big.Int
		q.Sub(target, &base)
		if q.Sign() <= 0 {
			return 0
		}
		q.Sub(&q, big.NewInt(1)).Quo(&q, &slope)
		if !q.IsInt64() || q.Int64() >= n-1 {
			return n
		}
		return q.Int64() + 1
	}
	lo = cutAA(tmp.Mul(e, big.NewInt(1-l.D)))
	mid = cutAA(big.NewInt(1 - l.D))
	if equal {
		upper = cutAA(e)
		tmp.Mul(d, big.NewInt(r.D-1))
		hi = cutAA(tmp.Add(&tmp, big.NewInt(1)))
	}
	return
}

func pairedAA(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if relation == ">" || relation == ">=" || relation == "!=" {
		yes, no = no, yes
	}
	if relation == "<" || relation == ">=" {
		right.B -= right.D
	}
	equal := relation == "==" || relation == "!="
	if n <= 8 {
		return tinyAA(0, n, left, right, equal, yes, no)
	}
	if yes == no {
		return plainAA(0, n, left, yes, fourth)
	}
	l, r := reduceAA(left, n), reduceAA(right, n)
	if l.A == r.A && l.D == r.D {
		return parallelAA(n, l, r, equal, yes, no, fourth)
	}

	lo, mid, upper, hi, reverse := cutsAA(n, l, r, equal)
	firstAA := func(a, b int64) int64 {
		if reverse {
			return n - b
		}
		return a
	}
	if !equal {
		if lo == n {
			return plainAA(0, n, l, no, fourth)
		}
		if mid == 0 {
			return plainAA(0, n, l, yes, fourth)
		}
		ans := plainAA(firstAA(0, lo), lo, l, no, fourth)
		if mid > lo {
			ans.Add(ans, bandAA(firstAA(lo, mid), mid-lo, l, r, yes, no, fourth))
		}
		if mid < n {
			ans.Add(ans, plainAA(firstAA(mid, n), n-mid, l, yes, fourth))
		}
		return ans
	}

	// Ties are impossible above d*(e-1). Between -d and e (strict)
	// they are guaranteed. Attach that central part to the larger
	// uncertain interval, leaving small intervals cheap to evaluate.
	if lo == hi {
		return plainAA(0, n, l, no, fourth)
	}
	ans := new(big.Int)
	if lo > 0 || hi < n {
		ans = plainAA(0, n, l, no, fourth)
		yes, no = deltaAA(yes, no), [10]int64{}
	}
	if lo == mid && upper == hi {
		return ans.Add(ans, plainAA(firstAA(lo, hi), hi-lo, l, yes, fourth))
	}
	if mid-lo >= hi-upper {
		mid = upper
	}
	if mid > lo {
		ans.Add(ans, bandAA(firstAA(lo, mid), mid-lo, l, r, yes, no, fourth))
	}
	if hi > mid {
		// Here z=y or y+1, so compare to z-1 with swapped charges.
		r.B -= r.D
		ans.Add(ans, bandAA(firstAA(mid, hi), hi-mid, l, r, no, yes, fourth))
	}
	return ans
}
