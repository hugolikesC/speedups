// Package engine evaluates exact scalar queries with checked integer arithmetic.
package engine

import "sort"

const lowest int64 = -1 << 63

func add64(a, b int64) (int64, bool) {
	s := a + b
	if (a^s)&(b^s) < 0 {
		return 0, false
	}
	return s, true
}

func sub64(a, b int64) (int64, bool) {
	s := a - b
	if (a^b)&(a^s) < 0 {
		return 0, false
	}
	return s, true
}

func mul64(a, b int64) (int64, bool) {
	if a == 0 || b == 0 {
		return 0, true
	}
	if a == 1 {
		return b, true
	}
	if b == 1 {
		return a, true
	}
	if a == -1 {
		return sub64(0, b)
	}
	if b == -1 {
		return sub64(0, a)
	}
	p := a * b
	if a >= -1<<31 && a < 1<<31 && b >= -1<<31 && b < 1<<31 {
		return p, true
	}
	// Go defines signed wraparound. Division recovers b precisely for
	// representable products once division by zero and -1 are excluded.
	if p/a != b {
		return 0, false
	}
	return p, true
}

// Six bits per exponent suffice because the expression has at most 48
// leaves. These codes are indices and fit in 24 bits per table.
type powers [8]int

type term struct {
	code  powers
	scale int64
}

func insertTerm(poly []term, t term, minus bool) ([]term, bool) {
	for i := range poly {
		if poly[i].code != t.code {
			continue
		}
		var value int64
		var ok bool
		if minus {
			value, ok = sub64(poly[i].scale, t.scale)
		} else {
			value, ok = add64(poly[i].scale, t.scale)
		}
		if !ok {
			return nil, false
		}
		if value == 0 {
			last := len(poly) - 1
			poly[i] = poly[last]
			return poly[:last], true
		}
		poly[i].scale = value
		return poly, true
	}
	if minus {
		if t.scale == lowest {
			return nil, false
		}
		t.scale = -t.scale
	}
	return append(poly, t), true
}

func expand(e *Expr, aliases *[32]int) ([]term, bool) {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil, true
		}
		return []term{{scale: e.Value}}, true
	case "col":
		id := aliases[4*e.Table+e.Field]
		t := term{scale: 1}
		t.code[id/4] = 1 << (6 * (id & 3))
		return []term{t}, true
	case "-":
		if e.L == e.R {
			return nil, true
		}
	case "*":
		if e.R.Op == "int" && e.R.Value == 0 {
			return nil, true
		}
	}
	left, ok := expand(e.L, aliases)
	if !ok || (e.Op == "*" && len(left) == 0) {
		return nil, ok
	}
	right, ok := expand(e.R, aliases)
	if !ok {
		return nil, false
	}
	if e.Op != "*" {
		for _, t := range right {
			left, ok = insertTerm(left, t, e.Op == "-")
			if !ok {
				return nil, false
			}
		}
		return left, true
	}
	if len(right) == 0 {
		return nil, true
	}
	if len(left) > len(right) {
		left, right = right, left
	}
	// Multiplication by one monomial preserves distinct powers.
	if len(left) == 1 {
		for j := range right {
			right[j].scale, ok = mul64(right[j].scale, left[0].scale)
			if !ok {
				return nil, false
			}
			for k, power := range left[0].code {
				right[j].code[k] += power
			}
		}
		return right, true
	}
	out := make([]term, 0, len(left)*len(right))
	for _, x := range left {
		for _, y := range right {
			c, fits := mul64(x.scale, y.scale)
			if !fits {
				return nil, false
			}
			t := term{scale: c}
			for i := range t.code {
				t.code[i] = x.code[i] + y.code[i]
			}
			out, ok = insertTerm(out, t, false)
			if !ok {
				return nil, false
			}
		}
	}
	return out, true
}

func rowValue(row *Row, code int) (int64, bool) {
	switch code {
	case 0:
		return 1, true
	case 1:
		return row[0], true
	case 1 << 6:
		return row[1], true
	case 1 << 12:
		return row[2], true
	case 1 << 18:
		return row[3], true
	}
	// A zero anywhere in the product dominates even huge powers.
	for i, bits := 0, code; bits != 0; i, bits = i+1, bits>>6 {
		if bits&63 != 0 && row[i] == 0 {
			return 0, true
		}
	}
	// Keep a negative magnitude so that -2^63 is representable. A field
	// has magnitude at most one million, so taking its magnitude is safe.
	value := int64(-1)
	negative := false
	for i := 0; code != 0; i, code = i+1, code>>6 {
		p := code & 63
		x := row[i]
		if x < 0 {
			x = -x
			if p&1 != 0 {
				negative = !negative
			}
		}
		for p != 0 {
			var ok bool
			if p&1 != 0 {
				value, ok = mul64(value, x)
				if !ok {
					return 0, false
				}
			}
			p >>= 1
			if p != 0 {
				x, ok = mul64(x, x)
				if !ok {
					return 0, false
				}
			}
		}
	}
	if negative {
		return value, true
	}
	return sub64(0, value)
}

