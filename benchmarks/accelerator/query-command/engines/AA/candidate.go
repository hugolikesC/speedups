package engine

import (
	"math/big"
	"sort"
)

// A wide value is immutable and lies outside the int64 range.
// Narrowing after cancellation makes zero and one cheap to recognize.
type amount struct {
	n    int64
	wide *big.Int
}

func narrowAmount(z *big.Int) amount {
	if z.IsInt64() {
		return amount{n: z.Int64()}
	}
	return amount{wide: z}
}

func (x amount) ref(tmp *big.Int) *big.Int {
	if x.wide != nil {
		return x.wide
	}
	return tmp.SetInt64(x.n)
}

func (x amount) zero() bool {
	return x.n == 0 && x.wide == nil
}

func (x amount) add(y amount) amount {
	if x.wide == nil && y.wide == nil {
		s := x.n + y.n
		if (x.n^s)&(y.n^s) >= 0 {
			return amount{n: s}
		}
	}
	if x.zero() {
		return y
	}
	if y.zero() {
		return x
	}
	var a, b big.Int
	return narrowAmount(new(big.Int).Add(x.ref(&a), y.ref(&b)))
}

func (x amount) minus(y amount) amount {
	if x.wide == nil && y.wide == nil {
		s := x.n - y.n
		if (x.n^y.n)&(x.n^s) >= 0 {
			return amount{n: s}
		}
	}
	if y.zero() {
		return x
	}
	var a, b big.Int
	return narrowAmount(new(big.Int).Sub(x.ref(&a), y.ref(&b)))
}

func (x amount) times(y amount) amount {
	if x.wide == nil {
		switch x.n {
		case 0:
			return amount{}
		case 1:
			return y
		case -1:
			// Avoid the minimum integer divided by -1 in the check below.
			return (amount{}).minus(y)
		}
	}
	if y.wide == nil {
		if y.n == 0 {
			return amount{}
		}
		if y.n == 1 {
			return x
		}
		if x.wide == nil {
			p := x.n * y.n
			if (int64(int32(x.n)) == x.n && int64(int32(y.n)) == y.n) || p/x.n == y.n {
				return amount{n: p}
			}
		}
	}
	var a, b big.Int
	return narrowAmount(new(big.Int).Mul(x.ref(&a), y.ref(&b)))
}

func raisedAmount(base int64, exponent uint32) amount {
	x := amount{n: base}
	if exponent == 1 {
		return x
	}
	out := amount{n: 1}
	for exponent != 0 {
		if exponent&1 != 0 {
			out = out.times(x)
		}
		exponent >>= 1
		if exponent != 0 {
			x = x.times(x)
		}
	}
	return out
}

// A product contains at most 48 leaves. Each field's exponent therefore
// fits six bits, and adding two packed words cannot carry between fields.
type exactTerm struct {
	coeff  amount
	powers [8]uint32
}

func expandTerms(e *Expr, tables [][]Row) []exactTerm {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return []exactTerm{{coeff: amount{n: e.Value}}}
	case "col":
		if len(tables[e.Table]) == 1 {
			v := tables[e.Table][0][e.Field]
			if v == 0 {
				return nil
			}
			return []exactTerm{{coeff: amount{n: v}}}
		}
		t := exactTerm{coeff: amount{n: 1}}
		t.powers[e.Table] = 1 << (6 * e.Field)
		return []exactTerm{t}
	}
	a := expandTerms(e.L, tables)
	if e.Op == "*" && len(a) == 0 {
		return nil
	}
	b := expandTerms(e.R, tables)
	if e.Op != "*" {
		if e.Op == "-" {
			for i := range b {
				b[i].coeff = (amount{}).minus(b[i].coeff)
			}
		}
		return append(a, b...)
	}
	if len(b) == 0 {
		return nil
	}
	if len(a) > len(b) {
		a, b = b, a
	}
	if len(a) == 1 {
		for j := range b {
			b[j].coeff = b[j].coeff.times(a[0].coeff)
			for i := range tables {
				b[j].powers[i] += a[0].powers[i]
			}
		}
		return b
	}
	out := make([]exactTerm, 0, len(a)*len(b))
	for _, l := range a {
		for _, r := range b {
			t := exactTerm{coeff: l.coeff.times(r.coeff)}
			for i := range tables {
				t.powers[i] = l.powers[i] + r.powers[i]
			}
			out = append(out, t)
		}
	}
	return out
}

