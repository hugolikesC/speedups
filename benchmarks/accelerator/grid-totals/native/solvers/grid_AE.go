package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// On integer columns [lo,hi], the upper bounds on y and on -y are
// both minima of (a*x+b)/d, d positive. Keep each boundary independent
// so a bend in one never splits a quartic sum on the other.
type spanAE struct{ lo, hi int64 }
type edgeAE struct {
	start, a, d int64
	b           *big.Int
}

// Intersect the span with m*x+b >= 0. Here |m| < 2^63. Writing
// ceil(-b/m) as 1+(-(b+1))/m also works at the minimum int64.
func (s *spanAE) smallAE(m, b int64) bool {
	if b < 0 {
		if m <= 0 {
			return false
		}
		k := -(b + 1) / m
		if k >= s.hi {
			return false
		}
		s.lo = max(s.lo, k+1)
	} else if m < 0 {
		s.hi = min(s.hi, b/(-m))
	}
	return s.lo <= s.hi
}

func (s *spanAE) clipAE(m, b *big.Int) bool {
	if m.BitLen() <= 63 && b.IsInt64() {
		return s.smallAE(m.Int64(), b.Int64())
	}
	var q, den big.Int
	if b.Sign() < 0 {
		if m.Sign() <= 0 {
			return false
		}
		q.Div(b, m)
		if !q.IsInt64() || q.Int64() < -s.hi {
			return false
		}
		s.lo = max(s.lo, -q.Int64())
	} else if m.Sign() < 0 {
		q.Div(b, den.Neg(m))
		if q.IsInt64() {
			s.hi = min(s.hi, q.Int64())
		}
	}
	return s.lo <= s.hi
}

// Cross products of two slopes fit signed 128 bits. Correct the high
// word for a signed first operand and a positive second operand.
func slopeAE(e, f edgeAE) int {
	h, l := bits.Mul64(uint64(e.a), uint64(f.d))
	k, r := bits.Mul64(uint64(f.a), uint64(e.d))
	if e.a < 0 {
		h -= uint64(f.d)
	}
	if f.a < 0 {
		k -= uint64(e.d)
	}
	if int64(h) > int64(k) || h == k && l > r {
		return -1
	}
	if h == k && l == r {
		return 0
	}
	return 1
}

// Temporary integers for cross products above the small-input bound.
type scratchAE struct{ m, b, u, v, t big.Int }

// Impose e + sign*f >= 0. With all factors below 2^30 in magnitude
// each sum of two products has magnitude below 2^61.
func (z *scratchAE) pairAE(s *spanAE, e, f edgeAE, sign int64) bool {
	const limAE = 1 << 30
	if -limAE < e.a && e.a < limAE && -limAE < f.a && f.a < limAE &&
		e.d < limAE && f.d < limAE && e.b.BitLen() <= 30 && f.b.BitLen() <= 30 {
		return s.smallAE(e.a*f.d+sign*f.a*e.d, e.b.Int64()*f.d+sign*f.b.Int64()*e.d)
	}
	z.m.Mul(z.u.SetInt64(e.a), z.v.SetInt64(f.d))
	z.b.Mul(e.b, &z.v)
	z.m.Add(&z.m, z.t.Mul(z.u.SetInt64(f.a), z.v.SetInt64(sign*e.d)))
	z.b.Add(&z.b, z.t.Mul(f.b, &z.v))
	return s.clipAE(&z.m, &z.b)
}

// Descending slopes make the part where the next line wins a suffix.
// Drop a previous line if the new one wins from its very first column.
func (z *scratchAE) hullAE(lines []edgeAE, box spanAE) []edgeAE {
	slices.SortFunc(lines, slopeAE)
	hull := lines[:0]
next:
	for _, line := range lines {
		line.start = box.lo
		for len(hull) > 0 {
			prev := hull[len(hull)-1]
			won := box
			if !z.pairAE(&won, prev, line, -1) {
				continue next
			}
			if won.lo > prev.start {
				line.start = won.lo
				break
			}
			hull = hull[:len(hull)-1]
		}
		hull = append(hull, line)
	}
	return hull
}

