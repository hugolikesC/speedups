package region

import (
	"math/big"
	"math/bits"
	"slices"
)

// Either y or -y is bounded above by (a*x+b)/d. Each envelope is
// represented by its successive winners and their first integer columns.
type lineBY struct {
	a, d, first int64
	b           *big.Int
}

func absBY(x int64) int64 {
	return max(x, -x)
}

// Decreasing slopes. The products have magnitude below 2^100. Correct
// the high word of a signed times unsigned product for the sign of a.
func orderBY(p, q lineBY) int {
	h, l := bits.Mul64(uint64(p.a), uint64(q.d))
	k, m := bits.Mul64(uint64(q.a), uint64(p.d))
	ph := int64(h) - ((p.a >> 63) & q.d)
	qh := int64(k) - ((q.a >> 63) & p.d)
	if ph > qh || ph == qh && l > m {
		return -1
	}
	if ph < qh || ph == qh && l < m {
		return 1
	}
	return 0
}

type geometryBY struct{ a, b, t big.Int }

// All columns lie strictly between -2^50 and 2^50. Saturate only
// after division. The negated result also fits in int64.
func (g *geometryBY) floorBY(p, d *big.Int) int64 {
	q := g.t.Div(p, d)
	if q.BitLen() > 50 {
		return int64(q.Sign()) << 50
	}
	return q.Int64()
}

// Solve p +/- q >= 0. Return either a last column (true) or a first
// column (false). For parallel lines encode all or none as a lower bound.
func (g *geometryBY) cutBY(p, q lineBY, plus bool) (int64, bool) {
	s := p.d
	if !plus {
		s = -s
	}
	// For common shallow coefficients each product has magnitude
	// strictly below 2^62, so their sum and its negation fit too.
	if p.d <= 2048 && q.d <= 2048 && p.b.BitLen() <= 51 && q.b.BitLen() <= 51 {
		a := p.a*q.d + q.a*s
		b := p.b.Int64()*q.d + q.b.Int64()*s
		if a == 0 {
			if b < 0 {
				return 1 << 50, false
			}
			return 0, false
		}
		d := absBY(a)
		v := b / d
		if b%d < 0 {
			v--
		}
		if a < 0 {
			return v, true
		}
		return -v, false
	}
	a := g.a.Mul(big.NewInt(p.a), big.NewInt(q.d))
	a.Add(a, g.t.Mul(big.NewInt(q.a), big.NewInt(s)))
	b := g.b.Mul(p.b, big.NewInt(q.d))
	b.Add(b, g.t.Mul(q.b, big.NewInt(s)))
	if a.Sign() == 0 {
		if b.Sign() < 0 {
			return 1 << 50, false
		}
		return 0, false
	}
	if a.Sign() < 0 {
		return g.floorBY(b, a.Neg(a)), true
	}
	return -g.floorBY(b, a), false
}

func (g *geometryBY) hullBY(lines []lineBY, lo, hi int64) []lineBY {
	slices.SortFunc(lines, orderBY)
	hull := lines[:0]
	for _, p := range lines {
		p.first = lo
		for len(hull) > 0 {
			q := hull[len(hull)-1]
			x, _ := g.cutBY(q, p, false)
			if x > q.first {
				p.first = x
				break
			}
			hull = hull[:len(hull)-1]
		}
		if p.first <= hi {
			hull = append(hull, p)
		}
	}
	return hull
}

// A real vertical section exists precisely when the two minima sum
// to at least zero. Each pair supplies a global restriction. Sweep the
// distinct active pairs once, without splitting the output edges.
func (g *geometryBY) clipBY(up, down []lineBY, lo, hi int64) (int64, int64) {
	for lo <= hi {
		x, last := g.cutBY(up[0], down[0], true)
		if last {
			hi = min(hi, x)
		} else {
			lo = max(lo, x)
		}
		switch {
		case len(up) == 1 && len(down) == 1:
			return lo, hi
		case len(down) == 1 || (len(up) > 1 && up[1].first <= down[1].first):
			up = up[1:]
		default:
			down = down[1:]
		}
	}
	return lo, hi
}

