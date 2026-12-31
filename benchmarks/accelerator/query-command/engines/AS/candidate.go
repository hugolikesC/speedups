package engine

import (
	"math/big"
	"math/bits"
	"sort"
)

// A destination owns its wide value. Operands are read-only borrows. No
// destination stores another cell's pointer, including when reusing buckets.
type amount struct {
	small int64
	wide  *big.Int
}

func (a amount) zero() bool {
	if a.wide != nil {
		return a.wide.Sign() == 0
	}
	return a.small == 0
}

func (a amount) clone() amount {
	if a.wide != nil {
		a.wide = new(big.Int).Set(a.wide)
	}
	return a
}

func (a *amount) reset(v int64) {
	if a.wide != nil {
		a.wide.SetInt64(v)
	} else {
		a.small = v
	}
}

func (a *amount) promote() *big.Int {
	if a.wide == nil {
		a.wide = big.NewInt(a.small)
	}
	return a.wide
}

// Convert one borrowed small operand at a time, reusing the scratch integer.
type arithmetic struct{ scratch big.Int }

func (m *arithmetic) operand(a amount) *big.Int {
	if a.wide != nil {
		return a.wide
	}
	return m.scratch.SetInt64(a.small)
}

func (m *arithmetic) add(z *amount, x amount) {
	if z.wide == nil && x.wide == nil {
		sum := z.small + x.small
		if (sum^z.small)&(sum^x.small) >= 0 {
			z.small = sum
			return
		}
	}
	out := z.promote()
	out.Add(out, m.operand(x))
}

func (m *arithmetic) complement(z *amount, total amount) {
	if z.wide == nil && total.wide == nil {
		diff := total.small - z.small
		if (diff^total.small)&(total.small^z.small) >= 0 {
			z.small = diff
			return
		}
	}
	out := z.promote()
	out.Sub(m.operand(total), out)
}

func (m *arithmetic) multiply(z *amount, x amount) {
	if z.wide == nil && x.wide == nil {
		a, b := z.small, x.small
		hi, lo := bits.Mul64(uint64(a), uint64(b))
		// Convert the unsigned high word to the signed product's high
		// word. A fitting result has exactly the low word's sign extension.
		hi -= uint64((a >> 63) & b)
		hi -= uint64((b >> 63) & a)
		if int64(hi) == int64(lo)>>63 {
			z.small = int64(lo)
			return
		}
	}
	out := z.promote()
	out.Mul(out, m.operand(x))
}

// Four six-bit exponents per table. A 95-node expression has at most
// 48 leaves, so repeatedly adding a field never carries into the next one.
type powers [8]uint32

type term struct {
	fields      powers
	coefficient amount
}

type pending struct {
	factor *Expr
	next   *pending
}

type extrema struct {
	known     bool
	low, high int64
}

type memo struct {
	key          powers
	ready, empty bool
	sums         []amount
}

type branch struct {
	rows            []Row
	active          int
	blocked         []bool
	limits          [4]extrema
	children, scope uint8
	link            grouping
	counts, recent  memo
}

type query struct {
	arithmetic
	nodes [8]branch
	edges []Edge
	terms []term
}

func (b *branch) bounds(field int) (int64, int64) {
	mm := &b.limits[field]
	if !mm.known {
		lo, hi := b.rows[0][field], b.rows[0][field]
		for i := 1; i < len(b.rows); i++ {
			x := b.rows[i][field]
			if x < lo {
				lo = x
			}
			if x > hi {
				hi = x
			}
		}
		*mm = extrema{true, lo, hi}
	}
	return mm.low, mm.high
}

