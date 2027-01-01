package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Both upper bounds on y and upper bounds on -y are lower envelopes
// of rational lines (a*x+b)/d. A line owns integer columns from start
// until the next line's start, with ties given to the lower slope.
type edgeV struct {
	a, d, start int64
	b           *big.Int
	small       bool
}

func lineV(a int64, b *big.Int, d int64) edgeV {
	small := a >= -1<<30 && a <= 1<<30 && d <= 1<<30 && b.BitLen() <= 30
	return edgeV{a, d, 0, b, small}
}

// Exact descending slope order. The high word of the unsigned product
// needs a correction of -d for each negative multiplicand. The resulting
// signed products fit 128 bits since their magnitudes are at most 10^30.
func slopeV(p, q edgeV) int {
	ph, pl := bits.Mul64(uint64(p.a), uint64(q.d))
	qh, ql := bits.Mul64(uint64(q.a), uint64(p.d))
	if p.a < 0 {
		ph -= uint64(q.d)
	}
	if q.a < 0 {
		qh -= uint64(p.d)
	}
	if int64(ph) > int64(qh) || ph == qh && pl > ql {
		return -1
	}
	if ph == qh && pl == ql {
		return 0
	}
	return 1
}

const farV int64 = 1 << 60

func floorV(a, b int64) int64 {
	q := a / b
	if a%b < 0 {
		q--
	}
	return q
}

// This quotient is used only as a cut on a grid of width <=10^15.
// Saturation outside the grid also makes negation safe.
func boundV(a, b *big.Int) int64 {
	if a.BitLen() <= 60 && b.IsInt64() {
		return floorV(a.Int64(), b.Int64())
	}
	var q big.Int
	q.Div(a, b)
	if q.BitLen() > 60 {
		return int64(q.Sign()) * farV
	}
	return q.Int64()
}

// Reuse wide scratch words across intersections in this call only.
type cutsV struct{ m, w, tmp big.Int }

// The inclusive x interval where p + sign*q >= 0. All four products
// in the small path have magnitude <=2^60, hence sums fit int64.
func (s *cutsV) intervalV(p, q edgeV, sign int64) (int64, int64) {
	k := sign * p.d
	if p.small && q.small {
		m := p.a*q.d + q.a*k
		w := p.b.Int64()*q.d + q.b.Int64()*k
		if m > 0 {
			return -floorV(w, m), farV
		}
		if m < 0 {
			return -farV, floorV(w, -m)
		}
		if w < 0 {
			return farV, -farV
		}
	} else {
		s.m.Mul(big.NewInt(p.a), big.NewInt(q.d))
		s.m.Add(&s.m, s.tmp.Mul(big.NewInt(q.a), big.NewInt(k)))
		s.w.Mul(p.b, big.NewInt(q.d))
		s.w.Add(&s.w, s.tmp.Mul(q.b, big.NewInt(k)))
		if s.m.Sign() > 0 {
			return -boundV(&s.w, &s.m), farV
		}
		if s.m.Sign() < 0 {
			return -farV, boundV(&s.w, s.m.Neg(&s.m))
		}
		if s.w.Sign() < 0 {
			return farV, -farV
		}
	}
	return -farV, farV
}

// A new line can only beat a suffix of the current envelope. Each
// earlier line is popped at most once, including dominated parallels.
func (s *cutsV) hullV(lines []edgeV, lo, hi int64) []edgeV {
	slices.SortFunc(lines, slopeV)
	hull := lines[:0]
nextV:
	for _, line := range lines {
		line.start = lo
		for len(hull) > 0 {
			last := hull[len(hull)-1]
			start, _ := s.intervalV(last, line, -1)
			if start > hi {
				continue nextV
			}
			if start > last.start {
				line.start = start
				break
			}
			hull = hull[:len(hull)-1]
		}
		hull = append(hull, line)
	}
	return hull
}