// Twelve times the sum for 0 <= y < t, ordered as a quartic in (x,t).
// Coefficient magnitudes here are at most 20 million.
func weightsBY(c [10]int64) [15]int64 {
	return [15]int64{
		2: 12*c[0] - 6*c[2] + 2*c[5],
		4: 12*c[1] - 6*c[4] + 2*c[8], 5: 6*c[2] - 6*c[5] + 3*c[9],
		7: 12*c[3] - 6*c[7], 8: 6*c[4] - 6*c[8], 9: 4*c[5] - 6*c[9],
		11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9],
	}
}

// Sum an ordinary quartic over [0,n) by its five moments.
func prefixBY(n int64, p *[5]big.Int) *big.Int {
	total := new(big.Int).Mul(&p[0], big.NewInt(n))
	if n <= 1 {
		return total
	}
	var t, s, z, k big.Int
	t.Mul(big.NewInt(n), big.NewInt(n-1))
	t.Rsh(&t, 1)
	total.Add(total, z.Mul(&t, &p[1]))
	if p[2].Sign() != 0 || p[4].Sign() != 0 {
		s.Mul(&t, big.NewInt(2*n-1))
		s.Quo(&s, big.NewInt(3))
		total.Add(total, z.Mul(&s, &p[2]))
	}
	if p[3].Sign() != 0 {
		k.Mul(&t, &t)
		total.Add(total, z.Mul(&k, &p[3]))
	}
	if p[4].Sign() != 0 {
		k.Mul(&t, big.NewInt(6))
		k.Sub(&k, big.NewInt(1))
		z.Mul(&s, &k)
		z.Quo(&z, big.NewInt(5))
		total.Add(total, k.Mul(&z, &p[4]))
	}
	return total
}

// Substitute an integral edge t=a*x+b by Horner's rule on powers of t.
func straightBY(lo, end, a int64, b *big.Int, w *[15]int64) *big.Int {
	if a == 0 && b.Sign() == 0 {
		return new(big.Int)
	}
	var p [5]big.Int
	var temp big.Int
	p[0].SetInt64(w[14])
	for j := 3; j >= 0; j-- {
		for i := 4 - j; i >= 0; i-- {
			p[i].Mul(&p[i], b)
			if a != 0 && i > 0 {
				p[i].Add(&p[i], temp.Mul(&p[i-1], big.NewInt(a)))
			}
			k := (i+j)*(i+j+1)/2 + j
			if w[k] != 0 {
				p[i].Add(&p[i], big.NewInt(w[k]))
			}
		}
	}
	v := prefixBY(end, &p)
	if lo != 0 {
		v.Sub(v, prefixBY(lo, &p))
	}
	return v
}