// Pass pending multipliers through both arms of a sum. Only a split
// needs to copy an already wide coefficient.
func (q *query) collect(e *Expr, rest *pending, key powers, weight amount) {
	for {
		switch e.Op {
		case "+", "-":
			q.collect(e.L, rest, key, weight.clone())
			if e.Op == "-" {
				q.multiply(&weight, amount{small: -1})
			}
			e = e.R
			continue
		case "*":
			q.collect(e.L, &pending{e.R, rest}, key, weight)
			return
		case "int":
			q.multiply(&weight, amount{small: e.Value})
		case "col":
			t, f := e.Table, e.Field
			// An equality lets all matching selections use its parent key.
			for t > 0 && len(q.nodes[t].rows) != 1 {
				edge := q.edges[t-1]
				if edge.Op != "==" || edge.Right != f {
					break
				}
				t, f = edge.Parent, edge.Left
			}
			node := &q.nodes[t]
			rows := node.rows
			v := rows[0][f]
			if v == rows[len(rows)-1][f] && v == rows[len(rows)/2][f] {
				lo, hi := node.bounds(f)
				if lo == hi {
					q.multiply(&weight, amount{small: lo})
					break
				}
			}
			key[t] += 1 << (6 * f)
		}
		if weight.zero() {
			return
		}
		if rest == nil {
			break
		}
		e, rest = rest.factor, rest.next
	}
	for i := range q.terms {
		if q.terms[i].fields == key {
			q.add(&q.terms[i].coefficient, weight)
			return
		}
	}
	q.terms = append(q.terms, term{key, weight})
}

const (
	independent = iota
	equality
	inequality
	cumulative
)

// Slot zero is reserved for an absent key. For != it becomes the total.
// Only the 1..16384 possible nonzero slot indices need representation.
type grouping struct {
	kind      int
	slots     int
	put, read []uint16
}

func equalGroups(parent, child []Row, e Edge) grouping {
	g := grouping{kind: equality, put: make([]uint16, len(child)), read: make([]uint16, len(parent))}
	if e.Op == "!=" {
		g.kind = inequality
	}
	small, bigSide := parent, child
	sf, bf := e.Left, e.Right
	smallIDs, bigIDs := g.read, g.put
	if len(child) < len(parent) {
		small, bigSide = child, parent
		sf, bf = bf, sf
		smallIDs, bigIDs = bigIDs, smallIDs
	}
	// Only a key present on both sides earns a bucket.
	index := make(map[int64]uint16, len(small))
	for i := range small {
		index[small[i][sf]] = 0
	}
	for i := range bigSide {
		x := bigSide[i][bf]
		id, found := index[x]
		if !found {
			continue
		}
		if id == 0 {
			g.slots++
			id = uint16(g.slots)
			index[x] = id
		}
		bigIDs[i] = id
	}
	for i := range small {
		smallIDs[i] = index[small[i][sf]]
	}
	return g
}

// Normalize the predicate to sign*parent >= sign*child + strict.
// Integer keys and their one-step shifts fit even a 32-bit int.
func orderedGroups(parent, child []Row, e Edge, sign, strict int) grouping {
	g := grouping{kind: cumulative, put: make([]uint16, len(child)), read: make([]uint16, len(parent))}
	byParent := len(parent) <= len(child)
	source, field := parent, e.Left
	if !byParent {
		source, field = child, e.Right
	}
	keys := make([]int, len(source))
	for i := range source {
		keys[i] = sign * int(source[i][field])
	}
	sort.Ints(keys)
	cuts := make([]uint16, len(keys)+1)
	// Record only distinct useful thresholds. Duplicate keys cannot be
	// separated by a legal cut, even when the source has repeated rows.
	if byParent {
		for i := range child {
			j := sort.SearchInts(keys, sign*int(child[i][e.Right])+strict)
			if j < len(keys) {
				g.put[i] = uint16(j + 1)
				cuts[j+1] = 1
			}
		}
	} else {
		for i := range parent {
			j := sort.SearchInts(keys, sign*int(parent[i][e.Left])+1-strict)
			g.read[i] = uint16(j)
			if j > 0 {
				cuts[j] = 1
			}
		}
	}
	for j := 1; j < len(cuts); j++ {
		cuts[j] += cuts[j-1]
	}
	g.slots = int(cuts[len(keys)])
	if byParent {
		for i, j := range g.put {
			g.put[i] = cuts[j]
		}
		for i := range parent {
			j := sort.SearchInts(keys, sign*int(parent[i][e.Left]))
			g.read[i] = cuts[j+1]
		}
	} else {
		for i, j := range g.read {
			g.read[i] = cuts[j]
		}
		for i := range child {
			j := sort.SearchInts(keys, sign*int(child[i][e.Right]))
			// The first queried prefix strictly longer than j contains
			// this row and all its duplicates. Later prefixes reuse it.
			if int(cuts[j]) < g.slots {
				g.put[i] = cuts[j] + 1
			}
		}
	}
	return g
}