// An edge maps each child row to a contribution bucket and each parent
// row to the bucket to read. Bucket zero is the missing-key sentinel.
type link struct {
	child, parent   []int
	width           int
	prefix, exclude bool
}

type keyedRow struct {
	key int64
	pos int
}
type keyOrder []keyedRow

func (s keyOrder) Len() int           { return len(s) }
func (s keyOrder) Less(i, j int) bool { return s[i].key < s[j].key }
func (s keyOrder) Swap(i, j int)      { s[i], s[j] = s[j], s[i] }

// cut counts distinct sorted labels less than x, including ties if requested.
func cut(keys []int64, x int64, inclusive bool) int {
	lo, hi := 0, len(keys)
	for lo < hi {
		m := (lo + hi) / 2
		if keys[m] < x || (inclusive && keys[m] == x) {
			lo = m + 1
		} else {
			hi = m
		}
	}
	return lo
}

// A nil link means that every pair qualifies. A false result proves that
// the entire query is empty. Build ranks on the smaller side of each edge.
func plan(parent, child []Row, e Edge) (*link, bool) {
	if e.Op == "*" {
		return nil, true
	}
	index, probes := child, parent
	field, probe := e.Right, e.Left
	indexParent := len(parent) < len(child)
	if indexParent {
		index, probes = parent, child
		field, probe = probe, field
	}
	rank := make([]int, len(index))
	pick := make([]int, len(probes))
	p := &link{child: rank, parent: pick}
	if indexParent {
		p.child, p.parent = pick, rank
	}
	if e.Op == "==" || e.Op == "!=" {
		ids := make(map[int64]int, len(index))
		for i := range index {
			key := index[i][field]
			id := ids[key]
			if id == 0 {
				id = len(ids) + 1
				ids[key] = id
			}
			rank[i] = id
		}
		hits := 0
		for i := range probes {
			id := ids[probes[i][probe]]
			pick[i] = id
			if id != 0 {
				hits++
			}
		}
		if hits == 0 {
			return nil, e.Op == "!="
		}
		if len(ids) == 1 && hits == len(probes) {
			return nil, e.Op == "=="
		}
		p.width = len(ids) + 1
		p.exclude = e.Op == "!="
		// With one possible counterpart, exclusion is just a relabeling.
		// This also avoids building a possibly overflowing grand total.
		if p.exclude && (len(ids) == 1 || (len(ids) == 2 && hits == len(probes))) {
			swap := 1
			if len(ids) == 2 {
				swap = 3
			}
			for i, id := range pick {
				pick[i] = swap - id
			}
			p.exclude = false
		}
		return p, true
	}

	// Negating only bounded input labels converts < and <= to > and >=.
	reverse := e.Op == "<" || e.Op == "<="
	inclusive := e.Op == ">=" || e.Op == "<="
	items := make(keyOrder, len(index))
	for i := range index {
		x := index[i][field]
		if reverse {
			x = -x
		}
		items[i] = keyedRow{x, i}
	}
	sort.Sort(items)
	keys := make([]int64, 0, len(index))
	for _, item := range items {
		if len(keys) == 0 || keys[len(keys)-1] != item.key {
			keys = append(keys, item.key)
		}
		rank[item.pos] = len(keys)
	}
	smallest, largest := len(keys)+1, 0
	for i := range probes {
		x := probes[i][probe]
		if reverse {
			x = -x
		}
		var slot int
		if indexParent {
			// A child starts contributing at the first matching parent.
			slot = cut(keys, x, !inclusive) + 1
		} else {
			// A parent takes the prefix of matching child labels.
			slot = cut(keys, x, inclusive)
		}
		pick[i] = slot
		if slot < smallest {
			smallest = slot
		}
		if slot > largest {
			largest = slot
		}
	}
	p.prefix = true
	if indexParent {
		if smallest > len(keys) {
			return nil, false
		}
		if largest == 1 {
			return nil, true
		}
		p.width = len(keys) + 1
	} else {
		if largest == 0 {
			return nil, false
		}
		if smallest == len(keys) {
			return nil, true
		}
		p.width = largest + 1
	}
	return p, true
}