// The sum of two minima is concave. At a failing endpoint the active
// pair gives a necessary bound on all columns. Jump to that bound and
// advance at least one chain if another pair still fails.
func (z *scratchAE) trimAE(s *spanAE, up, down []edgeAE) bool {
	i, j := 0, 0
	for {
		for i+1 < len(up) && up[i+1].start <= s.lo {
			i++
		}
		for j+1 < len(down) && down[j+1].start <= s.lo {
			j++
		}
		left := s.lo
		if !z.pairAE(s, up[i], down[j], 1) {
			return false
		}
		if s.lo == left {
			break
		}
	}
	i, j = len(up)-1, len(down)-1
	for {
		for up[i].start > s.hi {
			i--
		}
		for down[j].start > s.hi {
			j--
		}
		right := s.hi
		if !z.pairAE(s, up[i], down[j], 1) {
			return false
		}
		if s.hi == right {
			return true
		}
	}
}

// Translate x by start via successive additions in each fixed power
// of t. Copy only changed coefficients. The largest possible magnitude
// is below 10^54, even for a translation by 10^15.
func shiftAE(base [15]*big.Int, start int64) [15]*big.Int {
	if start == 0 {
		return base
	}
	c := base
	f := big.NewInt(start)
	var temp big.Int
	for j := 1; j <= 3; j++ {
		for k := 3; k >= j; k-- {
			for m := k; m <= 3; m++ {
				i := m*(m+1)/2 + j
				if c[i+m+1].Sign() == 0 {
					continue
				}
				if c[i] == base[i] {
					c[i] = new(big.Int).Set(base[i])
				}
				c[i].Add(c[i], temp.Mul(f, c[i+m+1]))
			}
		}
	}
	return c
}

// For t = a*x+b, evaluate the primitive divided by its factor t as a
// cubic via Horner in t. Then use sum(x^i*t) = a*S[i+1] + b*S[i].
func linearAE(n, a, b int64, c [15]*big.Int) *big.Int {
	ans := new(big.Int)
	var temp big.Int
	step, base := big.NewInt(a), big.NewInt(b)
	if n == 1 {
		for _, j := range [...]int{14, 9, 5, 2} {
			ans.Add(c[j], temp.Mul(ans, base))
		}
		return ans.Mul(ans, base)
	}
	var poly [4]big.Int
	for j := 4; j >= 1; j-- {
		for i := 4 - j; i >= 0; i-- {
			k := i + j
			p := &poly[i]
			p.Add(c[k*(k+1)/2+j], temp.Mul(p, base))
			if i > 0 && a != 0 {
				p.Add(p, temp.Mul(&poly[i-1], step))
			}
		}
	}
	var s [5]big.Int
	s[0].SetInt64(n)
	s[1].Mul(&s[0], temp.SetInt64(n-1))
	s[1].Rsh(&s[1], 1)
	s[2].Mul(&s[1], temp.SetInt64(2*n-1))
	s[2].Quo(&s[2], big.NewInt(3))
	s[3].Mul(&s[1], &s[1])
	if a != 0 {
		temp.Mul(&s[1], big.NewInt(6)).Sub(&temp, big.NewInt(1))
		s[4].Mul(&s[2], &temp).Quo(&s[4], big.NewInt(5))
	}
	var moment big.Int
	for i := 0; i < 4; i++ {
		if poly[i].Sign() == 0 {
			continue
		}
		moment.Mul(base, &s[i])
		if a != 0 {
			moment.Add(&moment, temp.Mul(step, &s[i+1]))
		}
		ans.Add(ans, temp.Mul(&moment, &poly[i]))
	}
	return ans
}