func collectTerms(terms []exactTerm) []exactTerm {
	if len(terms) <= 1 {
		return terms
	}
	seen := make(map[[8]uint32]int, len(terms))
	distinct := terms[:0]
	for _, t := range terms {
		if i, ok := seen[t.powers]; ok {
			distinct[i].coeff = distinct[i].coeff.add(t.coeff)
		} else {
			seen[t.powers] = len(distinct)
			distinct = append(distinct, t)
		}
	}
	out := distinct[:0]
	for _, t := range distinct {
		if !t.coeff.zero() {
			out = append(out, t)
		}
	}
	return out
}

// A projection specifies exactly which local powers and child projections
// a term needs. IDs are local to a node and range from 0 through 63.
type projectionSpec struct {
	power uint32
	deps  [8]uint8
}

type projectionSlot struct {
	spec  projectionSpec
	uses  int
	cache []amount
}

type exactNode struct {
	rows  []Row
	child []*exactNode
	op    string
	bins  []uint16
	take  []uint16
	width int
	ids   [64]uint8
	slots []projectionSlot
}

// Build a single layout for every projection of this edge. Bucket zero
// denotes a missing key or an empty prefix. A root has one scalar bucket.
// Return false when no pair satisfies this edge.
func (p *exactNode) layout(parents []Row, e Edge) bool {
	rows := p.rows
	bins := make([]uint16, len(rows))
	take := make([]uint16, len(parents))
	possible, unrestricted := false, true
	var count int
	if e.Op == "==" || e.Op == "!=" {
		ids := make(map[int64]uint16, len(rows))
		for i := range rows {
			key := rows[i][e.Right]
			id := ids[key]
			if id == 0 {
				id = uint16(len(ids) + 1)
				ids[key] = id
			}
			bins[i] = id
		}
		count = len(ids)
		for i := range parents {
			id := ids[parents[i][e.Left]]
			take[i] = id
			if e.Op == "==" {
				possible = possible || id != 0
				unrestricted = unrestricted && count == 1 && id != 0
			} else {
				possible = possible || count > 1 || id == 0
				unrestricted = unrestricted && id == 0
			}
		}
	} else {
		// Reverse both sides for parent < child or parent <= child.
		// Keys and inclusive cutoffs are within +/- 1,000,001.
		sign, inclusive := 1, 0
		if e.Op == "<" || e.Op == "<=" {
			sign = -1
		}
		if e.Op == "<=" || e.Op == ">=" {
			inclusive = 1
		}
		keys := make([]int, len(rows))
		for i := range rows {
			keys[i] = sign * int(rows[i][e.Right])
		}
		sort.Ints(keys)
		for _, k := range keys {
			if count == 0 || keys[count-1] != k {
				keys[count] = k
				count++
			}
		}
		keys = keys[:count]
		for i := range rows {
			key := sign * int(rows[i][e.Right])
			bins[i] = uint16(sort.SearchInts(keys, key) + 1)
		}
		for i := range parents {
			bound := sign*int(parents[i][e.Left]) + inclusive
			end := sort.SearchInts(keys, bound)
			take[i] = uint16(end)
			possible = possible || end != 0
			unrestricted = unrestricted && end == count
		}
	}
	if possible && !unrestricted {
		p.op, p.bins, p.take, p.width = e.Op, bins, take, count+1
	}
	return possible
}

// Register each distinct projection once. Its dependencies then each
// receive one reference even when several terms share this projection.
func (p *exactNode) register(table int, terms []exactTerm) {
	p.slots = make([]projectionSlot, 0, len(terms))
	seen := make(map[projectionSpec]uint8, len(terms))
	for i := range terms {
		spec := projectionSpec{power: terms[i].powers[table]}
		for j, ch := range p.child {
			spec.deps[j] = ch.ids[i]
		}
		id, ok := seen[spec]
		if !ok {
			id = uint8(len(p.slots))
			seen[spec] = id
			p.slots = append(p.slots, projectionSlot{spec: spec})
			for j, ch := range p.child {
				ch.slots[spec.deps[j]].uses++
			}
		}
		p.ids[i] = id
	}
}

