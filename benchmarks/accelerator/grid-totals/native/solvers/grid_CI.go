package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// A line caps y (or -y) by (a*x+b)/d. The offset is read-only,
// including when it points into a rule. A chain records the first
// integer column won by each successive line.
type edgeCI struct {
	a, d, start int64
	b           *big.Int
	size, room  int
}

func absCI(x int64) int64 {
	if x < 0 {
		return -x
	}
	return x
}

func lineCI(a int64, b *big.Int, d int64) edgeCI {
	return edgeCI{a: a, b: b, d: d, size: max(bits.Len64(uint64(absCI(a))), b.BitLen()), room: 62 - bits.Len64(uint64(d))}
}

// Order steepest first. Correct unsigned products for signed numerators,
// then compare the signed high words followed by the unsigned low words.
func orderCI(i, j edgeCI) int {
	p, q := bits.Mul64(uint64(i.a), uint64(j.d))
	r, s := bits.Mul64(uint64(j.a), uint64(i.d))
	if i.a < 0 {
		p -= uint64(j.d)
	}
	if j.a < 0 {
		r -= uint64(i.d)
	}
	if int64(p) > int64(r) || p == r && q > s {
		return -1
	}
	if p == r && q == s {
		return 0
	}
	return 1
}

type workCI struct{ slope, offset, factor, tmp big.Int }

// Intersect [lo,hi] with line i + sign*line j >= 0. This handles
// individual axis cuts, changes of winner and gaps between the chains.
func (w *workCI) clipCI(i, j edgeCI, sign, lo, hi int64) (int64, int64) {
	var m, q int64
	other := sign * i.d
	if i.size <= j.room && j.size <= i.room {
		// Each product has at most 62 magnitude bits.
		m = i.a*j.d + j.a*other
		q = i.b.Int64()*j.d + j.b.Int64()*other
		if m != 0 {
			d := absCI(m)
			v := q / d
			if q%d < 0 {
				v--
			}
			q = v
		}
	} else {
		s, o, f, t := &w.slope, &w.offset, &w.factor, &w.tmp
		f.SetInt64(j.d)
		s.Mul(t.SetInt64(i.a), f)
		o.Mul(i.b, f)
		f.SetInt64(other)
		t.SetInt64(j.a)
		s.Add(s, t.Mul(t, f))
		o.Add(o, t.Mul(j.b, f))
		m = int64(s.Sign())
		if m != 0 {
			o.Div(o, s.Abs(s))
		}
		// Only the side of the domain matters for distant crossings.
		if o.BitLen() > 55 {
			q = int64(o.Sign()) << 55
		} else {
			q = o.Int64()
		}
	}
	if m > 0 {
		lo = max(lo, -q)
	} else if m < 0 {
		hi = min(hi, q)
	} else if q < 0 {
		return 1, 0
	}
	return lo, hi
}

// Lower envelope on discrete columns. A new line wins ties. If it
// wins at the start of the previous piece that piece disappears.
func (w *workCI) chainCI(rows []edgeCI, lo, hi int64) []edgeCI {
	slices.SortFunc(rows, orderCI)
	count := 0
next:
	for _, row := range rows {
		row.start = lo
		for count > 0 {
			prev := rows[count-1]
			start, end := w.clipCI(prev, row, -1, prev.start, hi)
			if start > end {
				continue next
			}
			if start > prev.start {
				row.start = start
				break
			}
			count--
		}
		rows[count] = row
		count++
	}
	return rows[:count]
}

// The sum of the two real envelopes is concave. Its nonnegative
// columns form one interval. Test the pair active at each end and
// jump over any pieces discarded by that necessary inequality.
func (w *workCI) spanCI(up, down []edgeCI, lo, hi int64) (int64, int64) {
	i, j := 0, 0
	for {
		lo, hi = w.clipCI(up[i], down[j], 1, lo, hi)
		if lo > hi {
			return lo, hi
		}
		a, b := i, j
		for i+1 < len(up) && up[i+1].start <= lo {
			i++
		}
		for j+1 < len(down) && down[j+1].start <= lo {
			j++
		}
		if i == a && j == b {
			break
		}
	}
	for a, b := len(up)-1, len(down)-1; a != i || b != j; {
		lo, hi = w.clipCI(up[a], down[b], 1, lo, hi)
		if lo > hi || up[a].start <= hi && down[b].start <= hi {
			break
		}
		for up[a].start > hi {
			a--
		}
		for down[b].start > hi {
			b--
		}
	}
	return lo, hi
}