func accepts(x int64, op string, y int64) bool {
	switch op {
	case "==":
		return x == y
	case "!=":
		return x != y
	case "<":
		return x < y
	case "<=":
		return x <= y
	case ">":
		return x > y
	default:
		return x >= y
	}
}

// When the opposite endpoint is constant, the edge becomes a local filter.
// Raw row numbers stay unchanged, including for plans already built.
func (b *branch) filter(field int, op string, fixed int64, fixedLeft bool) bool {
	for i := range b.rows {
		if b.blocked != nil && b.blocked[i] {
			continue
		}
		x, y := b.rows[i][field], fixed
		if fixedLeft {
			x, y = y, x
		}
		if !accepts(x, op, y) {
			if b.blocked == nil {
				b.blocked = make([]bool, len(b.rows))
			}
			b.blocked[i] = true
			b.active--
		}
	}
	return b.active != 0
}

func connect(parent, child *branch, e Edge) (grouping, bool) {
	if e.Op == "*" {
		return grouping{}, true
	}
	pl, ph := parent.bounds(e.Left)
	cl, ch := child.bounds(e.Right)
	if pl == ph {
		if cl == ch {
			return grouping{}, accepts(pl, e.Op, cl)
		}
		return grouping{}, child.filter(e.Right, e.Op, pl, true)
	}
	if cl == ch {
		return grouping{}, parent.filter(e.Left, e.Op, cl, false)
	}
	if e.Op == "==" || e.Op == "!=" {
		if ph < cl || ch < pl {
			return grouping{}, e.Op == "!="
		}
		groups := equalGroups(parent.rows, child.rows, e)
		if groups.slots == 0 {
			return grouping{}, e.Op == "!="
		}
		return groups, true
	}
	sign, strict := 1, 0
	if e.Op == "<" || e.Op == "<=" {
		sign = -1
		pl, ph, cl, ch = -ph, -pl, -ch, -cl
	}
	if e.Op == "<" || e.Op == ">" {
		strict = 1
	}
	if ph < cl+int64(strict) {
		return grouping{}, false
	}
	if pl >= ch+int64(strict) {
		return grouping{}, true
	}
	return orderedGroups(parent.rows, child.rows, e, sign, strict), true
}

type input struct {
	read []uint16
	sums []amount
}

type power struct {
	field    int
	exponent uint32
}

// Compute local products only on surviving rows. Fold the first plain
// field into the initial value and exponentiate repeated fields by squaring.
func (m *arithmetic) reduce(b *branch, code uint32, children []input, out []amount) {
	var factors [4]power
	nf, first := 0, -1
	for j := 0; code != 0; j++ {
		p := code & 63
		code >>= 6
		if p == 0 {
			continue
		}
		if p == 1 && first < 0 {
			first = j
		} else {
			factors[nf] = power{j, p}
			nf++
		}
	}
	var value, base amount
	kind := b.link.kind
rows:
	for i := range b.rows {
		if b.blocked != nil && b.blocked[i] {
			continue
		}
		var slot uint16
		if kind != independent {
			slot = b.link.put[i]
			if slot == 0 && kind != inequality {
				continue
			}
		}
		start := int64(1)
		if first >= 0 {
			start = b.rows[i][first]
			if start == 0 {
				continue
			}
		}
		if nf == 0 {
			if len(children) == 0 {
				m.add(&out[slot], amount{small: start})
				continue
			}
			if start == 1 && len(children) == 1 {
				in := &children[0]
				m.add(&out[slot], in.sums[in.read[i]])
				continue
			}
		}
		value.reset(start)
		for j := range children {
			in := &children[j]
			x := in.sums[in.read[i]]
			if x.zero() {
				continue rows
			}
			if x.wide != nil || x.small != 1 {
				m.multiply(&value, x)
			}
		}
		for j := 0; j < nf; j++ {
			factor := factors[j]
			x := b.rows[i][factor.field]
			if x == 0 {
				continue rows
			}
			if x == 1 {
				continue
			}
			base.reset(x)
			for p := factor.exponent; ; {
				if p&1 != 0 {
					m.multiply(&value, base)
				}
				p >>= 1
				if p == 0 {
					break
				}
				m.multiply(&base, base)
			}
		}
		m.add(&out[slot], value)
	}
	switch kind {
	case cumulative:
		for i := 2; i < len(out); i++ {
			m.add(&out[i], out[i-1])
		}
	case inequality:
		for i := 1; i < len(out); i++ {
			m.add(&out[0], out[i])
		}
		for i := 1; i < len(out); i++ {
			m.complement(&out[i], out[0])
		}
	}
}

