package engine

import (
	"math/big"
	"math/bits"
	"sort"
)

// A wide integer is immutable after construction. Every wide arithmetic
// operation has a fresh receiver, including when an operand is shared.
type amount struct {
	small int64
	wide  *big.Int
}

func integer(x int64) amount { return amount{small: x} }

func pack(z *big.Int) amount {
	if z.IsInt64() {
		return integer(z.Int64())
	}
	return amount{wide: z}
}

func (x amount) operand() *big.Int {
	if x.wide != nil {
		return x.wide
	}
	return big.NewInt(x.small)
}

func (x amount) zero() bool { return x.small == 0 && x.wide == nil }

func (x amount) same(y amount) bool {
	if x.wide == nil || y.wide == nil {
		return x == y
	}
	return x.wide.Cmp(y.wide) == 0
}

func plus(x, y amount) amount {
	if x.wide == nil && y.wide == nil {
		a, b := x.small, y.small
		if (b >= 0 && a <= (1<<63-1)-b) || (b < 0 && a >= (-1<<63)-b) {
			return integer(a + b)
		}
	}
	return pack(new(big.Int).Add(x.operand(), y.operand()))
}

func minus(x, y amount) amount {
	if x.wide == nil && y.wide == nil {
		a, b := x.small, y.small
		if (b >= 0 && a >= (-1<<63)+b) || (b < 0 && a <= (1<<63-1)+b) {
			return integer(a - b)
		}
	}
	return pack(new(big.Int).Sub(x.operand(), y.operand()))
}

func magnitude(v int64) uint64 {
	if v < 0 {
		return -uint64(v)
	}
	return uint64(v)
}

func times(x, y amount) amount {
	if x.zero() || y.zero() {
		return amount{}
	}
	if x.small == 1 {
		return y
	}
	if y.small == 1 {
		return x
	}
	if x.wide == nil && y.wide == nil {
		hi, lo := bits.Mul64(magnitude(x.small), magnitude(y.small))
		if hi == 0 && lo < 1<<63 {
			return integer(x.small * y.small)
		}
	}
	return pack(new(big.Int).Mul(x.operand(), y.operand()))
}

// Each table's word packs four six-bit exponents. There are at most
// 48 leaves, so adding exponent words cannot carry across fields.
type powers [8]uint32
type polynomial map[powers]amount

func (p polynomial) collect(k powers, v amount) {
	if v.zero() {
		return
	}
	if old, found := p[k]; found {
		v = plus(old, v)
	}
	if v.zero() {
		delete(p, k)
	} else {
		p[k] = v
	}
}

func expand(e *Expr, columns *[8][4]int) polynomial {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return polynomial{}
		}
		return polynomial{powers{}: integer(e.Value)}
	case "col":
		id := columns[e.Table][e.Field]
		var k powers
		k[id/4] = 1 << (6 * (id % 4))
		return polynomial{k: integer(1)}
	}
	a := expand(e.L, columns)
	if len(a) == 0 && e.Op == "*" {
		return a
	}
	b := expand(e.R, columns)
	if e.Op != "*" {
		for k, v := range b {
			if e.Op == "-" {
				v = minus(amount{}, v)
			}
			a.collect(k, v)
		}
		return a
	}
	result := make(polynomial, len(a)*len(b))
	for ka, va := range a {
		for kb, vb := range b {
			k := ka
			for j := range k {
				k[j] += kb[j]
			}
			result.collect(k, times(va, vb))
		}
	}
	return result
}

func (k powers) part(mask uint8) (p powers) {
	for mask != 0 {
		j := bits.TrailingZeros8(mask)
		p[j] = k[j]
		mask &= mask - 1
	}
	return p
}

type factors struct {
	n         int
	degree    uint32
	fields    [4]int
	exponents [4]uint32
}

func decode(word uint32) (f factors) {
	for j := 0; word != 0; j++ {
		if e := word & 63; e != 0 {
			f.fields[f.n], f.exponents[f.n] = j, e
			f.degree += e
			f.n++
		}
		word >>= 6
	}
	return f
}