// Sums of 1,x,x²,x³ on an inclusive interval. Native sums of
// endpoints and twice the length are at most 2*10^15.
func momentsCI(out *[4]big.Int, lo, hi int64) {
	n := hi - lo + 1
	var p, t, f big.Int
	out[0].SetInt64(n)
	out[1].Mul(&out[0], f.SetInt64(lo+hi))
	out[1].Rsh(&out[1], 1)
	p.Mul(t.SetInt64(lo), f.SetInt64(hi))
	out[2].Mul(t.SetInt64(n-1), f.SetInt64(2*n-1))
	out[2].Mul(&out[2], &out[0])
	out[2].Quo(&out[2], f.SetInt64(6))
	out[2].Add(&out[2], t.Mul(&out[0], &p))
	t.Mul(&out[0], f.SetInt64(n-1))
	t.Rsh(&t, 1).Add(&t, &p)
	out[3].Mul(&out[1], &t)
}

func shortCI(lo, hi int64) [4]int64 {
	n := hi - lo + 1
	a, p, t := n*(lo+hi)/2, lo*hi, n*(n-1)/2
	return [4]int64{n, a, n*p + t*(2*n-1)/3, a * (p + t)}
}

func boxCI(x0, x1, y0, y1 int64, c [10]int64) *big.Int {
	var sum, t big.Int
	if y1 < y0 {
		return &sum
	}
	// Ten terms of magnitude at most 10^6 * 240^3 at each
	// of at most 240^2 points give less than 8*10^18 in all.
	if x1 < 240 && y1 < 240 {
		x, y := shortCI(x0, x1), shortCI(y0, y1)
		var z int64
		for k, i := 0, 0; k <= 3; k++ {
			for j := 0; j <= k; j++ {
				z += c[i] * x[k-j] * y[j]
				i++
			}
		}
		return big.NewInt(z)
	}
	var x, y [4]big.Int
	momentsCI(&x, x0, x1)
	momentsCI(&y, y0, y1)
	for k, i := 0, 0; k <= 3; k++ {
		for j := 0; j <= k; j++ {
			if c[i] != 0 {
				t.SetInt64(c[i])
				t.Mul(&t, &x[k-j]).Mul(&t, &y[j])
				sum.Add(&sum, &t)
			}
			i++
		}
	}
	return &sum
}

