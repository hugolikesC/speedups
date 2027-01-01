package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Store both the upper bound and the negative lower bound as minima
// of (a*x+b)/d. Each line wins on a single interval of integer columns.
// The envelopes take O(m log m) comparisons and O(m) space for m rules.
type edgeD struct {
	a, d, start int64
	b           *big.Int
}

const limitD int64 = 1_000_000_000_000_000

// A threshold outside [-limitD,limitD] has the same effect when clipped.
// All divisors are positive. The adjustment cannot overflow even at MinInt64.
func floorD(b, d int64) int64 {
	q := b / d
	if b < 0 && b%d != 0 {
		q--
	}
	return max(-limitD, min(limitD, q))
}

func wideD(b, d *big.Int) int64 {
	if b.IsInt64() && d.IsInt64() {
		return floorD(b.Int64(), d.Int64())
	}
	var q big.Int
	q.Div(b, d)
	if q.BitLen() > 50 {
		return int64(q.Sign()) * limitD
	}
	return max(-limitD, min(limitD, q.Int64()))
}

func axisD(a int64, b *big.Int, lo, hi *int64) {
	if a == 0 {
		if b.Sign() < 0 {
			*hi = -1
		}
		return
	}
	d := max(a, -a)
	var q int64
	if b.IsInt64() {
		q = floorD(b.Int64(), d)
	} else {
		q = wideD(b, big.NewInt(d))
	}
	if a < 0 {
		*lo = max(*lo, -q)
	} else {
		*hi = min(*hi, q)
	}
}

// Exact signed product as a signed high limb and an unsigned low limb.
// For negative a the unsigned conversion adds 2^64, adding d to hi.
// The unsigned high limb is always below d <= 10^15.
func productD(a, d int64) (int64, uint64) {
	hi, lo := bits.Mul64(uint64(a), uint64(d))
	if a < 0 {
		return int64(hi) - d, lo
	}
	return int64(hi), lo
}

func orderD(p, q edgeD) int {
	h, l := productD(p.a, q.d)
	k, r := productD(q.a, p.d)
	if h > k || h == k && l > r {
		return -1
	}
	if h < k || h == k && l < r {
		return 1
	}
	return 0
}

// Each cross product must have magnitude below 2^62 for two of them
// to be added or subtracted safely in a signed word.
func fitsD(p edgeD, d int64) bool {
	k := 62 - bits.Len64(uint64(d))
	return p.b.BitLen() <= k && bits.Len64(uint64(max(-p.a, p.a))) <= k
}

// For p(x)+sign*q(x) >= 0, return the sign of its slope and the floor
// of its intercept divided by the absolute slope. With zero slope only
// the sign of the intercept matters. Reuse wide scratch limbs in each walk.
func cutD(p, q edgeD, sign int64, work *[5]big.Int) (int64, int64) {
	s, t := q.d, sign*p.d
	if fitsD(p, q.d) && fitsD(q, p.d) {
		a, b := p.a*s+q.a*t, p.b.Int64()*s+q.b.Int64()*t
		if a == 0 {
			return 0, b
		}
		return a, floorD(b, max(a, -a))
	}
	a, b, x, y, z := &work[0], &work[1], &work[2], &work[3], &work[4]
	x.SetInt64(s)
	y.SetInt64(t)
	a.Mul(a.SetInt64(p.a), x)
	a.Add(a, z.Mul(z.SetInt64(q.a), y))
	b.Mul(p.b, x)
	b.Add(b, z.Mul(q.b, y))
	slope := int64(a.Sign())
	if slope == 0 {
		return 0, int64(b.Sign())
	}
	return slope, wideD(b, a.Abs(a))
}

// In decreasing slope order the next line wins from ceil(crossing)
// onward. Pop any winner already beaten in its first integer column.
func hullD(lines []edgeD, lo, hi int64) []edgeD {
	if len(lines) > 1 {
		slices.SortFunc(lines, orderD)
	}
	var work [5]big.Int
	stack := lines[:0]
next:
	for _, line := range lines {
		line.start = lo
		for len(stack) > 0 {
			last := stack[len(stack)-1]
			slope, offset := cutD(last, line, -1, &work)
			if slope == 0 {
				if offset <= 0 {
					continue next
				}
			} else if -offset > last.start {
				line.start = -offset
				break
			}
			stack = stack[:len(stack)-1]
		}
		if line.start <= hi {
			stack = append(stack, line)
		}
	}
	return stack
}