// Accumulate one local monomial by bucket. A skipped bucket is outside
// every requested prefix, or is an unmatched key of an equality join.
func collect(rows []Row, slots []int, code int, dst []int64, exclude bool) bool {
	for i := range dst {
		dst[i] = 0
	}
	if code == 0 {
		for _, slot := range slots {
			if slot < len(dst) && (slot != 0 || exclude) {
				dst[slot]++ // at most 16384 physical rows
			}
		}
		return true
	}
	for i, slot := range slots {
		if slot >= len(dst) || (slot == 0 && !exclude) {
			continue
		}
		value, ok := rowValue(&rows[i], code)
		if !ok {
			return false
		}
		dst[slot], ok = add64(dst[slot], value)
		if !ok {
			return false
		}
	}
	return true
}

func (p *link) finish(sums []int64) bool {
	if p.prefix {
		for i := 1; i < len(sums); i++ {
			next, ok := add64(sums[i-1], sums[i])
			if !ok {
				return false
			}
			sums[i] = next
		}
	} else if p.exclude {
		var total int64
		for _, x := range sums {
			next, ok := add64(total, x)
			if !ok {
				return false
			}
			total = next
		}
		for i, x := range sums {
			v, ok := sub64(total, x)
			if !ok {
				return false
			}
			sums[i] = v
		}
	}
	return true
}

// Whenever possible add a term opposite in sign to the current partial
// sum. A final overflow after the opposite sign runs out is unavoidable.
func sumParts(parts []int64) (int64, bool) {
	split := 0
	for i, v := range parts {
		if v >= 0 {
			parts[i], parts[split] = parts[split], v
			split++
		}
	}
	pos, neg := 0, split
	var total int64
	for pos < split || neg < len(parts) {
		var v int64
		if pos < split && (total <= 0 || neg == len(parts)) {
			v = parts[pos]
			pos++
		} else {
			v = parts[neg]
			neg++
		}
		var ok bool
		total, ok = add64(total, v)
		if !ok {
			return 0, false
		}
	}
	return total, true
}

type column struct {
	uses int
	sums []int64
}

type bank struct {
	columns map[int]column
	spare   []int64
}

// Each side of a two-table query needs only one vector per reusable
// monomial. Recycle a vector after its last dot product.
func (b *bank) take(rows []Row, code int, p *link, child bool) ([]int64, bool) {
	c := b.columns[code]
	if c.sums == nil {
		c.sums, b.spare = b.spare, nil
		if c.sums == nil {
			c.sums = make([]int64, p.width)
		}
		slots := p.parent
		if child {
			slots = p.child
		}
		if !collect(rows, slots, code, c.sums, p.exclude) || (child && !p.finish(c.sums)) {
			return nil, false
		}
	}
	c.uses--
	if c.uses == 0 {
		delete(b.columns, code)
		b.spare = c.sums
	} else {
		b.columns[code] = c
	}
	return c.sums, true
}

func pair(tables [][]Row, p *link, poly []term) (int64, bool) {
	if len(poly) == 1 {
		// The sole parent scan can read child sums directly.
		t := poly[0]
		sums := make([]int64, p.width)
		if !collect(tables[1], p.child, t.code[1], sums, p.exclude) || !p.finish(sums) {
			return 0, false
		}
		var total int64
		for i, slot := range p.parent {
			right := sums[slot]
			if right == 0 {
				continue
			}
			left, ok := rowValue(&tables[0][i], t.code[0])
			if !ok {
				return 0, false
			}
			product, ok := mul64(left, right)
			if !ok {
				return 0, false
			}
			total, ok = add64(total, product)
			if !ok {
				return 0, false
			}
		}
		return mul64(t.scale, total)
	}

	var sides [2]bank
	for i := range sides {
		sides[i].columns = make(map[int]column)
		for j := range poly {
			code := poly[j].code[i]
			c := sides[i].columns[code]
			c.uses++
			sides[i].columns[code] = c
		}
	}
	var parts [64]int64
	for i, t := range poly {
		left, ok := sides[0].take(tables[0], t.code[0], p, false)
		if !ok {
			return 0, false
		}
		right, ok := sides[1].take(tables[1], t.code[1], p, true)
		if !ok {
			return 0, false
		}
		var total int64
		for k, x := range left {
			if x == 0 || right[k] == 0 {
				continue
			}
			product, fits := mul64(x, right[k])
			if !fits {
				return 0, false
			}
			total, fits = add64(total, product)
			if !fits {
				return 0, false
			}
		}
		parts[i], ok = mul64(total, t.scale)
		if !ok {
			return 0, false
		}
	}
	return sumParts(parts[:len(poly)])
}

