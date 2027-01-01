package region

import (
	"math/big"
	"math/bits"
)

// Signed Euclidean division by a positive denominator.
func divBT(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		q--
		r += d
	}
	return q, r
}

// Replace a floor by an integer affine schedule on [lo,hi) if possible.
// After removing the quotient slope, each step is zero or one. A run of
// identical steps can be certified by checking the remainder at its start.
func affineBT(l Line, lo, hi int64) Line {
	if l.D == 1 {
		return l
	}
	u, a := divBT(l.A, l.D)
	v, b := divBT(l.B, l.D)
	if a == 0 {
		return Line{u, v, 1}
	}
	if hi-lo > l.D {
		return l
	}
	if lo != 0 {
		// a*lo+b < D*(lo+1), so the high word is below D and
		// the quotient is at most lo. Keep the original x origin.
		top, bot := bits.Mul64(uint64(a), uint64(lo))
		bot, carry := bits.Add64(bot, uint64(b), 0)
		q, r := bits.Div64(top+carry, bot, uint64(l.D))
		v += int64(q)
		b = int64(r)
	}
	steps := hi - lo - 1
	if steps <= (l.D-1-b)/a {
		return Line{u, v, 1}
	}
	if steps <= b/(l.D-a) {
		return Line{u + 1, v - lo, 1}
	}
	return l
}