func (f *factors) at(row *Row) amount {
	if f.n == 0 {
		return integer(1)
	}
	if f.n == 1 && f.exponents[0] == 1 {
		return integer(row[f.fields[0]])
	}
	result := integer(1)
	for i := 0; i < f.n; i++ {
		x := integer(row[f.fields[i]])
		if x.zero() {
			return amount{}
		}
		for power := f.exponents[i]; power != 0; {
			if power&1 != 0 {
				result = times(result, x)
			}
			power >>= 1
			if power != 0 {
				x = times(x, x)
			}
		}
	}
	return result
}

// One bucket per distinct parent key. A child contributes either to
// one bucket, to every other bucket, or to a suffix of the sorted keys.
type routing struct {
	slots  []uint16
	bucket []uint16
	size   int
	op     string
}

func plan(parent, child []Row, e Edge) *routing {
	ordered := e.Op != "==" && e.Op != "!="
	reverse := e.Op == "<" || e.Op == "<="
	strict := e.Op == "<" || e.Op == ">"
	ids := make(map[int]uint16, len(parent))
	r := &routing{slots: make([]uint16, len(parent)), bucket: make([]uint16, len(child)), op: e.Op}
	var keys []int
	if ordered {
		keys = make([]int, 0, len(parent))
	}
	for i := range parent {
		key := int(parent[i][e.Left])
		if reverse {
			key = -key
		}
		id, ok := ids[key]
		if !ok {
			id = uint16(len(ids))
			ids[key] = id
			if ordered {
				keys = append(keys, key)
			}
		}
		r.slots[i] = id
	}
	r.size = len(ids)
	if ordered {
		sort.Ints(keys)
		order := make([]uint16, len(keys))
		for i, key := range keys {
			order[ids[key]] = uint16(i)
		}
		for i, v := range r.slots {
			r.slots[i] = order[v]
		}
	}
	for i := range child {
		key := int(child[i][e.Right])
		if ordered {
			if reverse {
				key = -key
			}
			// The input keys are within one million of zero. Advancing
			// this integer threshold implements a strict comparison.
			if strict {
				key++
			}
			r.bucket[i] = uint16(sort.SearchInts(keys, key))
		} else if id, ok := ids[key]; ok {
			r.bucket[i] = id
		} else {
			r.bucket[i] = uint16(r.size)
		}
	}
	return r
}

func (r *routing) finish(v []amount) {
	switch r.op {
	case "==":
		return
	case "!=":
		var total amount
		// Include the sentinel bucket of unmatched children in the total.
		for _, x := range v {
			total = plus(total, x)
		}
		for i := 0; i < r.size; i++ {
			v[i] = minus(total, v[i])
		}
	default:
		for i := 1; i < r.size; i++ {
			v[i] = plus(v[i], v[i-1])
		}
	}
}

// Keep only the all-count projection and the last weighted projection
// per edge. A parent's children are disjoint, so these arrays remain
// valid throughout that parent's scan.
type message struct {
	valid   bool
	key     powers
	uniform bool
	fixed   amount
	bins    []amount
}

type branch struct {
	id          int
	members     uint8
	cost        int
	rows        []Row
	parent      []Row
	edge        Edge
	children    []*branch
	index       *routing
	count, last message
}

type inputColumn struct {
	slots  []uint16
	values []amount
}

// With child constants factored out, each partial sum of degree at most
// two is bounded by 16384 * 1000000^2. A reserved final bucket holds rows
// matching no parent key. Only the inequality complement consumes it.
func (f *factors) lowSum(rows []Row, r *routing, bins []amount) (total amount) {
	switch f.degree {
	case 0:
		if r == nil {
			return integer(int64(len(rows)))
		}
		for _, bin := range r.bucket {
			bins[bin].small++
		}
	case 1:
		k := f.fields[0]
		if r == nil {
			for i := range rows {
				total.small += rows[i][k]
			}
		} else {
			for i, bin := range r.bucket {
				bins[bin].small += rows[i][k]
			}
		}
	case 2:
		// For a square both indices refer to the same field.
		a, b := f.fields[0], f.fields[f.n-1]
		if r == nil {
			for i := range rows {
				total.small += rows[i][a] * rows[i][b]
			}
		} else {
			for i, bin := range r.bucket {
				bins[bin].small += rows[i][a] * rows[i][b]
			}
		}
	}
	return total
}

