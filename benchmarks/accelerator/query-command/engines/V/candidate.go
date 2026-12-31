package engine

import (
	"math/big"
	"math/bits"
	"sort"
)

// Each table has four byte-sized exponents. No expression has more than
// 48 leaves, so addition of packed powers cannot carry between fields.
type powers [8]uint32

type summand struct {
	key    powers
	weight *big.Int
}

func expand(e *Expr) []summand {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return []summand{{weight: big.NewInt(e.Value)}}
	case "col":
		var key powers
		key[e.Table] = uint32(1) << (8 * e.Field)
		return []summand{{key, big.NewInt(1)}}
	}
	a, b := expand(e.L), expand(e.R)
	if e.Op != "*" {
		if e.Op == "-" {
			for i := range b {
				b[i].weight.Neg(b[i].weight)
			}
		}
		return append(a, b...)
	}
	out := make([]summand, 0, len(a)*len(b))
	for _, x := range a {
		for _, y := range b {
			key := x.key
			for i, v := range y.key {
				key[i] += v
			}
			out = append(out, summand{key, new(big.Int).Mul(x.weight, y.weight)})
		}
	}
	return out
}

func polynomial(e *Expr) []summand {
	terms := expand(e)
	if len(terms) < 2 {
		return terms
	}
	positions := make(map[powers]int, len(terms))
	unique := terms[:0]
	for _, t := range terms {
		if i, ok := positions[t.key]; ok {
			unique[i].weight.Add(unique[i].weight, t.weight)
		} else {
			positions[t.key] = len(unique)
			unique = append(unique, t)
		}
	}
	nonzero := unique[:0]
	for _, t := range unique {
		if t.weight.Sign() != 0 {
			nonzero = append(nonzero, t)
		}
	}
	return nonzero
}

// place maps each child row to its bucket (-1 discards that row).
// pick maps each parent row to a finished summary. A nil pick cuts the
// edge into independent components. Zero slots means the join is empty.
type projection struct {
	place, pick        []int
	slots              int
	prefix, complement bool
}

func plan(parent, child []Row, edge Edge) projection {
	independent := projection{slots: 1}
	if edge.Op == "*" {
		return independent
	}
	link := projection{place: make([]int, len(child)), pick: make([]int, len(parent))}
	short, long := child, parent
	a, b := edge.Right, edge.Left
	ids, lookups := link.place, link.pick
	childFirst := len(child) <= len(parent)
	if !childFirst {
		short, long = long, short
		a, b = b, a
		ids, lookups = lookups, ids
	}
	any, all := false, true
	if edge.Op == "==" || edge.Op == "!=" {
		// Slot zero denotes keys absent from the indexed side.
		labels := make(map[int64]int, len(short))
		for i := range short {
			key := short[i][a]
			id := labels[key]
			if id == 0 {
				id = len(labels) + 1
				labels[key] = id
			}
			ids[i] = id
		}
		for i := range long {
			id := labels[long[i][b]]
			lookups[i] = id
			any = any || id != 0
			all = all && id != 0
		}
		link.complement = edge.Op == "!="
		if !any || (all && len(labels) == 1) {
			if any != link.complement {
				return independent
			}
			return projection{}
		}
		if !childFirst && !link.complement {
			for i, id := range link.place {
				if id == 0 {
					link.place[i] = -1
				}
			}
		}
		link.slots = len(labels) + 1
		return link
	}

	// Negating both keys reduces the four orders to parent > or >= child.
	// Only bounded input keys and ranks use machine-sized int.
	sign, inclusive := 1, 0
	if edge.Op == "<" || edge.Op == "<=" {
		sign = -1
	}
	if edge.Op == "<=" || edge.Op == ">=" {
		inclusive = 1
	}
	keys := make([]int, len(short))
	for i := range short {
		keys[i] = sign * int(short[i][a])
	}
	sort.Ints(keys)
	distinct := keys[:0]
	for _, k := range keys {
		if len(distinct) == 0 || k != distinct[len(distinct)-1] {
			distinct = append(distinct, k)
		}
	}
	for i := range short {
		ids[i] = 1 + sort.SearchInts(distinct, sign*int(short[i][a]))
	}
	for i := range long {
		key := sign * int(long[i][b])
		if childFirst {
			// A parent reads the prefix of all qualifying child keys.
			rank := sort.SearchInts(distinct, key+inclusive)
			lookups[i] = rank
			any = any || rank > 0
			all = all && rank == len(distinct)
		} else {
			// Start this child's contribution at its first qualifying parent.
			pos := sort.SearchInts(distinct, key+1-inclusive)
			all = all && pos == 0
			if pos == len(distinct) {
				lookups[i] = -1
			} else {
				lookups[i] = pos + 1
				any = true
			}
		}
	}
	if !any {
		return projection{}
	}
	if all {
		return independent
	}
	link.slots = len(distinct) + 1
	link.prefix = true
	return link
}

