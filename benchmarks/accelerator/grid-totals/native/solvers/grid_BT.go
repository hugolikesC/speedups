package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// A boundary represents (a*x+b)/d. Both envelopes are minima. The
// upper one bounds y and the lower one bounds -y. Only b is borrowed.
type gridLineBT struct {
	start, a, d int64
	b           *big.Int
}

// Compare signed 128-bit cross products. Casting a negative slope
// numerator to uint64 adds 2^64. Remove the multiplier from the high
// word in that case. Each unsigned high word is < its multiplier.
func gridLessBT(p, q gridLineBT) int {
	h, l := bits.Mul64(uint64(p.a), uint64(q.d))
	j, k := bits.Mul64(uint64(q.a), uint64(p.d))
	a := int64(h) + (p.a>>63)*q.d
	b := int64(j) + (q.a>>63)*p.d
	if a > b || a == b && l > k {
		return -1
	}
	if a < b || a == b && l < k {
		return 1
	}
	return 0
}

// d is positive. Saturation is only outside the possible grid, and
// also leaves room to negate a cut without overflowing int64.
func gridFloorBT(z, d *big.Int) int64 {
	if z.BitLen() <= 60 && d.IsInt64() {
		a, b := z.Int64(), d.Int64()
		if a < 0 {
			return (a+1)/b - 1
		}
		return a / b
	}
	var q big.Int
	q.Div(z, d)
	if q.BitLen() > 60 {
		return int64(q.Sign()) << 60
	}
	return q.Int64()
}

// Return the direction and inclusive bound from p + sign*q >= 0.
// For parallel lines return the sign of the constant instead.
func gridCutBT(p, q gridLineBT, sign int64) (int, int64) {
	var a, b, t big.Int
	r, s := big.NewInt(q.d), big.NewInt(sign*p.d)
	a.Mul(big.NewInt(p.a), r)
	a.Add(&a, t.Mul(big.NewInt(q.a), s))
	b.Mul(p.b, r)
	b.Add(&b, t.Mul(q.b, s))
	if a.Sign() == 0 {
		return 0, int64(b.Sign())
	}
	if a.Sign() > 0 {
		return 1, -gridFloorBT(&b, &a)
	}
	return -1, gridFloorBT(&b, a.Neg(&a))
}

// In descending slope order, a new minimum can replace only a suffix.
func gridHullBT(lines []gridLineBT, lo, hi int64) []gridLineBT {
	slices.SortFunc(lines, gridLessBT)
	chain := lines[:0]
next:
	for _, e := range lines {
		e.start = lo
		for len(chain) > 0 {
			prev := chain[len(chain)-1]
			dir, x := gridCutBT(prev, e, -1)
			if dir == 0 && x <= 0 || dir > 0 && x > hi {
				continue next
			}
			if dir > 0 && x > prev.start {
				e.start = x
				break
			}
			chain = chain[:len(chain)-1]
		}
		chain = append(chain, e)
	}
	return chain
}

// A real column needs the sum of both minima >= 0. Each pair gives a
// necessary bound globally. Walking the overlapping runs once finds
// all such bounds needed to clip the projection to one interval.
func gridClipBT(up, down []gridLineBT, lo, hi int64) (int64, int64) {
	i, j := len(up)-1, len(down)-1
	for {
		l, r := up[i], down[j]
		dir, x := gridCutBT(l, r, 1)
		if dir > 0 {
			lo = max(lo, x)
		} else if dir < 0 {
			hi = min(hi, x)
		} else if x < 0 {
			return 1, 0
		}
		if lo > hi || max(l.start, r.start) <= lo {
			return lo, hi
		}
		if l.start >= r.start {
			i--
		}
		if r.start >= l.start {
			j--
		}
	}
}

func gridPowersBT(n int64, m *[5]big.Int, quartic bool) {
	m[0].SetInt64(n)
	t := m[1].Mul(&m[0], big.NewInt(n-1))
	t.Rsh(t, 1)
	m[2].Mul(t, big.NewInt(2*n-1))
	m[2].Quo(&m[2], big.NewInt(3))
	m[3].Mul(t, t)
	if quartic {
		var v big.Int
		v.Mul(t, big.NewInt(6))
		v.Sub(&v, big.NewInt(1))
		m[4].Mul(&m[2], &v)
		m[4].Quo(&m[4], big.NewInt(5))
	}
}

