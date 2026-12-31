package engine

import "math/big"

// The low nibble is the innermost remaining exponent. The degree bound
// keeps every exponent below 16, so key addition multiplies monomials.
type poly map[uint32]*big.Int

// take consumes an independently owned coefficient.
func (p poly) take(k uint32, x *big.Int) {
	if x.Sign() == 0 {
		return
	}
	if current := p[k]; current != nil {
		current.Add(current, x)
		if current.Sign() == 0 {
			delete(p, k)
		}
	} else {
		p[k] = x
	}
}

// addProduct borrows both operands and never stores the scratch integer.
func (p poly) addProduct(k uint32, x, y, scratch *big.Int) {
	if current := p[k]; current != nil {
		current.Add(current, scratch.Mul(x, y))
		if current.Sign() == 0 {
			delete(p, k)
		}
	} else {
		p[k] = new(big.Int).Mul(x, y)
	}
}

func expand(e *Expr, d int, zeros uint32) poly {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return poly{}
		}
		return poly{0: big.NewInt(e.Value)}
	case "var":
		key := uint32(1) << (4 * (d - 1 - e.Index))
		if zeros&key != 0 {
			return poly{}
		}
		return poly{key: big.NewInt(1)}
	}
	a := expand(e.L, d, zeros)
	if e.Op == "*" && len(a) == 0 {
		return a
	}
	b := expand(e.R, d, zeros)
	if e.Op != "*" {
		for key, v := range b {
			if e.Op == "-" {
				v.Neg(v)
			}
			a.take(key, v)
		}
		return a
	}
	if len(a) > len(b) {
		a, b = b, a
	}
	if len(a) == 0 {
		return a
	}
	product := make(poly, len(b))
	var scratch big.Int
	for ka, x := range a {
		for kb, y := range b {
			if len(a) == 1 {
				product[ka+kb] = y.Mul(y, x)
			} else {
				product.addProduct(ka+kb, x, y, &scratch)
			}
		}
	}
	return product
}

// Each row stores a denominator followed by numerator coefficients in
// increasing positive powers. The constant term is zero. For row p,
// subtracting its value at t from its value at t+1 gives t to power p.
type powerTable [10][11]int64

func powerRules() powerTable {
	return powerTable{
		{1, 1},
		{2, -1, 1},
		{6, 1, -3, 2},
		{4, 0, 1, -2, 1},
		{30, -1, 0, 10, -15, 6},
		{12, 0, -1, 0, 5, -6, 2},
		{42, 1, 0, -7, 0, 21, -21, 6},
		{24, 0, 2, 0, -7, 0, 14, -12, 3},
		{90, -3, 0, 20, 0, -42, 0, 60, -45, 10},
		{20, 0, -3, 0, 10, 0, -14, 0, 15, -10, 2},
	}
}

type fixedSums struct {
	stop   int64
	values [10]*big.Int
}

// Evaluate each required power sum once for a constant stop. The result
// is borrowed and must never be used as an arithmetic destination.
func (f *fixedSums) get(p int, rules *powerTable) *big.Int {
	if v := f.values[p]; v != nil {
		return v
	}
	if p == 0 {
		f.values[0] = big.NewInt(f.stop)
		return f.values[0]
	}
	row := &rules[p]
	b := big.NewInt(f.stop)
	v := big.NewInt(row[p+1])
	var small big.Int
	for j := p; j > 0; j-- {
		v.Mul(v, b)
		if row[j] != 0 {
			v.Add(v, small.SetInt64(row[j]))
		}
	}
	v.Mul(v, b)
	v.Quo(v, small.SetInt64(row[0]))
	f.values[p] = v
	return v
}

func sumFixed(p poly, f *fixedSums, rules *powerTable) poly {
	out := make(poly, len(p))
	for k, v := range p {
		if f.stop != 1 {
			v.Mul(v, f.get(int(k&15), rules))
		}
		// Variables on singleton axes were replaced by zero in expand.
		out.take(k>>4, v)
	}
	return out
}

type factor struct {
	key   uint32
	value int64
}

type axis struct {
	parts    [5]factor
	count    int
	constant int64
}

// Multiply by a stop and reuse the consumed coefficients for its first term.
// The optional shift removes an unused axis without an intermediate copy.
func timesStop(p poly, parts []factor, shift uint) poly {
	out := make(poly, len(p))
	first := parts[0]
	var multiplier, scratch big.Int
	for key, v := range p {
		key >>= shift
		for _, t := range parts[1:] {
			out.addProduct(key+t.key, v, multiplier.SetInt64(t.value), &scratch)
		}
		if first.value != 1 {
			v.Mul(v, multiplier.SetInt64(first.value))
		}
		out.take(key+first.key, v)
	}
	return out
}

// For each power of the bound collect contributions from every exponent
// of the current index. One Horner chain then substitutes the affine stop.
func sumAffine(p poly, parts []factor, rules *powerTable) (poly, int64) {
	maxPower := 0
	for k := range p {
		if e := int(k & 15); e > maxPower {
			maxPower = e
		}
	}
	if maxPower == 0 {
		return timesStop(p, parts, 4), 1
	}
	// Prefix least common multiples of the power rule denominators.
	scale := [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520}[maxPower]
	acc := make(poly)
	var weight, scratch big.Int
	for j := maxPower + 1; j >= 1; j-- {
		for key, v := range p {
			row := &rules[key&15]
			if c := row[j]; c != 0 {
				w := c * (scale / row[0])
				acc.addProduct(key>>4, v, weight.SetInt64(w), &scratch)
			}
		}
		acc = timesStop(acc, parts, 0)
	}
	return acc, scale
}

// Solve sums the expression from the innermost loop outward.
func Solve(bounds [][]int64, expr *Expr) *big.Int {
	d := len(bounds)
	var axes [5]axis
	var zeros uint32
	for i, row := range bounds {
		a := &axes[i]
		for j, c := range row {
			if c == 0 || (j > 0 && axes[j-1].constant == 1) {
				continue
			}
			var key uint32
			if j > 0 {
				key = 1 << (4 * (i - j))
			}
			a.parts[a.count] = factor{key, c}
			a.count++
		}
		if a.count == 0 {
			return new(big.Int)
		}
		if a.count == 1 && a.parts[0].key == 0 {
			a.constant = a.parts[0].value
			if a.constant == 1 {
				zeros |= 1 << (4 * (d - 1 - i))
			}
		}
	}

	p := expand(expr, d, zeros)
	rules := powerRules()
	var fixed fixedSums
	denominator := int64(1)
	for i := d - 1; i >= 0; i-- {
		if len(p) == 0 {
			return new(big.Int)
		}
		a := &axes[i]
		if a.constant != 0 {
			if fixed.stop != a.constant {
				fixed = fixedSums{stop: a.constant}
			}
			p = sumFixed(p, &fixed, &rules)
		} else {
			var scale int64
			p, scale = sumAffine(p, a.parts[:a.count], &rules)
			// At most four dependent axes. Even 2520^4 fits in int64.
			denominator *= scale
		}
	}
	total := p[0]
	if total == nil {
		return new(big.Int)
	}
	if denominator != 1 {
		total.Quo(total, big.NewInt(denominator))
	}
	return total
}