// Before evaluation, 2^bound covers every partial sum in magnitude.
// Later a parent may tighten it to cover just the finished slots.
type moment struct {
	bound    int
	measured bool
	small    []int64
	wide     []big.Int
}

func (m *moment) at(i int, tmp *big.Int) *big.Int {
	if m.bound <= 62 {
		return tmp.SetInt64(m.small[i])
	}
	return &m.wide[i]
}

// Only called on a finished narrow summary, so negation is safe.
func (m *moment) slotBound() int {
	if !m.measured {
		limit := int64(1)
		for _, x := range m.small {
			if x < 0 {
				x = -x
			}
			if x > limit {
				limit = x
			}
		}
		m.bound = bits.Len64(uint64(limit - 1))
		m.measured = true
	}
	return m.bound
}

type node struct {
	projection
	rows        []Row
	children    []int
	members     []int
	last        powers
	count, work moment
	width       [4]int
}

type input struct {
	summary *moment
	pick    []int
}

// Cache one plus the least nonnegative exponent bounding this field.
// This scan is only needed when the domain bound would force big integers.
func (n *node) fieldBound(f uint8) int {
	if n.width[f] == 0 {
		limit := int64(1)
		for i := range n.rows {
			x := n.rows[i][f]
			if x < 0 {
				x = -x
			}
			if x > limit {
				limit = x
			}
		}
		n.width[f] = 1 + bits.Len64(uint64(limit-1))
	}
	return n.width[f] - 1
}

func sumBound(n *node, fields []uint8, inputs []input) int {
	// Factors have magnitude below 2^20. Each child supplies one sum
	// per row. All prefix and complement slots represent subsets.
	rows := bits.Len(uint(len(n.rows) - 1))
	bound := rows + 20*len(fields)
	native := true
	for _, in := range inputs {
		bound += in.summary.bound
		native = native && in.summary.bound <= 62
	}
	if bound <= 62 || !native {
		return bound
	}
	// Tighten using the actual inputs only when a narrower result can
	// be used without converting a wide child array.
	tight := rows
	for _, in := range inputs {
		tight += in.summary.slotBound()
		if tight > 62 {
			return bound
		}
	}
	for _, f := range fields {
		tight += n.fieldBound(f)
		if tight > 62 {
			return bound
		}
	}
	return tight
}

func narrow(n *node, fields []uint8, inputs []input, m *moment) {
	if m.small == nil {
		m.small = make([]int64, n.slots)
	} else {
		for i := range m.small {
			m.small[i] = 0
		}
	}
	dst := m.small
	if n.place == nil && len(fields) == 0 && len(inputs) == 0 {
		dst[0] = int64(len(n.rows))
		return
	}
	for i := range n.rows {
		bucket := 0
		if n.place != nil {
			bucket = n.place[i]
			if bucket < 0 {
				continue
			}
		}
		value := int64(1)
		for _, f := range fields {
			value *= n.rows[i][f]
		}
		for _, in := range inputs {
			value *= in.summary.small[in.pick[i]]
			if value == 0 {
				break
			}
		}
		dst[bucket] += value
	}
	if n.prefix {
		for i := 1; i < len(dst); i++ {
			dst[i] += dst[i-1]
		}
	} else if n.complement {
		for i := 1; i < len(dst); i++ {
			dst[0] += dst[i]
		}
		for i := 1; i < len(dst); i++ {
			dst[i] = dst[0] - dst[i]
		}
	}
}