// The two winning lines must sum to at least zero. This test is necessary
// everywhere for each pair, and sufficient on the pair's shared interval.
func spanD(top, neg []edgeD, lo, hi int64) (int64, int64) {
	var work [5]big.Int
	i, j := len(top)-1, len(neg)-1
	for lo <= hi {
		p, q := top[i], neg[j]
		gain, offset := cutD(p, q, 1, &work)
		if gain > 0 {
			lo = max(lo, -offset)
		} else if gain < 0 {
			hi = min(hi, offset)
		} else if offset < 0 {
			return 1, 0
		}
		if max(p.start, q.start) <= lo {
			break
		}
		if p.start >= q.start {
			i--
		}
		if q.start >= p.start {
			j--
		}
	}
	return lo, hi
}

// Power sums of consecutive integers, inclusive. The second and third
// moments use differences of square sums and squared triangular numbers.
func momentsD(l, r int64, s *[4]big.Int) {
	n := r - l + 1
	var a, b big.Int
	s[0].SetInt64(n)
	s[1].Mul(&s[0], a.SetInt64(l+r))
	s[1].Rsh(&s[1], 1)
	s[2].Mul(&s[0], a.SetInt64(n-1))
	s[2].Mul(&s[2], a.SetInt64(2*n-1))
	s[2].Quo(&s[2], a.SetInt64(6))
	b.Mul(&s[0], a.SetInt64(l))
	s[2].Add(&s[2], b.Mul(&b, a.SetInt64(r)))
	b.Mul(a.SetInt64(l), b.SetInt64(l-1))
	s[3].Mul(&s[1], b.Add(&b, &s[1]))
}

func smallMomentsD(l, r int64) [4]int64 {
	n := r - l + 1
	sum := n * (l + r) / 2
	return [4]int64{n, sum, n*l*r + n*(n-1)*(2*n-1)/6, sum * (sum + l*(l-1))}
}

func rectangleD(x0, x1, y0, y1 int64, c [10]int64) *big.Int {
	var total, term, f big.Int
	if x1 < x0 || y1 < y0 {
		return &total
	}
	// Below 256, even the sum of absolute terms is at most
	// 10^6 * 256^2 * (1 + 2*256 + 3*256^2 + 4*256^3) < 2^63.
	if x1 < 256 && y1 < 256 {
		x, y := smallMomentsD(x0, x1), smallMomentsD(y0, y1)
		return total.SetInt64(y[0]*(c[0]*x[0]+c[1]*x[1]+c[3]*x[2]+c[6]*x[3]) +
			y[1]*(c[2]*x[0]+c[4]*x[1]+c[7]*x[2]) +
			y[2]*(c[5]*x[0]+c[8]*x[1]) + y[3]*c[9]*x[0])
	}
	if c == ([10]int64{c[0]}) {
		total.Mul(f.SetInt64(c[0]), term.SetInt64(x1-x0+1))
		return total.Mul(&total, term.SetInt64(y1-y0+1))
	}
	var x, y [4]big.Int
	momentsD(x0, x1, &x)
	momentsD(y0, y1, &y)
	k := 0
	for deg := 0; deg <= 3; deg++ {
		for j := 0; j <= deg; j++ {
			if c[k] != 0 {
				term.Mul(&x[deg-j], &y[j])
				total.Add(&total, term.Mul(&term, f.SetInt64(c[k])))
			}
			k++
		}
	}
	return &total
}

// Construct the discrete primitive in y scaled by 12. A repeated
// triangular update substitutes x+start into each fixed power of y.
// Before translation the largest coefficient is at most 20*10^6.
// After translation all are below 10^54 since start <= 10^15.
func weightsD(c [10]int64, start int64) [15]*big.Int {
	w := [15]int64{
		2: 12*c[0] - 6*c[2] + 2*c[5], 4: 12*c[1] - 6*c[4] + 2*c[8],
		5: 6*c[2] - 6*c[5] + 3*c[9], 7: 12*c[3] - 6*c[7], 8: 6*c[4] - 6*c[8],
		9: 4*c[5] - 6*c[9], 11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9],
	}
	shifts := [...][2]int{
		{7, 11}, {4, 7}, {2, 4}, {7, 11}, {4, 7}, {7, 11},
		{8, 12}, {5, 8}, {8, 12}, {9, 13},
	}
	// The intermediate magnitude is at most 20*10^6*(1+start)^3.
	if start > 0 && start <= 4096 {
		for _, step := range shifts {
			w[step[0]] += start * w[step[1]]
		}
		start = 0
	}
	var z [15]big.Int
	var p [15]*big.Int
	for i, v := range w {
		p[i] = z[i].SetInt64(v)
	}
	if start != 0 {
		var tmp, x big.Int
		x.SetInt64(start)
		for _, ij := range shifts {
			dst, src := p[ij[0]], p[ij[1]]
			if src.Sign() != 0 {
				dst.Add(dst, tmp.Mul(&x, src))
			}
		}
	}
	return p
}