func edgeSumAE(ans *big.Int, hull []edgeAE, box spanAE, lower bool, c [15]*big.Int, fourth Quartic) {
	last := box.hi
	for i := len(hull) - 1; i >= 0 && last >= box.lo; i-- {
		e := hull[i]
		if e.start > last {
			continue
		}
		first := max(e.start, box.lo)
		n := last - first + 1
		// Upper exclusive is 1+floor(U). Lower inclusive is
		// -floor(V), with the reflected remainder d-1-r.
		a, d := e.a, e.d
		var b, tmp, q, r big.Int
		b.Mul(tmp.SetInt64(a), big.NewInt(first))
		b.Add(&b, e.b)
		if lower {
			a = -a
			b.Sub(tmp.SetInt64(d-1), &b)
		} else {
			b.Add(&b, tmp.SetInt64(d))
		}
		q.DivMod(&b, tmp.SetInt64(d), &r)
		// After projection even an empty integer slice has coincident
		// endpoints. Both are between zero and the original height.
		t, phase := q.Int64(), r.Int64()
		unit, rem := a/d, a%d
		if rem < 0 {
			unit--
			rem += d
		}
		// Test if the fractional residual is flat in either orientation.
		// Compare by division so rem*(n-1) never needs a machine word.
		flat := n == 1 || rem == 0 || rem <= (d-1-phase)/(n-1)
		if !flat && d-rem <= phase/(n-1) {
			unit++
			flat = true
		}
		if !flat || n > 1 && unit != 0 || t != 0 {
			weights := shiftAE(c, first)
			var cost *big.Int
			if flat {
				cost = linearAE(n, unit, t, weights)
			} else {
				// |b| <= 10^30 + 10^15*10^15 + 10^15.
				cost = fourth(n, a, &b, d, weights)
			}
			if lower {
				ans.Sub(ans, cost)
			} else {
				ans.Add(ans, cost)
			}
		}
		last = first - 1
	}
}

func gridAE(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	ans := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return ans
	}
	// At most 64 points. Coordinates sum to at most 63, so rule
	// products fit, and the absolute total is below 64*10^7*63^3.
	if width <= 64/height {
		var total int64
		for x := int64(0); x < width; x++ {
		next:
			for y := int64(0); y < height; y++ {
				for _, r := range rules {
					fits := r.W.IsInt64()
					if fits && r.U*x+r.V*y > r.W.Int64() || !fits && r.W.Sign() < 0 {
						continue next
					}
				}
				total += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			}
		}
		return ans.SetInt64(total)
	}
	x, y := spanAE{0, width - 1}, spanAE{0, height - 1}
	var z scratchAE
	vote := 0
	for _, r := range rules {
		switch {
		case r.V == 0:
			if !x.clipAE(z.u.SetInt64(-r.U), r.W) {
				return ans
			}
		case r.U == 0:
			if !y.clipAE(z.u.SetInt64(-r.V), r.W) {
				return ans
			}
		default:
			u, v := max(r.U, -r.U), max(r.V, -r.V)
			if v > u {
				vote++
			} else if u > v {
				vote--
			}
		}
	}
	// Prefer smaller divisors, unless one axis has very few columns.
	dx, dy := x.hi-x.lo, y.hi-y.lo
	flip := vote > 0
	if vote == 0 || dx < 3 || dy < 3 {
		flip = dy < dx
	}
	if flip {
		x, y = y, x
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	var above, below [49]edgeAE
	up, down := above[:1], below[:1]
	up[0] = edgeAE{0, 0, 1, big.NewInt(y.hi)}
	down[0] = edgeAE{0, 0, 1, big.NewInt(-y.lo)}
	for _, r := range rules {
		u, v := r.U, r.V
		if u == 0 || v == 0 {
			continue
		}
		if flip {
			u, v = v, u
		}
		if v > 0 {
			up = append(up, edgeAE{0, -u, v, r.W})
		} else {
			down = append(down, edgeAE{0, -u, -v, r.W})
		}
	}
	if len(up)+len(down) > 2 {
		up = z.hullAE(up, x)
		down = z.hullAE(down, x)
		if !z.trimAE(&x, up, down) {
			return ans
		}
	}
	// Twelve times the discrete primitive in y, zero at t=0. Each
	// coefficient has magnitude <= 20*10^6 before translating x.
	f := [15]int64{2: 12*c[0] - 6*c[2] + 2*c[5], 4: 12*c[1] - 6*c[4] + 2*c[8],
		5: 6*(c[2]-c[5]) + 3*c[9], 7: 12*c[3] - 6*c[7], 8: 6 * (c[4] - c[8]),
		9: 4*c[5] - 6*c[9], 11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9]}
	var weights [15]*big.Int
	var data [15]big.Int
	for i, v := range f {
		weights[i] = data[i].SetInt64(v)
	}
	edgeSumAE(ans, up, x, false, weights, fourth)
	if len(down) > 1 || down[0].a != 0 || y.lo != 0 {
		edgeSumAE(ans, down, x, true, weights, fourth)
	}
	return ans.Quo(ans, big.NewInt(12))
}