func (b *branch) project(key powers) *message {
	m := &b.last
	if key == (powers{}) {
		m = &b.count
	}
	if m.valid && m.key == key {
		return m
	}
	m.valid, m.key, m.uniform, m.fixed = true, key, true, amount{}

	var columns [7]inputColumn
	used := 0
	common := integer(1)
	for _, child := range b.children {
		msg := child.project(key.part(child.members))
		if msg.uniform {
			if msg.fixed.zero() {
				return m
			}
			common = times(common, msg.fixed)
		} else {
			columns[used] = inputColumn{child.index.slots, msg.bins}
			used++
		}
	}

	if b.parent != nil && b.index == nil {
		b.index = plan(b.parent, b.rows, b.edge)
	}
	r := b.index
	if r != nil {
		if m.bins == nil {
			m.bins = make([]amount, r.size+1)
		} else {
			for i := range m.bins {
				m.bins[i] = amount{}
			}
		}
	}
	fields := decode(key[b.id])
	var total amount
	if used == 0 && fields.degree <= 2 {
		total = fields.lowSum(b.rows, r, m.bins)
	} else {
		for i := range b.rows {
			var bin uint16
			if r != nil {
				bin = r.bucket[i]
				if int(bin) == r.size && r.op != "!=" {
					continue
				}
			}
			v := fields.at(&b.rows[i])
			for j := 0; j < used && !v.zero(); j++ {
				column := &columns[j]
				v = times(v, column.values[column.slots[i]])
			}
			if r == nil {
				total = plus(total, v)
			} else {
				m.bins[bin] = plus(m.bins[bin], v)
			}
		}
	}
	if r == nil {
		m.fixed = times(common, total)
		return m
	}

	r.finish(m.bins)
	first := m.bins[0]
	for _, v := range m.bins[1:r.size] {
		if !v.same(first) {
			m.uniform = false
			break
		}
	}
	if m.uniform {
		m.fixed = times(common, first)
	} else if common.small != 1 {
		for i := 0; i < r.size; i++ {
			m.bins[i] = times(common, m.bins[i])
		}
	}
	return m
}

// Distinct monomials outside this component can share a single subtotal.
// After removal, their coefficients can combine or cancel completely.
func eliminate(root *branch, poly polynomial) polynomial {
	sums := make(map[powers]amount, len(poly))
	reduced := make(polynomial, len(poly))
	for k, c := range poly {
		local := k.part(root.members)
		v, ok := sums[local]
		if !ok {
			v = root.project(local).fixed
			sums[local] = v
		}
		reduced.collect(k.part(^root.members), times(c, v))
	}
	return reduced
}

// Solve sums the expression over all physical row selections.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	var columns [8][4]int
	for i, t := range tables {
		if len(t) == 0 {
			return new(big.Int)
		}
		for j := 0; j < 4; j++ {
			columns[i][j] = 4*i + j
		}
		if i > 0 {
			e := edges[i-1]
			if e.Op == "==" {
				columns[i][e.Right] = columns[e.Parent][e.Left]
			}
		}
	}
	poly := expand(expr, &columns)
	if len(poly) == 0 {
		return new(big.Int)
	}

	nodes := make([]branch, len(tables))
	for i, t := range tables {
		nodes[i] = branch{id: i, rows: t, members: 1 << i, cost: len(t)}
	}
	roots := make([]*branch, 0, len(tables))
	for i := len(nodes) - 1; i >= 0; i-- {
		b := &nodes[i]
		if i > 0 && edges[i-1].Op != "*" {
			e := edges[i-1]
			p := &nodes[e.Parent]
			b.parent, b.edge = p.rows, e
			p.children = append(p.children, b)
			p.members |= b.members
			p.cost += b.cost
			continue
		}
		// Process smaller disconnected components before larger scans.
		roots = append(roots, b)
		for j := len(roots) - 1; j > 0 && roots[j].cost < roots[j-1].cost; j-- {
			roots[j], roots[j-1] = roots[j-1], roots[j]
		}
	}

	for len(roots) > 1 && len(poly) > 1 {
		poly = eliminate(roots[0], poly)
		if len(poly) == 0 {
			return new(big.Int)
		}
		roots = roots[1:]
	}
	var total amount
	for key, c := range poly {
		for _, root := range roots {
			subtotal := root.project(key.part(root.members)).fixed
			c = times(c, subtotal)
			if c.zero() {
				break
			}
		}
		total = plus(total, c)
	}
	if total.wide != nil {
		return new(big.Int).Set(total.wide)
	}
	return big.NewInt(total.small)
}