// At each feasible x the limits for the primitive are floor(upper)+1
// and -floor(negative lower). They agree if the real slice contains no
// integer. Integrate each edge only once even if the other side changes.
func sweepD(lines []edgeD, upper bool, lo, hi int64, c [10]int64, fourth Quartic, total *big.Int) {
	for i := len(lines) - 1; i >= 0 && hi >= lo; i-- {
		e := lines[i]
		if e.start > hi {
			continue
		}
		start := max(lo, e.start)
		n := hi - start + 1
		if !upper && e.a == 0 && e.b.Sign() == 0 {
			hi = start - 1
			continue
		}
		var b, x, y big.Int
		a := e.a
		b.Mul(x.SetInt64(a), y.SetInt64(start))
		b.Add(&b, e.b)
		if upper {
			b.Add(&b, x.SetInt64(e.d))
		} else {
			b.Sub(x.SetInt64(e.d-1), &b)
			a = -a
		}
		// A monotone rounded line with equal endpoint values is constant.
		fixed := a == 0 || n == 1
		var t int64
		if fixed || n-1 <= (e.d-1)/max(a, -a) {
			d := x.SetInt64(e.d)
			t = wideD(&b, d)
			if !fixed {
				var delta big.Int
				delta.Mul(delta.SetInt64(a), y.SetInt64(n-1))
				fixed = wideD(delta.Add(&delta, &b), d) == t
			}
		}
		var sum *big.Int
		if fixed {
			if t == 0 {
				hi = start - 1
				continue
			}
			sum = rectangleD(start, hi, 0, t-1, c)
			sum.Mul(sum, x.SetInt64(12))
		} else {
			// The translated intercept has magnitude below 3*10^30.
			sum = fourth(n, a, &b, e.d, weightsD(c, start))
		}
		if upper {
			total.Add(total, sum)
		} else {
			total.Sub(total, sum)
		}
		hi = start - 1
	}
}

func gridD(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	var total big.Int
	if width == 0 || height == 0 || c == ([10]int64{}) {
		return &total
	}
	lo, hi, bottom, top := int64(0), width-1, int64(0), height-1
	mixed := false
	for _, r := range rules {
		if r.V == 0 {
			axisD(r.U, r.W, &lo, &hi)
		} else if r.U == 0 {
			axisD(r.V, r.W, &bottom, &top)
		} else {
			mixed = true
		}
	}
	if lo > hi || bottom > top {
		return &total
	}
	if !mixed {
		return rectangleD(lo, hi, bottom, top, c)
	}
	transpose := hi-lo > top-bottom
	if transpose {
		lo, hi, bottom, top = bottom, top, lo, hi
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	var high, low [49]edgeD
	high[0] = edgeD{d: 1, b: big.NewInt(top)}
	low[0] = edgeD{d: 1, b: big.NewInt(-bottom)}
	up, down := high[:1], low[:1]
	for _, r := range rules {
		u, v := r.U, r.V
		if u == 0 || v == 0 {
			continue
		}
		if transpose {
			u, v = v, u
		}
		if v > 0 {
			up = append(up, edgeD{a: -u, d: v, b: r.W})
		} else {
			down = append(down, edgeD{a: -u, d: -v, b: r.W})
		}
	}
	up = hullD(up, lo, hi)
	down = hullD(down, lo, hi)
	if len(up) == 1 && len(down) == 1 && up[0].a == 0 && down[0].a == 0 {
		return rectangleD(lo, hi, bottom, top, c)
	}
	lo, hi = spanD(up, down, lo, hi)
	if lo > hi {
		return &total
	}
	sweepD(up, true, lo, hi, c, fourth, &total)
	sweepD(down, false, lo, hi, c, fourth, &total)
	return total.Quo(&total, big.NewInt(12))
}