// A zero restriction asks for counts. Keep those only if requested,
// alongside one reusable vector for the last nonconstant restriction.
func (q *query) project(id int, key powers) []amount {
	b := &q.nodes[id]
	var part powers
	for mask := b.scope; mask != 0; mask &= mask - 1 {
		i := bits.TrailingZeros8(mask)
		part[i] = key[i]
	}
	cache := &b.recent
	if part == (powers{}) {
		cache = &b.counts
	}
	if cache.ready && cache.key == part {
		if cache.empty {
			return nil
		}
		return cache.sums
	}
	cache.key = part
	cache.ready, cache.empty = true, true
	var sources [7]input
	used := 0
	for kids := b.children; kids != 0; kids &= kids - 1 {
		j := bits.TrailingZeros8(kids)
		values := q.project(j, key)
		if values == nil {
			return nil
		}
		sources[used] = input{q.nodes[j].link.read, values}
		used++
	}
	if cache.sums == nil {
		cache.sums = make([]amount, b.link.slots+1)
	} else {
		for i := range cache.sums {
			cache.sums[i].reset(0)
		}
	}
	q.reduce(b, key[id], sources[:used], cache.sums)
	for _, value := range cache.sums {
		if !value.zero() {
			cache.empty = false
			return cache.sums
		}
	}
	return nil
}

// Solve returns a fresh exact sum over the matching physical selections.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	var q query
	q.edges = edges
	for i, rows := range tables {
		if len(rows) == 0 {
			return new(big.Int)
		}
		q.nodes[i] = branch{rows: rows, active: len(rows), scope: 1 << i}
	}
	q.collect(expr, nil, powers{}, amount{small: 1})
	active := q.terms[:0]
	for _, t := range q.terms {
		if !t.coefficient.zero() {
			active = append(active, t)
		}
	}
	if len(active) == 0 {
		return new(big.Int)
	}

	// Disconnect unrestricted edges. Each resulting component contributes
	// just one scalar per monomial, never a repeated array of that scalar.
	roots := uint8(1)
	for i := len(tables) - 1; i > 0; i-- {
		e := edges[i-1]
		parent, child := &q.nodes[e.Parent], &q.nodes[i]
		group, ok := connect(parent, child, e)
		if !ok {
			return new(big.Int)
		}
		if group.kind == independent {
			roots |= 1 << i
		} else {
			child.link = group
			parent.children |= 1 << i
			parent.scope |= child.scope
		}
	}
	var result amount
terms:
	for i := range active {
		t := &active[i]
		for mask := roots; mask != 0; mask &= mask - 1 {
			j := bits.TrailingZeros8(mask)
			b := &q.nodes[j]
			if b.children == 0 && t.fields[j] == 0 {
				q.multiply(&t.coefficient, amount{small: int64(b.active)})
				continue
			}
			sums := q.project(j, t.fields)
			if sums == nil {
				continue terms
			}
			q.multiply(&t.coefficient, sums[0])
		}
		q.add(&result, t.coefficient)
	}
	if result.wide != nil {
		return result.wide
	}
	return big.NewInt(result.small)
}