// Twelve times the discrete primitive in y, evaluated at t, sums
// columns 0 <= y < t. Shift x to the start of one piece with Pascal
// additions. Raw coefficients are at most 2*10^7 and shifted ones
// at most 8*2*10^7*(1+10^15)^3. All receivers are fresh per piece.
func weightsCI(c [10]int64, start int64) (out [15]*big.Int) {
	raw := [15]int64{
		2: 12*c[0] - 6*c[2] + 2*c[5], 4: 12*c[1] - 6*c[4] + 2*c[8],
		7: 12*c[3] - 6*c[7], 11: 12 * c[6],
		5: 6*(c[2]-c[5]) + 3*c[9], 8: 6 * (c[4] - c[8]), 12: 6 * c[7],
		9: 4*c[5] - 6*c[9], 13: 4 * c[8], 14: 3 * c[9],
	}
	var data [15]big.Int
	for i, v := range raw {
		out[i] = data[i].SetInt64(v)
	}
	if start != 0 {
		var s, t big.Int
		s.SetInt64(start)
		for _, row := range [][]int{{2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
			for first := len(row) - 2; first >= 0; first-- {
				for j := first; j+1 < len(row); j++ {
					a, b := out[row[j]], out[row[j+1]]
					if b.Sign() != 0 {
						a.Add(a, t.Mul(b, &s))
					}
				}
			}
		}
	}
	return
}

// The real bounds overlap here. Rounding may leave zero valid rows,
// in which case both primitive arguments coincide. The arguments are
// floor(upper)+1 and -floor(upper bound on -y), both in [0,height].
func pieceCI(e edgeCI, lower bool, start, end int64, c [10]int64, fourth Quartic) *big.Int {
	if e.a == 0 { // Only the two integral box boundaries are horizontal.
		last := e.b.Int64()
		if lower {
			last = -last - 1
		}
		return boxCI(start, end-1, 0, last, c)
	}
	n := end - start
	var b, tmp, r big.Int
	b.Mul(b.SetInt64(e.a), tmp.SetInt64(start))
	b.Add(&b, e.b)
	a, d := e.a, e.d
	if lower {
		a = -a
		b.Sub(tmp.SetInt64(d-1), &b)
	} else {
		b.Add(&b, tmp.SetInt64(d))
	}
	// One division tests a constant floor over the full piece.
	if n == 1 || absCI(a) < d {
		var z big.Int
		z.DivMod(&b, tmp.SetInt64(d), &r)
		room := r.Int64()
		if a > 0 {
			room = d - 1 - room
		}
		if n-1 <= room/absCI(a) {
			return boxCI(start, end-1, 0, z.Int64()-1, c)
		}
	}
	// |b| <= |W| + |a|*start + d <= 2*10^30 + 10^15.
	value := fourth(n, a, &b, d, weightsCI(c, start))
	return new(big.Int).Quo(value, tmp.SetInt64(12))
}

// Tiny grids fit native arithmetic. A side is at most 8, so |lhs|
// is at most 14*10^15 and the total costs at most 64*10^7*7^3.
func tinyCI(width, height int64, rules []Rule, c [10]int64) *big.Int {
	var sum int64
	for x := int64(0); x < width; x++ {
	next:
		for y := int64(0); y < height; y++ {
			for _, r := range rules {
				if r.W.BitLen() > 60 {
					if r.W.Sign() < 0 {
						return new(big.Int)
					}
				} else if r.U*x+r.V*y > r.W.Int64() {
					continue next
				}
			}
			sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
		}
	}
	return big.NewInt(sum)
}

func gridCI(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	if width == 0 || height == 0 || c == [10]int64{} {
		return new(big.Int)
	}
	if len(rules) == 0 {
		return boxCI(0, width-1, 0, height-1, c)
	}
	if width <= 8 && height <= 8 {
		return tinyCI(width, height, rules, c)
	}
	transpose := width > height
	if transpose {
		width, height = height, width
		c[1], c[2], c[3], c[5] = c[2], c[1], c[5], c[3]
		c[6], c[9], c[7], c[8] = c[9], c[6], c[8], c[7]
	}
	lo, hi, low, high := int64(0), width-1, int64(0), height-1
	var w workCI
	var zero, top, base big.Int
	origin := lineCI(0, &zero, 1)
	// The two chains grow from opposite ends. Reserve one cap per side.
	var rows [50]edgeCI
	up, first := rows[:0], len(rows)
	for _, r := range rules {
		u, v := r.U, r.V
		if transpose {
			u, v = v, u
		}
		if width == 1 {
			u = 0
		}
		switch {
		case v == 0:
			lo, hi = w.clipCI(lineCI(-u, r.W, 1), origin, 1, lo, hi)
		case u == 0:
			low, high = w.clipCI(lineCI(-v, r.W, 1), origin, 1, low, high)
		case v > 0:
			up = append(up, lineCI(-u, r.W, v))
		default:
			first--
			rows[first] = lineCI(-u, r.W, -v)
		}
		if lo > hi || low > high {
			return new(big.Int)
		}
	}
	if len(up) == 0 && first == len(rows) {
		return boxCI(lo, hi, low, high, c)
	}
	first--
	rows[first] = lineCI(0, base.SetInt64(-low), 1)
	up = w.chainCI(append(up, lineCI(0, top.SetInt64(high), 1)), lo, hi)
	down := w.chainCI(rows[first:], lo, hi)
	lo, hi = w.spanCI(up, down, lo, hi)
	var sum big.Int
	if lo > hi {
		return &sum
	}
	// Integrate independently so changes on either chain never
	// split the other. At most len(rules)+2 calls to fourth.
	for side, chain := range [][]edgeCI{up, down} {
		end := hi + 1
		for i := len(chain) - 1; i >= 0 && end > lo; i-- {
			start := max(chain[i].start, lo)
			if start >= end {
				continue
			}
			part := pieceCI(chain[i], side == 1, start, end, c, fourth)
			if side == 1 {
				sum.Sub(&sum, part)
			} else {
				sum.Add(&sum, part)
			}
			end = start
		}
	}
	return &sum
}