// Call the quartic primitive once on a local interval. For each power
// of y, translate x by lo with successive Pascal additions. The raw
// weights are at most 64*10^6, x degree at most three, hence even
// 8*64*10^6*(lo+1)^3 is below 10^60. |A*lo+B| stays below 10^32.
func localBT(lo, hi int64, l Line, raw [15]int64, fourth Quartic) *big.Int {
	if raw == [15]int64{} {
		return new(big.Int)
	}
	var z [15]big.Int
	var c [15]*big.Int
	for i, w := range raw {
		c[i] = z[i].SetInt64(w)
	}
	var s, tmp, offset big.Int
	offset.SetInt64(l.B)
	if lo != 0 {
		s.SetInt64(lo)
		offset.Add(&offset, tmp.Mul(tmp.SetInt64(l.A), &s))
		for _, r := range [][]int{{0, 1, 3, 6}, {2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
			for k := len(r) - 2; k >= 0; k-- {
				for j := k; j+1 < len(r); j++ {
					a, b := c[r[j]], c[r[j+1]]
					if b.Sign() != 0 {
						a.Add(a, tmp.Mul(b, &s))
					}
				}
			}
		}
	}
	return fourth(hi-lo, l.A, &offset, l.D, c)
}

type totalBT struct {
	sum    big.Int
	fourth Quartic
}

// A uniform decision needs just one cubic total. When y is affine,
// use the sums of 1,x,x²,x³ and repeatedly multiply by y=A*x+B.
func (t *totalBT) payBT(lo, hi int64, l Line, c [10]int64) {
	if lo >= hi || c == [10]int64{} {
		return
	}
	onlyX := c[2]|c[4]|c[5]|c[7]|c[8]|c[9] == 0
	if !onlyX {
		l = affineBT(l, lo, hi)
		if l.D != 1 {
			var raw [15]int64
			copy(raw[:], c[:])
			t.sum.Add(&t.sum, localBT(lo, hi, l, raw, t.fourth))
			return
		}
	}
	var m [4]big.Int
	var p, r, u, v big.Int
	n := hi - lo
	m[0].SetInt64(n)
	if onlyX && c[1]|c[3]|c[6] == 0 {
		t.sum.Add(&t.sum, u.Mul(&m[0], v.SetInt64(c[0])))
		return
	}
	m[1].Mul(&m[0], u.SetInt64(lo+hi-1)).Rsh(&m[1], 1)
	p.Mul(u.SetInt64(lo), v.SetInt64(hi-1))
	r.Mul(&m[0], u.SetInt64(n-1)).Rsh(&r, 1)
	m[2].Mul(&r, u.SetInt64(2*n-1)).Quo(&m[2], u.SetInt64(3))
	m[2].Add(&m[2], u.Mul(&p, &m[0]))
	m[3].Mul(&m[1], p.Add(&p, &r))
	u.SetInt64(l.A)
	v.SetInt64(l.B)
	for j := 0; j <= 3; j++ {
		for i := 0; i <= 3-j; i++ {
			k := i + j
			if w := c[k*(k+1)/2+j]; w != 0 {
				r.SetInt64(w)
				t.sum.Add(&t.sum, r.Mul(&r, &m[i]))
			}
			if !onlyX && k < 3 {
				m[i].Mul(&m[i], &v)
				m[i].Add(&m[i], r.Mul(&m[i+1], &u))
			}
		}
		if onlyX {
			return
		}
	}
}

// G = (right real value - left real value) * unit. When G decreases
// the cuts are expressed in the reversed coordinate lo+hi-1-x.
// This avoids multiplying the gap slope by an endpoint.
type gapBT struct {
	lo, hi            int64
	rev, small        bool
	m, b, d           int64
	slope, base, unit big.Int
}

func (g *gapBT) setBT(lo, hi int64, l, r Line) {
	g.lo, g.hi = lo, hi
	// If all six inputs fit in 30 magnitude bits, even three
	// products and the one-unit strictness adjustment fit in int64.
	if max(l.A, -l.A, l.B, -l.B, l.D, r.A, -r.A, r.B, -r.B, r.D) <= 1<<30 {
		g.small = true
		g.m = r.A*l.D - l.A*r.D
		g.b = r.B*l.D - l.B*r.D
		g.d = l.D * r.D
		g.rev = g.m < 0
		g.m = max(g.m, -g.m)
		return
	}
	var a, b, q big.Int
	a.SetInt64(l.D)
	b.SetInt64(r.D)
	g.unit.Mul(&a, &b)
	g.slope.Mul(q.SetInt64(r.A), &a)
	g.slope.Sub(&g.slope, q.Mul(q.SetInt64(l.A), &b))
	g.base.Mul(q.SetInt64(r.B), &a)
	g.base.Sub(&g.base, q.Mul(q.SetInt64(l.B), &b))
	g.rev = g.slope.Sign() < 0
	g.slope.Abs(&g.slope)
}

// First oriented index with G >= units*unit + step, saturated to the
// interval. For reverse order the last true original index is floor(q/m).
func (g *gapBT) cutBT(units, step int64) int64 {
	var x int64
	if g.small {
		q := g.b - units*g.d - step
		if g.m == 0 {
			if q >= 0 {
				return g.lo
			}
			return g.hi
		}
		x, _ = divBT(q, g.m)
	} else {
		var q, k big.Int
		q.Mul(k.SetInt64(units), &g.unit)
		q.Sub(&g.base, &q).Sub(&q, k.SetInt64(step))
		flat := g.slope.Sign() == 0
		if !flat {
			q.Div(&q, &g.slope)
		}
		if flat || q.BitLen() > 55 {
			if q.Sign() >= 0 {
				return g.lo
			}
			return g.hi
		}
		x = q.Int64()
	}
	if g.rev {
		x -= g.lo + g.hi - 1
	}
	return min(g.hi, max(g.lo, -x))
}

// Here z is y or y-1. Take the discrete primitive F with
// F(x,y)-F(x,y-1) = 12*(match-miss)(x,y). The combined charge is
// match(x,y) + (F(x,z)-F(x,y))/12, requiring only two floor sums.
func (t *totalBT) stripBT(lo, hi int64, l, r Line, match, miss [10]int64) {
	if lo >= hi {
		return
	}
	l, r = affineBT(l, lo, hi), affineBT(r, lo, hi)
	if l.D == 1 || r.D == 1 {
		// One exact real threshold suffices. This path cannot recurse
		// again because at least one line now has unit denominator.
		t.runBT(lo, hi, l, r, false, false, match, miss)
		return
	}
	var z [10]int64
	for j := range z {
		z[j] = match[j] - miss[j]
	}
	upper := [15]int64{
		2: 12*z[0] + 6*z[2] + 2*z[5], 4: 12*z[1] + 6*z[4] + 2*z[8],
		5: 6*(z[2]+z[5]) + 3*z[9], 7: 12*z[3] + 6*z[7],
		8: 6 * (z[4] + z[8]), 9: 4*z[5] + 6*z[9],
		11: 12 * z[6], 12: 6 * z[7], 13: 4 * z[8], 14: 3 * z[9],
	}
	var lower [15]int64
	for j, v := range upper {
		lower[j] = -v
	}
	for j, v := range match {
		lower[j] += 12 * v
	}
	var sum, d big.Int
	sum.Add(localBT(lo, hi, l, lower, t.fourth), localBT(lo, hi, r, upper, t.fourth))
	t.sum.Add(&t.sum, sum.Quo(&sum, d.SetInt64(12)))
}

func (t *totalBT) runBT(lo, hi int64, l, r Line, strict, equal bool, yes, no [10]int64) {
	var g gapBT
	g.setBT(lo, hi, l, r)
	// Map oriented coordinates back to the original x for every charge.
	payBT := func(a, b int64, c [10]int64) {
		if g.rev {
			a, b = lo+hi-b, lo+hi-a
		}
		t.payBT(a, b, l, c)
	}
	stripBT := func(a, b int64, right Line, match, miss [10]int64) {
		if g.rev {
			a, b = lo+hi-b, lo+hi-a
		}
		t.stripBT(a, b, l, right, match, miss)
	}
	// The <= decision varies only where -unit < G < 0. For <, shift
	// the right schedule down by one, moving that strip to 0 < G < unit.
	integer := l.D == 1 || r.D == 1
	var a, b int64
	if integer {
		// Against an integer left use G>=0. Against an integer
		// right use G>-unit. Strict comparison adds one full unit.
		var level, step int64
		if l.D != 1 {
			level, step = -1, 1
		}
		if strict {
			level++
		}
		a = g.cutBT(level, step)
		b = a
		if equal {
			b = g.cutBT(level+1, step)
		}
	} else if strict {
		a, b = g.cutBT(0, 1), g.cutBT(1, 0)
	} else {
		a = g.cutBT(-1, 1)
		if equal {
			b = g.cutBT(1, 0)
		} else {
			b = g.cutBT(0, 0)
		}
	}
	if !equal {
		payBT(lo, a, no)
		payBT(b, hi, yes)
		if strict {
			r.B -= r.D
		}
		stripBT(a, b, r, yes, no)
		return
	}
	if a == b {
		payBT(lo, hi, no)
		return
	}
	if lo < a && b < hi {
		// Cover both exterior pieces by paying the same base once.
		payBT(lo, hi, no)
		for j := range yes {
			yes[j] -= no[j]
		}
		no = [10]int64{}
	} else {
		payBT(lo, a, no)
		payBT(b, hi, no)
	}
	// Coincident real lines can have different denominators.
	if integer || (g.small && g.m == 0 && g.b == 0) || (!g.small && g.slope.Sign() == 0 && g.base.Sign() == 0) {
		payBT(a, b, yes)
		return
	}
	// At nonpositive gaps z is y-1 or y. At positive gaps
	// z-1 is y-1 or y, with the roles of match and miss reversed.
	middle := g.cutBT(0, 1)
	stripBT(a, middle, r, yes, no)
	r.B -= r.D
	stripBT(middle, b, r, no, yes)
}

// Tiny jobs with small ordinates need no big integer products.
// The bound 16*10*10^6*2048^3 on the absolute total fits in int64.
func tinyBT(n int64, l, r Line, strict, equal bool, yes, no [10]int64) *big.Int {
	var sum int64
	for x := int64(0); x < n; x++ {
		y, _ := divBT(l.A*x+l.B, l.D)
		if y < -2048 || y > 2048 {
			return nil
		}
		z, _ := divBT(r.A*x+r.B, r.D)
		c := no
		if y < z && !equal || y == z && !strict {
			c = yes
		}
		sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
	}
	return big.NewInt(sum)
}

func pairedBT(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if relation == ">" || relation == ">=" || relation == "!=" {
		yes, no = no, yes
	}
	strict := relation == "<" || relation == ">="
	equal := relation == "==" || relation == "!="
	if n <= 16 {
		if z := tinyBT(n, left, right, strict, equal, yes, no); z != nil {
			return z
		}
	}
	t := totalBT{fourth: fourth}
	left, right = affineBT(left, 0, n), affineBT(right, 0, n)
	if left == right && strict {
		yes = no
	}
	if left == right || yes == no {
		t.payBT(0, n, left, yes)
	} else {
		t.runBT(0, n, left, right, strict, equal, yes, no)
	}
	return &t.sum
}