// A connected branch sends a vector to its parent. A component root
// sends a scalar. No row list is expanded by a join.
type branch struct {
	rows     []Row
	edge     *link
	children []int
	scope    int
	sums     []int64
}

func update(nodes []branch, i, code int) bool {
	b := &nodes[i]
	if len(b.children) == 0 {
		if b.edge != nil {
			return collect(b.rows, b.edge.child, code, b.sums, b.edge.exclude) && b.edge.finish(b.sums)
		}
		if code == 0 {
			b.sums[0] = int64(len(b.rows))
			return true
		}
	}
	for j := range b.sums {
		b.sums[j] = 0
	}
rowLoop:
	for j := range b.rows {
		slot := 0
		if b.edge != nil {
			slot = b.edge.child[j]
			if slot >= len(b.sums) || (slot == 0 && !b.edge.exclude) {
				continue
			}
		}
		weight := int64(1)
		for _, id := range b.children {
			c := &nodes[id]
			x := c.sums[c.edge.parent[j]]
			if x == 0 {
				continue rowLoop
			}
			var ok bool
			weight, ok = mul64(weight, x)
			if !ok {
				return false
			}
		}
		if code != 0 {
			value, ok := rowValue(&b.rows[j], code)
			if !ok {
				return false
			}
			weight, ok = mul64(weight, value)
			if !ok {
				return false
			}
		}
		next, ok := add64(b.sums[slot], weight)
		if !ok {
			return false
		}
		b.sums[slot] = next
	}
	return b.edge == nil || b.edge.finish(b.sums)
}

func tree(tables [][]Row, edges []Edge, plans *[8]*link, poly []term) (int64, bool) {
	var storage [8]branch
	nodes := storage[:len(tables)]
	roots := make([]int, 0, len(tables))
	for i := range nodes {
		b := &nodes[i]
		b.rows = tables[i]
		b.edge = plans[i]
		b.scope = 1 << i
		if b.edge == nil {
			roots = append(roots, i)
			b.sums = make([]int64, 1)
		} else {
			b.sums = make([]int64, b.edge.width)
		}
	}
	for i := len(nodes) - 1; i > 0; i-- {
		if nodes[i].edge != nil {
			p := &nodes[edges[i-1].Parent]
			p.children = append(p.children, i)
			p.scope |= nodes[i].scope
		}
	}

	var parts [64]int64
	var previous powers
	for j, t := range poly {
		changed := (1 << len(nodes)) - 1
		if j != 0 {
			changed = 0
			for i := range nodes {
				if t.code[i] != previous[i] {
					changed |= 1 << i
				}
			}
		}
		for i := len(nodes) - 1; i >= 0; i-- {
			if nodes[i].scope&changed != 0 && !update(nodes, i, t.code[i]) {
				return 0, false
			}
		}
		previous = t.code
		value := t.scale
		for _, i := range roots {
			if nodes[i].sums[0] == 0 {
				value = 0
				break
			}
		}
		if value != 0 {
			for _, i := range roots {
				var ok bool
				value, ok = mul64(value, nodes[i].sums[0])
				if !ok {
					return 0, false
				}
			}
		}
		parts[j] = value
	}
	return sumParts(parts[:len(poly)])
}

// Try returns zero and false when a needed intermediate does not fit int64.
func Try(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	for _, rows := range tables {
		if len(rows) == 0 {
			return 0, true
		}
	}
	var aliases [32]int
	for i := range aliases {
		aliases[i] = i
	}
	for i, e := range edges {
		if e.Op == "==" {
			aliases[4*(i+1)+e.Right] = aliases[4*e.Parent+e.Left]
		}
	}
	poly, ok := expand(expr, &aliases)
	if !ok || len(poly) == 0 {
		return 0, ok
	}
	var plans [8]*link
	for i, e := range edges {
		p, possible := plan(tables[e.Parent], tables[i+1], e)
		if !possible {
			return 0, true
		}
		plans[i+1] = p
	}
	if len(tables) == 2 && plans[1] != nil {
		return pair(tables, plans[1], poly)
	}
	return tree(tables, edges, &plans, poly)
}