func edgeBY(p lineBY, lo, end int64, upper bool, w *[15]int64, fourth Quartic) *big.Int {
	// The upper count ends at floor(p)+1. The first included row
	// is -floor(p) on the other chain, including ties exactly.
	a, d := p.a, p.d
	b := new(big.Int)
	if upper {
		b.Add(p.b, big.NewInt(d))
	} else {
		b.Sub(big.NewInt(d-1), p.b)
		a = -a
	}
	if d == 1 {
		return straightBY(lo, end, a, b, w)
	}
	b.Add(b, new(big.Int).Mul(big.NewInt(a), big.NewInt(lo)))
	// With gcd(a,d)=1 and d>1 the residual slope r/d is in (0,1).
	// If all its steps are zero or all are one, the floor is affine.
	r := (a%d + d) % d
	if span := end - lo - 1; span <= (d-1)/min(r, d-r) {
		t, rem := new(big.Int).DivMod(b, big.NewInt(d), new(big.Int))
		flat := span <= (d-1-rem.Int64())/r
		if flat || span <= rem.Int64()/(d-r) {
			step := (a - r) / d
			if !flat {
				step++
			}
			t.Sub(t, new(big.Int).Mul(big.NewInt(step), big.NewInt(lo)))
			return straightBY(lo, end, step, t, w)
		}
	}

	// Translate x by lo within each fixed power of t. Each coefficient
	// has degree at most three in lo, hence magnitude below 10^54.
	// The translated numerator offset has magnitude below 3*10^30.
	var coeff [15]big.Int
	var args [15]*big.Int
	for i, k := range w {
		args[i] = coeff[i].SetInt64(k)
	}
	if lo != 0 {
		var temp big.Int
		s := big.NewInt(lo)
		for _, row := range [][]int{{2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
			for j := 1; j < len(row); j++ {
				for i := len(row) - 1; i >= j; i-- {
					z := args[row[i-1]]
					z.Add(z, temp.Mul(s, args[row[i]]))
				}
			}
		}
	}
	return fourth(end-lo, a, b, d, args)
}

func tinyBY(width, height int64, rules []Rule, c [10]int64) *big.Int {
	// Up to 8 by 8. A rule's left side is below 2^54 in magnitude
	// and all 64 scores combined are bounded by 64*10*7^3*10^6.
	var total int64
	for x := int64(0); x < width; x++ {
	pointBY:
		for y := int64(0); y < height; y++ {
			for _, r := range rules {
				if r.W.BitLen() > 54 {
					if r.W.Sign() < 0 {
						return new(big.Int)
					}
				} else if r.U*x+r.V*y > r.W.Int64() {
					continue pointBY
				}
			}
			total += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
				y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
		}
	}
	return big.NewInt(total)
}

func gridBY(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	if width == 0 || height == 0 || c == [10]int64{} {
		return new(big.Int)
	}
	if width <= 8 && height <= 8 {
		return tinyBY(width, height, rules, c)
	}
	lo, hi, bottom, top := int64(0), width-1, int64(0), height-1
	var g geometryBY
	var mixed [48]Rule
	count, vote := 0, 0
	for _, r := range rules {
		u, v := r.U, r.V
		if v == 0 || u == 0 {
			if v == 0 && u == 0 {
				if r.W.Sign() < 0 {
					return new(big.Int)
				}
				continue
			}
			low, high := &lo, &hi
			if u == 0 {
				u, low, high = v, &bottom, &top
			}
			limit := g.floorBY(r.W, big.NewInt(absBY(u)))
			if u < 0 {
				*low = max(*low, -limit)
			} else {
				*high = min(*high, limit)
			}
			if *low > *high {
				return new(big.Int)
			}
			continue
		}
		// The left side is divisible by gcd(u,v) at every grid point.
		f, t := absBY(u), absBY(v)
		for t != 0 {
			f, t = t, f%t
		}
		if f > 1 {
			r.U, r.V = u/f, v/f
			r.W = new(big.Int).Div(r.W, big.NewInt(f))
		}
		if absBY(r.U) == 1 {
			vote++
		}
		if absBY(r.V) == 1 {
			vote--
		}
		mixed[count] = r
		count++
	}

	// Orient the sweep to favor integral edges or a single column.
	swap := lo < hi && (bottom == top || vote > 0)
	if swap {
		lo, hi, bottom, top = bottom, top, lo, hi
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	w := weightsBY(c)
	if count == 0 {
		z := straightBY(lo, hi+1, 0, big.NewInt(top+1), &w)
		if bottom > 0 {
			z.Sub(z, straightBY(lo, hi+1, 0, big.NewInt(bottom), &w))
		}
		return z.Quo(z, big.NewInt(12))
	}
	var lines [50]lineBY
	left, right := 1, 49
	lines[0] = lineBY{b: big.NewInt(top), d: 1}
	lines[right] = lineBY{b: big.NewInt(-bottom), d: 1}
	for _, r := range mixed[:count] {
		u, v := r.U, r.V
		if swap {
			u, v = v, u
		}
		p := lineBY{a: -u, d: absBY(v), b: r.W}
		if v > 0 {
			lines[left] = p
			left++
		} else {
			right--
			lines[right] = p
		}
	}
	up, down := g.hullBY(lines[:left], lo, hi), g.hullBY(lines[right:], lo, hi)
	lo, hi = g.clipBY(up, down, lo, hi)
	ans := new(big.Int)
	// The real gap is nonnegative throughout. A fractional interval
	// missing all lattice points simply has equal integer endpoints.
	for side, chain := range [][]lineBY{up, down} {
		end := hi + 1
		for i := len(chain) - 1; i >= 0 && end > lo; i-- {
			begin := max(lo, chain[i].first)
			if begin >= end {
				continue
			}
			v := edgeBY(chain[i], begin, end, side == 0, &w, fourth)
			if side == 0 {
				ans.Add(ans, v)
			} else {
				ans.Sub(ans, v)
			}
			end = begin
		}
	}
	return ans.Quo(ans, big.NewInt(12))
}