// Integrate a straight integer edge t = first + step*(x-lo) directly.
// Each multiplication by t combines adjacent power sums in place.
func gridStraightBT(sum *big.Int, lo, end, first, step, sign int64, c *[15]int64) {
	if first == 0 && step == 0 {
		return
	}
	var m, skip [5]big.Int
	gridPowersBT(end, &m, step != 0)
	if lo > 0 {
		gridPowersBT(lo, &skip, step != 0)
		for i := range m {
			m[i].Sub(&m[i], &skip[i])
		}
	}
	u := big.NewInt(step)
	var intercept, tmp big.Int
	intercept.Mul(u, big.NewInt(lo))
	intercept.Sub(big.NewInt(first), &intercept)
	for y := 1; y <= 4; y++ {
		for x := 0; x <= 4-y; x++ {
			v := &m[x]
			v.Mul(v, &intercept)
			if step != 0 {
				v.Add(v, tmp.Mul(u, &m[x+1]))
			}
			k := c[(x+y)*(x+y+1)/2+y]
			if k != 0 {
				sum.Add(sum, tmp.Mul(v, big.NewInt(sign*k)))
			}
		}
	}
}

// Substitute x=lo+i within each fixed t degree by Pascal additions.
// The largest translated coefficient is below 10^53 since lo<=10^15.
// New storage per callback leaves all delivered integers unchanged.
func gridShiftBT(c *[15]int64, lo int64) [15]*big.Int {
	var store [15]big.Int
	var out [15]*big.Int
	for i, k := range c {
		out[i] = store[i].SetInt64(k)
	}
	if lo != 0 {
		x := big.NewInt(lo)
		var tmp big.Int
		for _, row := range [][]int{{2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
			for pass := 0; pass < len(row)-1; pass++ {
				for j := len(row) - 2; j >= pass; j-- {
					dst, src := out[row[j]], out[row[j+1]]
					dst.Add(dst, tmp.Mul(x, src))
				}
			}
		}
	}
	return out
}

// Integrate the boundaries separately so a bend on one side never
// splits an otherwise uninterrupted run on the other side.
func gridSideBT(sum *big.Int, chain []gridLineBT, lo, hi, sign int64, c *[15]int64, fourth Quartic) {
	end := hi + 1
	for i := len(chain) - 1; i >= 0 && end > lo; i-- {
		e := chain[i]
		if e.start >= end {
			continue
		}
		start := max(lo, e.start)
		if e.a == 0 { // Only the two horizontal caps, top+1 or bottom.
			gridStraightBT(sum, start, end, sign*e.b.Int64()+(sign+1)/2, 0, sign, c)
			end = start
			continue
		}
		span := end - start - 1
		a := sign * e.a
		d := big.NewInt(e.d)
		var base, last big.Int
		base.Mul(big.NewInt(e.a), big.NewInt(start))
		base.Add(&base, e.b)
		if sign > 0 {
			base.Add(&base, d)
		} else {
			base.Sub(big.NewInt(e.d-1), &base)
		}
		// Both rounded endpoints lie in [0,height]. Successive floor
		// increments are adjacent integers, so an integral mean implies
		// a constant increment on the entire run.
		first := gridFloorBT(&base, d)
		step := a / e.d
		if span == 0 {
			step = 0
		} else if a%e.d != 0 {
			last.Mul(big.NewInt(a), big.NewInt(span))
			last.Add(&last, &base)
			delta := gridFloorBT(&last, d) - first
			if delta%span != 0 {
				// |base| <= |W| + |U|*start + d <= 3*10^30.
				value := fourth(span+1, a, &base, e.d, gridShiftBT(c, start))
				if sign > 0 {
					sum.Add(sum, value)
				} else {
					sum.Sub(sum, value)
				}
				end = start
				continue
			}
			step = delta / span
		}
		gridStraightBT(sum, start, end, first, step, sign, c)
		end = start
	}
}

// A fixed small cutoff avoids arbitrary precision setup. The largest
// left side is below 2^57. A sum of 64^2 charges is bounded by
// 64^2 * 10 * 10^6 * 64^3 < 2^54, even before cancellation.
func gridTinyBT(width, height int64, rules []Rule, c [10]int64) *big.Int {
	var total int64
columns:
	for x := int64(0); x < width; x++ {
		lo, hi := int64(0), height-1
		for _, r := range rules {
			if r.W.BitLen() > 57 {
				if r.W.Sign() < 0 {
					return new(big.Int)
				}
				continue
			}
			b := r.W.Int64() - r.U*x
			if b < 0 && r.V >= 0 {
				continue columns
			}
			if r.V > 0 {
				hi = min(hi, b/r.V)
			} else if b < 0 {
				lo = max(lo, (-b-r.V-1)/(-r.V))
			}
			if lo > hi {
				continue columns
			}
		}
		p, q := lo*(lo-1)/2, hi*(hi+1)/2
		total += (hi-lo+1)*(c[0]+x*(c[1]+x*(c[3]+x*c[6]))) +
			(q-p)*(c[2]+x*(c[4]+x*c[7])) +
			((q*(2*hi+1)-p*(2*lo-1))/3)*(c[5]+x*c[8]) +
			(q-p)*(q+p)*c[9]
	}
	return big.NewInt(total)
}

func gridBoundBT(lo, hi *int64, k int64, w *big.Int) {
	if k > 0 {
		*hi = min(*hi, gridFloorBT(w, big.NewInt(k)))
	} else if k < 0 {
		*lo = max(*lo, -gridFloorBT(w, big.NewInt(-k)))
	} else if w.Sign() < 0 {
		*hi = -1
	}
}

func gridBT(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	if width == 0 || height == 0 || c == [10]int64{} {
		return new(big.Int)
	}
	if width <= 64 && height <= 64 {
		return gridTinyBT(width, height, rules, c)
	}
	lo, hi, bottom, top := int64(0), width-1, int64(0), height-1
	score := 0
	for _, r := range rules {
		if r.V == 0 {
			gridBoundBT(&lo, &hi, r.U, r.W)
		} else if r.U == 0 {
			gridBoundBT(&bottom, &top, r.V, r.W)
		} else {
			if r.V%r.U == 0 {
				score++
			}
			if r.U%r.V == 0 {
				score--
			}
		}
	}
	if lo > hi || bottom > top {
		return new(big.Int)
	}
	// Prefer more integral slopes, or turn a pinned x into a fixed y.
	swap := bottom < top && (lo == hi || score > 0)
	if swap {
		lo, hi, bottom, top = bottom, top, lo, hi
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	// The two caps and at most 48 rules share one local array.
	var lines [50]gridLineBT
	left, right := 1, len(lines)-1
	lines[0] = gridLineBT{lo, 0, 1, big.NewInt(top)}
	lines[right] = gridLineBT{lo, 0, 1, big.NewInt(-bottom)}
	var bound, tmp big.Int
	for _, r := range rules {
		u, v := r.U, r.V
		if u == 0 || v == 0 {
			continue
		}
		if swap {
			u, v = v, u
		}
		easy, hard := bottom, top
		if v < 0 {
			easy, hard = top, bottom
		}
		// Clip the projection against the easiest horizontal extreme.
		bound.Mul(big.NewInt(v), big.NewInt(easy))
		bound.Sub(r.W, &bound)
		gridBoundBT(&lo, &hi, u, &bound)
		if lo > hi {
			return new(big.Int)
		}
		if easy == hard {
			continue
		}
		worst := hi
		if u < 0 {
			worst = lo
		}
		tmp.Mul(big.NewInt(v), big.NewInt(hard))
		bound.Mul(big.NewInt(u), big.NewInt(worst))
		if bound.Add(&bound, &tmp).Cmp(r.W) <= 0 {
			continue
		}
		if v > 0 {
			lines[left] = gridLineBT{lo, -u, v, r.W}
			left++
		} else {
			right--
			lines[right] = gridLineBT{lo, -u, -v, r.W}
		}
	}
	up := gridHullBT(lines[:left], lo, hi)
	down := gridHullBT(lines[right:], lo, hi)
	if left > 1 && right < len(lines)-1 {
		lo, hi = gridClipBT(up, down, lo, hi)
		if lo > hi {
			return new(big.Int)
		}
	}
	// F(x,t) = 12 times the charge for 0<=y<t. On the projection
	// ceil(-lower) <= floor(upper)+1, so empty columns cancel.
	w := [15]int64{0, 0, 12*c[0] - 6*c[2] + 2*c[5], 0, 12*c[1] - 6*c[4] + 2*c[8],
		6*c[2] - 6*c[5] + 3*c[9], 0, 12*c[3] - 6*c[7], 6*c[4] - 6*c[8],
		4*c[5] - 6*c[9], 0, 12 * c[6], 6 * c[7], 4 * c[8], 3 * c[9]}
	sum := new(big.Int)
	gridSideBT(sum, up, lo, hi, 1, &w, fourth)
	gridSideBT(sum, down, lo, hi, -1, &w, fourth)
	return sum.Quo(sum, big.NewInt(12))
}