// Every upper/lower pair gives a necessary bound on x. Pairs active
// together suffice since at each integer x one such pair is tightest.
// Thus one merge clips the domain without fragmenting either edge.
func (s *cutsV) clipV(up, down []edgeV, lo, hi int64) (int64, int64) {
	i, j := 0, 0
	for {
		l, r := s.intervalV(up[i], down[j], 1)
		lo, hi = max(lo, l), min(hi, r)
		a, b := farV, farV
		if i+1 < len(up) {
			a = up[i+1].start
		}
		if j+1 < len(down) {
			b = down[j+1].start
		}
		if lo > hi || min(a, b) > hi {
			return lo, hi
		}
		if a <= b {
			i++
		}
		if b <= a {
			j++
		}
	}
}

// Twelve times the sum of the input cost on 0<=y<t. Each unshifted
// coefficient has magnitude <=20 million. No pure x terms are needed.
func primitiveV(c [10]int64) (w [15]*big.Int) {
	values := [15]int64{
		2: 12*c[0] - 6*c[2] + 2*c[5], 4: 12*c[1] - 6*c[4] + 2*c[8],
		5: 6*c[2] - 6*c[5] + 3*c[9], 7: 12*c[3] - 6*c[7],
		8: 6*c[4] - 6*c[8], 9: 4*c[5] - 6*c[9],
		11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9],
	}
	var coefficients [15]big.Int
	for k, v := range values {
		w[k] = coefficients[k].SetInt64(v)
	}
	return
}

// Shift x to first+j by triangular additions within each power of t.
// With first<=10^15 and x degree <=3 the results are below 10^54.
// Copy only changed integers, leaving all earlier callback data intact.
func shiftV(w [15]*big.Int, first int64) [15]*big.Int {
	if first == 0 {
		return w
	}
	original := w
	step := big.NewInt(first)
	var tmp big.Int
	addV := func(i, j int) {
		if w[j].Sign() == 0 {
			return
		}
		if w[i] == original[i] {
			w[i] = new(big.Int).Set(w[i])
		}
		w[i].Add(w[i], tmp.Mul(step, w[j]))
	}
	addV(7, 11)
	addV(4, 7)
	addV(7, 11)
	addV(2, 4)
	addV(4, 7)
	addV(7, 11)
	addV(8, 12)
	addV(5, 8)
	addV(8, 12)
	addV(9, 13)
	return w
}

// At fixed t the primitive divided by t is A+B*j+C*j²+D*j³.
// Its sum is n*A + T*(B+(2*n-1)*C/3+T*D), T=n*(n-1)/2.
// C is divisible by three even after the shift.
func flatV(n, t int64, w [15]*big.Int) *big.Int {
	out := new(big.Int)
	if t == 0 {
		return out
	}
	level, count := big.NewInt(t), big.NewInt(n)
	out.Set(w[14])
	for _, i := range [...]int{9, 5, 2} {
		out.Mul(out, level).Add(out, w[i])
	}
	out.Mul(out, count)
	if n > 1 {
		var tri, p, q big.Int
		tri.Mul(count, big.NewInt(n-1)).Rsh(&tri, 1)
		p.Mul(w[13], level).Add(&p, w[8])
		p.Mul(&p, level).Add(&p, w[4])
		q.Mul(w[12], level).Add(&q, w[7])
		q.Mul(&q, big.NewInt(2*n-1)).Quo(&q, big.NewInt(3))
		p.Add(&p, &q)
		p.Add(&p, q.Mul(&tri, w[11]))
		out.Add(out, q.Mul(&p, &tri))
	}
	return out.Mul(out, level)
}