func exact(n *node, fields []uint8, inputs []input, m *moment) {
	if m.wide == nil {
		m.wide = make([]big.Int, n.slots)
	} else {
		for i := range m.wide {
			m.wide[i].SetInt64(0)
		}
	}
	dst := m.wide
	// At most three raw factors fit even at the field limit.
	first := len(fields)
	if first > 3 {
		first = 3
	}
	var value, tmp big.Int
rows:
	for i := range n.rows {
		bucket := 0
		if n.place != nil {
			bucket = n.place[i]
			if bucket < 0 {
				continue
			}
		}
		start := int64(1)
		for _, f := range fields[:first] {
			start *= n.rows[i][f]
		}
		if start == 0 {
			continue
		}
		value.SetInt64(start)
		for _, f := range fields[first:] {
			x := n.rows[i][f]
			if x == 0 {
				continue rows
			}
			value.Mul(&value, tmp.SetInt64(x))
		}
		for _, in := range inputs {
			x := in.summary.at(in.pick[i], &tmp)
			if x.Sign() == 0 {
				continue rows
			}
			value.Mul(&value, x)
		}
		dst[bucket].Add(&dst[bucket], &value)
	}
	if n.prefix {
		for i := 1; i < len(dst); i++ {
			dst[i].Add(&dst[i], &dst[i-1])
		}
	} else if n.complement {
		for i := 1; i < len(dst); i++ {
			dst[0].Add(&dst[0], &dst[i])
		}
		for i := 1; i < len(dst); i++ {
			dst[i].Sub(&dst[0], &dst[i])
		}
	}
}

// Store the count and the last nonconstant moment per subtree. A new term
// can reuse either without materializing one output array per monomial.
func collect(nodes []node, table int, key powers) *moment {
	n := &nodes[table]
	var local powers
	for _, j := range n.members {
		local[j] = key[j]
	}
	m := &n.work
	if local == (powers{}) {
		m = &n.count
		if m.small != nil || m.wide != nil {
			return m
		}
	} else {
		if n.last == local {
			return m
		}
		n.last = local
	}
	var indices [48]uint8
	degree := 0
	p := key[table]
	for f := uint8(0); p != 0; f++ {
		for k := uint8(p); k != 0; k-- {
			indices[degree] = f
			degree++
		}
		p >>= 8
	}
	var deps [7]input
	for j, child := range n.children {
		sub := collect(nodes, child, key)
		deps[j] = input{sub, nodes[child].pick}
	}
	fields, inputs := indices[:degree], deps[:len(n.children)]
	m.measured = false
	m.bound = sumBound(n, fields, inputs)
	if m.bound <= 62 {
		narrow(n, fields, inputs, m)
	} else {
		exact(n, fields, inputs, m)
	}
	return m
}

// Solve sums the given expression over all qualifying physical row selections.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	for _, t := range tables {
		if len(t) == 0 {
			return new(big.Int)
		}
	}
	terms := polynomial(expr)
	if len(terms) == 0 {
		return new(big.Int)
	}
	nodes := make([]node, len(tables))
	roots := make([]int, 0, len(tables))
	for i, rows := range tables {
		n := &nodes[i]
		n.rows = rows
		n.members = []int{i}
		n.slots = 1
		if i > 0 {
			edge := edges[i-1]
			n.projection = plan(tables[edge.Parent], rows, edge)
			if n.slots == 0 {
				return new(big.Int)
			}
			if n.pick != nil {
				p := &nodes[edge.Parent]
				p.children = append(p.children, i)
				continue
			}
		}
		roots = append(roots, i)
	}
	for i := len(nodes) - 1; i > 0; i-- {
		if nodes[i].pick != nil {
			parent := &nodes[edges[i-1].Parent]
			parent.members = append(parent.members, nodes[i].members...)
		}
	}
	var answer, product, tmp big.Int
	for _, t := range terms {
		product.Set(t.weight)
		for _, root := range roots {
			value := collect(nodes, root, t.key).at(0, &tmp)
			if value.Sign() == 0 {
				product.SetInt64(0)
				break
			}
			product.Mul(&product, value)
		}
		answer.Add(&answer, &product)
	}
	return &answer
}