// Returned vectors are read-only. Only an unfinished repeated request
// keeps a reference to its vector after the caller consumes it.
func (p *exactNode) get(id uint8) []amount {
	slot := &p.slots[id]
	values := slot.cache
	if values == nil {
		values = p.evaluate(slot.spec)
	}
	slot.uses--
	if slot.uses == 0 {
		slot.cache = nil
	} else {
		slot.cache = values
	}
	return values
}

type childValues struct {
	values []amount
	take   []uint16
}

// Counts and sums of one field in a leaf are bounded in magnitude by
// 16384 * 1000000. No descendant multiplicity enters this calculation.
func (p *exactNode) simpleLeaf(power uint32, sums []amount) bool {
	var field int
	switch power {
	case 0:
		if p.bins == nil {
			sums[0].n = int64(len(p.rows))
		} else {
			for _, group := range p.bins {
				sums[group].n++
			}
		}
		return true
	case 1:
		field = 0
	case 1 << 6:
		field = 1
	case 1 << 12:
		field = 2
	case 1 << 18:
		field = 3
	default:
		return false
	}
	if p.bins == nil {
		for i := range p.rows {
			sums[0].n += p.rows[i][field]
		}
	} else {
		for i, group := range p.bins {
			sums[group].n += p.rows[i][field]
		}
	}
	return true
}

func (p *exactNode) evaluate(spec projectionSpec) []amount {
	sums := make([]amount, p.width)
	if len(p.child) != 0 || !p.simpleLeaf(spec.power, sums) {
		var links [8]childValues
		for i, ch := range p.child {
			links[i] = childValues{values: ch.get(spec.deps[i]), take: ch.take}
		}
		var fields [4]int
		var exponents [4]uint32
		used := 0
		for f, word := 0, spec.power; word != 0; f, word = f+1, word>>6 {
			if exp := word & 63; exp != 0 {
				fields[used], exponents[used] = f, exp
				used++
			}
		}
		for i := range p.rows {
			value := amount{n: 1}
			if used != 0 {
				row := &p.rows[i]
				value.n = row[fields[0]]
				if exponents[0] != 1 {
					value = raisedAmount(value.n, exponents[0])
				}
				for j := 1; j < used && !value.zero(); j++ {
					value = value.times(raisedAmount(row[fields[j]], exponents[j]))
				}
			}
			for j := range p.child {
				if value.zero() {
					break
				}
				link := &links[j]
				value = value.times(link.values[link.take[i]])
			}
			if !value.zero() {
				group := uint16(0)
				if p.bins != nil {
					group = p.bins[i]
				}
				sums[group] = sums[group].add(value)
			}
		}
	}
	switch p.op {
	case "!=":
		var total amount
		for i := 1; i < len(sums); i++ {
			total = total.add(sums[i])
		}
		for i := range sums {
			sums[i] = total.minus(sums[i])
		}
	case "<", "<=", ">", ">=":
		for i := 2; i < len(sums); i++ {
			sums[i] = sums[i].add(sums[i-1])
		}
	}
	return sums
}

// Solve sums an integer expression over all matching physical selections.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	for _, rows := range tables {
		if len(rows) == 0 {
			return new(big.Int)
		}
	}
	terms := collectTerms(expandTerms(expr, tables))
	if len(terms) == 0 {
		return new(big.Int)
	}

	nodes := make([]exactNode, len(tables))
	roots := make([]*exactNode, 0, len(tables))
	for i, rows := range tables {
		node := &nodes[i]
		node.rows, node.width = rows, 1
		if i > 0 {
			e := edges[i-1]
			if e.Op != "*" {
				parent := &nodes[e.Parent]
				if !node.layout(parent.rows, e) {
					return new(big.Int)
				}
				if node.bins != nil {
					parent.child = append(parent.child, node)
					continue
				}
			}
		}
		roots = append(roots, node)
	}
	for i := len(nodes) - 1; i >= 0; i-- {
		nodes[i].register(i, terms)
	}
	for _, root := range roots {
		for i := range terms {
			root.slots[root.ids[i]].uses++
		}
	}
	var total amount
	for i := range terms {
		value := terms[i].coeff
		for _, root := range roots {
			value = value.times(root.get(root.ids[i])[0])
		}
		total = total.add(value)
	}
	if total.wide != nil {
		return new(big.Int).Set(total.wide)
	}
	return big.NewInt(total.n)
}