// For U and B the bounds are -B <= y <= U. Add the prefix through
// floor(U) and subtract the prefix before ceil(-B). If U+B>=0 but
// there is no integer in the slice, those exclusive endpoints agree.
func integrateV(total *big.Int, lines []edgeV, lo, hi int64, upper bool, w [15]*big.Int, fourth Quartic) {
	for i, l := range lines {
		first, last := max(lo, l.start), hi
		if i+1 < len(lines) {
			last = min(last, lines[i+1].start-1)
		}
		if first > last {
			continue
		}
		n := last - first + 1
		var value *big.Int
		if l.a == 0 {
			// Only the grid and axis bounds are horizontal.
			t := -l.b.Int64()
			if upper {
				t = 1 + l.b.Int64()
			}
			if t == 0 {
				continue
			}
			value = flatV(n, t, shiftV(w, first))
		} else {
			// After translation |b| <= 2*10^30+10^15. Upper adds
			// one to the floor. Lower uses ceil(-z/d)=floor((d-1-z)/d).
			b := big.NewInt(l.a)
			b.Mul(b, big.NewInt(first)).Add(b, l.b)
			a := l.a
			if upper {
				b.Add(b, big.NewInt(l.d))
			} else {
				a = -a
				b.Sub(big.NewInt(l.d-1), b)
			}
			weights := shiftV(w, first)
			if n == 1 {
				value = flatV(1, boundV(b, big.NewInt(l.d)), weights)
			} else {
				value = fourth(n, a, b, l.d, weights)
			}
		}
		if upper {
			total.Add(total, value)
		} else {
			total.Sub(total, value)
		}
	}
}

func gridV(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	total := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return total
	}
	// On at most eight rows and columns, skip all setup. Each
	// rule's left side fits within 14*10^15. The absolute cost
	// is bounded by 64*10*7^3*10^6 over the entire grid.
	if width <= 8 && height <= 8 {
		var sum int64
		for x := int64(0); x < width; x++ {
		nextV:
			for y := int64(0); y < height; y++ {
				for _, r := range rules {
					if r.W.IsInt64() {
						if r.U*x+r.V*y > r.W.Int64() {
							continue nextV
						}
					} else if r.W.Sign() < 0 {
						return total
					}
				}
				sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			}
		}
		return total.SetInt64(sum)
	}
	lo, hi, bottom, top := int64(0), width-1, int64(0), height-1
	preference, mixed := 0, 0
	for _, r := range rules {
		u, v := r.U, r.V
		switch {
		case u == 0 && v == 0:
			if r.W.Sign() < 0 {
				return total
			}
		case u == 0 || v == 0:
			left, right := &lo, &hi
			if u == 0 {
				u, left, right = v, &bottom, &top
			}
			if u > 0 {
				*right = min(*right, boundV(r.W, big.NewInt(u)))
			} else {
				*left = max(*left, -boundV(r.W, big.NewInt(-u)))
			}
		default:
			mixed++
			if v%u == 0 {
				preference++
			}
			if u%v == 0 {
				preference--
			}
		}
	}
	if lo > hi || bottom > top {
		return total
	}
	// Prefer the orientation with more integral slopes, then fewer columns.
	swap := hi != lo && (top == bottom || preference > 0 || preference == 0 && top-bottom < hi-lo)
	if swap {
		lo, hi, bottom, top = bottom, top, lo, hi
		c[1], c[2], c[3], c[5] = c[2], c[1], c[5], c[3]
		c[6], c[7], c[8], c[9] = c[9], c[8], c[7], c[6]
	}
	if mixed == 0 {
		shifted := shiftV(primitiveV(c), lo)
		n := hi - lo + 1
		total = flatV(n, top+1, shifted)
		if bottom > 0 {
			total.Sub(total, flatV(n, bottom, shifted))
		}
		return total.Quo(total, big.NewInt(12))
	}
	up, down := make([]edgeV, 1, mixed+1), make([]edgeV, 1, mixed+1)
	up[0], down[0] = lineV(0, big.NewInt(top), 1), lineV(0, big.NewInt(-bottom), 1)
	for _, r := range rules {
		u, v := r.U, r.V
		if u == 0 || v == 0 {
			continue
		}
		if swap {
			u, v = v, u
		}
		if v > 0 {
			up = append(up, lineV(-u, r.W, v))
		} else {
			down = append(down, lineV(-u, r.W, -v))
		}
	}
	var scratch cutsV
	up, down = scratch.hullV(up, lo, hi), scratch.hullV(down, lo, hi)
	lo, hi = scratch.clipV(up, down, lo, hi)
	if lo > hi {
		return total
	}
	weights := primitiveV(c)
	integrateV(total, up, lo, hi, true, weights, fourth)
	integrateV(total, down, lo, hi, false, weights, fourth)
	return total.Quo(total, big.NewInt(12))
}
