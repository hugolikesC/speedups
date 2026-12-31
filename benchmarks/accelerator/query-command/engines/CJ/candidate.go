package engine

import "sort"

const minSigned = -1 << 63

func add(a, b int64) (int64, bool) {
	c := a + b
	return c, (a^c)&(b^c) >= 0
}

func subtract(a, b int64) (int64, bool) {
	c := a - b
	return c, (a^b)&(a^c) >= 0
}

func multiply(a, b int64) (int64, bool) {
	c := a * b
	// Two signed 32-bit factors always fit in a signed 64-bit product.
	if int64(int32(a)) == a && int64(int32(b)) == b {
		return c, true
	}
	if a == 0 || b == 0 || a == 1 || b == 1 {
		return c, true
	}
	if a == -1 {
		return c, b != minSigned
	}
	return c, c/a == b
}

// Powers retain all factors of a row together, including repeated fields.
type product struct {
	powers [8][4]uint8
	coeff  int64
	used   uint8
}

type pending struct {
	expr *Expr
	next *pending
}

// Delay right factors until the left branch has selected a term. There
// are at most 64 paths through the alternatives, including duplicates.
func expand(x *Expr, p product, rest *pending, terms *[]product) bool {
	for {
		switch x.Op {
		case "*":
			return expand(x.L, p, &pending{x.R, rest}, terms)
		case "+", "-":
			if !expand(x.L, p, rest, terms) {
				return false
			}
			if x.Op == "-" {
				if p.coeff == minSigned {
					return false
				}
				p.coeff = -p.coeff
			}
			x = x.R
			continue
		case "col":
			p.powers[x.Table][x.Field]++
			p.used |= 1 << x.Table
		case "int":
			if x.Value == 0 {
				return true
			}
			c, ok := multiply(p.coeff, x.Value)
			if !ok {
				return false
			}
			p.coeff = c
		}
		if rest == nil {
			break
		}
		x, rest = rest.expr, rest.next
	}
	for i := range *terms {
		old := &(*terms)[i]
		if old.powers == p.powers {
			sum, ok := add(old.coeff, p.coeff)
			old.coeff = sum
			return ok
		}
	}
	*terms = append(*terms, p)
	return true
}

// A layout scatters each child row into one bin. A parent selects one
// finished bin. Bin zero omits a row and nil slices mean a single total.
type layout struct {
	bin, pick      []uint16
	groups         int
	prefix, except bool
}

func accepts(a, b int64, op string) bool {
	switch op {
	case "==":
		return a == b
	case "!=":
		return a != b
	case "<":
		return a < b
	case "<=":
		return a <= b
	case ">":
		return a > b
	default:
		return a >= b
	}
}

func plan(parent, rows []Row, e Edge) (layout, bool) {
	if e.Op == "*" {
		return layout{}, true
	}
	key := parent[0][e.Left]
	one := true
	for i := 1; i < len(parent); i++ {
		if parent[i][e.Left] != key {
			one = false
			break
		}
	}
	if one {
		// All parents ask the same question. No sorting or hashing.
		first := accepts(key, rows[0][e.Right], e.Op)
		for i := 1; i < len(rows); i++ {
			if accepts(key, rows[i][e.Right], e.Op) == first {
				continue
			}
			// Only materialize a mask when both outcomes occur.
			bins := make([]uint16, len(rows))
			if first {
				for j := 0; j < i; j++ {
					bins[j] = 1
				}
			} else {
				bins[i] = 1
			}
			for j := i + 1; j < len(rows); j++ {
				if accepts(key, rows[j][e.Right], e.Op) {
					bins[j] = 1
				}
			}
			return layout{bin: bins, groups: 1}, true
		}
		return layout{}, first
	}

	m := layout{bin: make([]uint16, len(rows)), pick: make([]uint16, len(parent))}
	if len(rows) == 1 {
		m.groups, m.bin[0] = 1, 1
		hits := 0
		for i := range parent {
			if accepts(parent[i][e.Left], rows[0][e.Right], e.Op) {
				m.pick[i] = 1
				hits++
			}
		}
		if hits == len(parent) {
			return layout{}, true
		}
		return m, hits != 0
	}
	if e.Op == "==" || e.Op == "!=" {
		ids := make(map[int64]uint16, len(parent))
		for i := range parent {
			k := parent[i][e.Left]
			id := ids[k]
			if id == 0 {
				m.groups++
				id = uint16(m.groups)
				ids[k] = id
			}
			m.pick[i] = id
		}
		m.except = e.Op == "!="
		if m.except {
			m.groups++ // Unseen child keys contribute to every complement.
		}
		any := false
		for i := range rows {
			id := ids[rows[i][e.Right]]
			if id == 0 && m.except {
				id = uint16(m.groups)
			}
			m.bin[i] = id
			any = any || id != 0
		}
		return m, any
	}

	// Order the parent thresholds so each child contributes from its
	// first eligible threshold onward. Keys are within +/- 1,000,000.
	m.prefix = true
	sign := 1
	if e.Op == "<" || e.Op == "<=" {
		sign = -1
	}
	step := 0
	if e.Op == "<" || e.Op == ">" {
		step = 1
	}
	keys := make([]int, len(parent))
	for i := range parent {
		keys[i] = sign * int(parent[i][e.Left])
	}
	sort.Ints(keys)
	distinct := keys[:0]
	for _, k := range keys {
		if len(distinct) == 0 || k != distinct[len(distinct)-1] {
			distinct = append(distinct, k)
		}
	}
	m.groups = len(distinct)
	for i := range parent {
		m.pick[i] = uint16(1 + sort.SearchInts(distinct, sign*int(parent[i][e.Left])))
	}
	any := false
	for i := range rows {
		pos := sort.SearchInts(distinct, sign*int(rows[i][e.Right])+step)
		if pos < m.groups {
			m.bin[i] = uint16(pos + 1)
			any = true
		}
	}
	return m, any
}

