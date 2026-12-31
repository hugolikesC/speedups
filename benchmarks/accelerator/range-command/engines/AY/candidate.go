package engine

import (
	"math/big"
	"math/bits"
)

// During expression expansion each exponent occupies four bits. Adding
// exponent vectors cannot carry since the total degree is at most nine.
// Each call returns independently owned coefficients, even for a shared Expr.
type polynomial map[uint32]*big.Int

func expand(e *Expr) polynomial {
	switch e.Op {
	case "int":
		return polynomial{0: big.NewInt(e.Value)}
	case "var":
		return polynomial{uint32(1) << (4 * e.Index): big.NewInt(1)}
	}
	p, q := expand(e.L), expand(e.R)
	if e.Op != "*" {
		for key, v := range q {
			if e.Op == "-" {
				v.Neg(v)
			}
			if u := p[key]; u != nil {
				u.Add(u, v)
			} else {
				p[key] = v
			}
		}
		return p
	}
	if len(q) == 1 && q[0] != nil {
		p, q = q, p
	}
	if len(p) == 1 && p[0] != nil {
		for _, v := range q {
			v.Mul(v, p[0])
		}
		return q
	}
	out := make(polynomial)
	var tmp big.Int
	for i, u := range p {
		for j, v := range q {
			if z := out[i+j]; z != nil {
				z.Add(z, tmp.Mul(u, v))
			} else {
				out[i+j] = new(big.Int).Mul(u, v)
			}
		}
	}
	return out
}

// Separator i is bit i + e[0] + ... + e[i]. Degree plus dimension
// never exceeds ten, so an entire monomial fits in a ten-bit address.
// Different elimination stages have different numbers of separators.
type grid struct {
	cell            [1024]*big.Int
	live            [16]uint64
	groups          uint16
	factor, scratch big.Int
}

type term struct {
	parent, power int
	value         *big.Int
}

func (g *grid) add(key int, v *big.Int, multiplier int64) {
	if multiplier == 0 {
		return
	}
	dst := g.cell[key]
	if dst == nil {
		dst = new(big.Int)
		g.cell[key] = dst
		g.live[key>>6] |= uint64(1) << (key & 63)
		g.groups |= uint16(1) << (key >> 6)
	}
	switch multiplier {
	case 1:
		dst.Add(dst, v)
	case -1:
		dst.Sub(dst, v)
	default:
		g.factor.SetInt64(multiplier)
		if dst.Sign() == 0 {
			dst.Mul(v, &g.factor)
		} else {
			dst.Add(dst, g.scratch.Mul(v, &g.factor))
		}
	}
}

// Multiply by the affine stop in place. Increasing exponent i shifts
// separator i and every later bit left one place. Those destinations
// are strictly larger, so descending traversal never processes them twice.
func (g *grid) multiply(row []int64, offset *big.Int) {
	if len(row) == 1 {
		if v := g.cell[0]; v != nil && row[0] != 1 {
			v.Mul(v, offset)
		}
		return
	}
	for groups := g.groups; groups != 0; {
		w := bits.Len16(groups) - 1
		groups ^= uint16(1) << w
		for live := g.live[w]; live != 0; {
			bit := bits.Len64(live) - 1
			live ^= uint64(1) << bit
			key := 64*w + bit
			v := g.cell[key]
			if v.Sign() == 0 {
				continue
			}
			suffix := key
			for _, coefficient := range row[1:] {
				if coefficient != 0 {
					g.add(key+suffix, v, coefficient)
				}
				suffix &= suffix - 1
			}
			if row[0] != 1 {
				v.Mul(v, offset)
			}
		}
	}
}

// Peel the last separator. Its gap from the preceding bit is the
// exponent to sum in the next round. All old cells remain privately owned.
func (g *grid) collect(dst []term) []term {
	for g.groups != 0 {
		w := bits.TrailingZeros16(g.groups)
		g.groups &= g.groups - 1
		for live := g.live[w]; live != 0; live &= live - 1 {
			key := 64*w + bits.TrailingZeros64(live)
			if v := g.cell[key]; v.Sign() != 0 {
				high := bits.Len(uint(key)) - 1
				parent := key ^ (1 << high)
				dst = append(dst, term{parent, high - bits.Len(uint(parent)), v})
			}
		}
		g.live[w] = 0
	}
	return dst
}

// sums[p][k-1] is 2520 times the coefficient of b^k in the sum of
// x^p for 0 <= x < b. Differentiating the unit forward difference gives
// S'_p = p*S_(p-1) + constant. S_p(1)=0 for p>0 fixes the linear term.
// The falling factorial basis gives denominators dividing lcm(1,...,10).
// Row p has absolute sum at most p times the previous row's absolute
// sum. Thus even a product before division fits within 2520*9! < 2^30.
type powerTable [10][10]int64

func (s *powerTable) extend(p int) {
	for k := 1; k <= p; k++ {
		v := int64(p) * s[p-1][k-1] / int64(k+1)
		s[p][k] = v
		s[p][0] -= v
	}
}

func Solve(bounds [][]int64, expr *Expr) *big.Int {
	for _, row := range bounds {
		if row[0] == 0 {
			empty := true
			for _, v := range row[1:] {
				if v != 0 {
					empty = false
					break
				}
			}
			if empty {
				return new(big.Int)
			}
		}
	}

	d := len(bounds)
	input := expand(expr)
	var small [16]term
	work := small[:0]
	for code, v := range input {
		if v.Sign() == 0 {
			continue
		}
		mask, pos := 0, 0
		for i := 0; i < d-1; i++ {
			pos += int(code & 15)
			mask |= 1 << pos
			pos++
			code >>= 4
		}
		work = append(work, term{mask, int(code), v})
	}

	var g grid
	var sums powerTable
	var offset big.Int
	sums[0][0] = 2520
	built := 0
	denominator := int64(1)
	scales := [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520}
	for j := d - 1; j >= 0; j-- {
		if len(work) == 0 {
			return new(big.Int)
		}
		if j == 0 && bounds[0][0] == 1 {
			// At x=0 only the constant coefficient survives.
			for _, t := range work {
				if t.power == 0 {
					return t.value.Quo(t.value, big.NewInt(denominator))
				}
			}
			return new(big.Int)
		}
		offset.SetInt64(bounds[j][0])
		maxPower := 0
		for _, t := range work {
			if t.power > maxPower {
				maxPower = t.power
			}
		}
		for built < maxPower {
			built++
			sums.extend(built)
		}
		// This product is bounded by 2520^5, below 2^57.
		scale := scales[maxPower]
		denominator *= scale
		divide := int64(2520) / scale
		// Horner substitution of the stop. Every power sum has zero
		// constant term, so each coefficient insertion precedes one multiply.
		for k := maxPower; k >= 0; k-- {
			for _, t := range work {
				if a := sums[t.power][k]; a != 0 {
					g.add(t.parent, t.value, a/divide)
				}
			}
			g.multiply(bounds[j], &offset)
		}
		if j > 0 {
			work = g.collect(work[:0])
		}
	}
	result := g.cell[0]
	if result == nil {
		return new(big.Int)
	}
	if denominator != 1 {
		result.Quo(result, big.NewInt(denominator))
	}
	return result
}