func (m *layout) finish(bins []int64) bool {
	if m.prefix {
		for i := 2; i <= m.groups; i++ {
			v, ok := add(bins[i-1], bins[i])
			if !ok {
				return false
			}
			bins[i] = v
		}
	} else if m.except {
		var total int64
		for _, v := range bins[1:] {
			s, ok := add(total, v)
			if !ok {
				return false
			}
			total = s
		}
		for i := 1; i < m.groups; i++ {
			v, ok := subtract(total, bins[i])
			if !ok {
				return false
			}
			bins[i] = v
		}
	}
	return true
}

// A scalar applies to every parent row. A vector uses the edge's pick array.
type result struct {
	scalar int64
	vector []int64
}

type cache struct {
	term  *product
	value result
	buf   []int64
}

type branch struct {
	rows            []Row
	layout          layout
	children        [7]int
	count           int
	mask            uint8
	plain, weighted cache
}

type dependency struct {
	pick   []uint16
	vector []int64
}

// Accumulate only after multiplying fields and child results for the
// same physical row. A field product of degree at most two sums to at
// most 16,384 * 10^12 in absolute value without child factors.
func accumulate(rows []Row, bin []uint16, powers [4]uint8, deps []dependency, sums []int64) bool {
	var cols [48]uint8
	width := 0
	for f, count := range powers {
		for ; count > 0; count-- {
			cols[width] = uint8(f)
			width++
		}
	}
	if len(deps) == 0 && width <= 2 {
		if width == 0 && bin == nil {
			sums[0] = int64(len(rows))
			return true
		}
		for i := range rows {
			var k uint16
			if bin != nil {
				k = bin[i]
			}
			switch width {
			case 0:
				sums[k]++
			case 1:
				sums[k] += rows[i][cols[0]]
			case 2:
				sums[k] += rows[i][cols[0]] * rows[i][cols[1]]
			}
		}
		if bin != nil {
			sums[0] = 0
		}
		return true
	}

rowLoop:
	for i := range rows {
		var k uint16
		if bin != nil {
			k = bin[i]
			if k == 0 {
				continue
			}
		}
		var v int64
		factors := deps
		row := &rows[i]
		if width == 0 {
			// A count with no children already took the bounded path.
			// For a chain, this lookup supplies the entire row value.
			d := deps[0]
			v = d.vector[d.pick[i]]
			if v == 0 {
				continue
			}
			factors = deps[1:]
		} else {
			v = row[cols[0]]
			if width >= 2 {
				v *= row[cols[1]]
			}
			if width >= 3 {
				v *= row[cols[2]] // Absolute value at most 10^18.
			}
			if v == 0 {
				continue
			}
			// A later zero field can make even a very high power harmless.
			if width > 3 {
				for f, count := range powers {
					if count != 0 && row[f] == 0 {
						continue rowLoop
					}
				}
			}
		}
		for _, d := range factors {
			weight := d.vector[d.pick[i]]
			if weight == 0 {
				continue rowLoop
			}
			w, ok := multiply(v, weight)
			if !ok {
				return false
			}
			v = w
		}
		for j := 3; j < width; j++ {
			w, ok := multiply(v, row[cols[j]])
			if !ok {
				return false
			}
			v = w
		}
		s, ok := add(sums[k], v)
		if !ok {
			return false
		}
		sums[k] = s
	}
	return true
}

type query [8]branch

// Reuse the unweighted subtree separately from its last weighted projection.
func (q *query) reduce(t int, p *product) (result, bool) {
	b := &q[t]
	saved := &b.plain
	if p.used&b.mask != 0 {
		saved = &b.weighted
		if prev := saved.term; prev != nil {
			for i := t; i < len(q); i++ {
				if b.mask&(1<<i) != 0 && prev.powers[i] != p.powers[i] {
					saved.term = nil
					break
				}
			}
		}
	}
	if saved.term != nil {
		return saved.value, true
	}
	var inputs [7]dependency
	n := 0
	scale := int64(1)
	for _, child := range b.children[:b.count] {
		r, ok := q.reduce(child, p)
		if !ok {
			return result{}, false
		}
		if r.vector != nil {
			inputs[n] = dependency{q[child].layout.pick, r.vector}
			n++
		} else {
			if r.scalar == 0 {
				saved.term, saved.value = p, result{}
				return result{}, true
			}
			scale, ok = multiply(scale, r.scalar)
			if !ok {
				return result{}, false
			}
		}
	}

	m := &b.layout
	var solo [1]int64
	sums := solo[:]
	if m.groups != 0 {
		if saved.buf == nil {
			saved.buf = make([]int64, m.groups+1)
		} else {
			for i := range saved.buf {
				saved.buf[i] = 0
			}
		}
		sums = saved.buf
	}
	if !accumulate(b.rows, m.bin, p.powers[t], inputs[:n], sums) || !m.finish(sums) {
		return result{}, false
	}
	var out result
	if m.pick == nil {
		// Unfiltered branches use slot zero. A single threshold uses slot one.
		s, ok := multiply(sums[m.groups], scale)
		if !ok {
			return result{}, false
		}
		out.scalar = s
	} else {
		if scale != 1 {
			for j := 1; j <= m.groups; j++ {
				if m.except && j == m.groups {
					break
				}
				v, ok := multiply(sums[j], scale)
				if !ok {
					return result{}, false
				}
				sums[j] = v
			}
		}
		out.vector = saved.buf
	}
	saved.term, saved.value = p, out
	return out, true
}

// Try returns the exact sum when every required intermediate fits int64.
// A false flag asks the caller to retry the query with wider arithmetic.
func Try(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	for _, rows := range tables {
		if len(rows) == 0 {
			return 0, true
		}
	}
	if expr.Op == "int" {
		if expr.Value == 0 {
			return 0, true
		}
		free := true
		for _, e := range edges {
			if e.Op != "*" {
				free = false
				break
			}
		}
		if free {
			// Carry the sign from the outset so -2^63 need not pass
			// through an unrepresentable positive count.
			total := expr.Value
			for _, rows := range tables {
				v, ok := multiply(total, int64(len(rows)))
				if !ok {
					return 0, false
				}
				total = v
			}
			return total, true
		}
	}
	if len(tables) == 1 && expr.Op == "col" {
		var total int64
		for i := range tables[0] {
			total += tables[0][i][expr.Field]
		}
		return total, true
	}
	return grouped(tables, edges, expr)
}

func grouped(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	var local [4]product
	terms := local[:0]
	if !expand(expr, product{coeff: 1}, nil, &terms) {
		return 0, false
	}
	active := terms[:0]
	for i := range terms {
		if terms[i].coeff != 0 {
			active = append(active, terms[i])
		}
	}
	if len(active) == 0 {
		return 0, true
	}

	var q query
	for t := len(tables) - 1; t >= 0; t-- {
		b := &q[t]
		b.rows = tables[t]
		b.mask |= 1 << t
		if t != 0 {
			e := edges[t-1]
			parent := &q[e.Parent]
			parent.children[parent.count] = t
			parent.count++
			parent.mask |= b.mask
			m, any := plan(tables[e.Parent], b.rows, e)
			if !any {
				return 0, true
			}
			b.layout = m
		}
	}
	var total int64
	for i := range active {
		r, ok := q.reduce(0, &active[i])
		if !ok {
			return 0, false
		}
		v, ok := multiply(r.scalar, active[i].coeff)
		if !ok {
			return 0, false
		}
		total, ok = add(total, v)
		if !ok {
			return 0, false
		}
	}
	return total, true
}
