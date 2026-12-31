// Package engine computes exact scalar polynomial sums on comparison trees.
package engine

import (
	"math/big"
	"sort"
)

// Wide values are immutable once published. Leaving one bit of headroom
// keeps inline sums and differences safe before normalization.
const inlineLimit int64 = (1 << 62) - 1

type amount struct {
	word int64
	wide *big.Int
}

func smallOrWide(v int64) amount {
	if -inlineLimit <= v && v <= inlineLimit {
		return amount{word: v}
	}
	return amount{wide: big.NewInt(v)}
}

func normalize(z *big.Int) amount {
	if z.IsInt64() {
		v := z.Int64()
		if -inlineLimit <= v && v <= inlineLimit {
			return amount{word: v}
		}
	}
	return amount{wide: z}
}

// The caller must only read the returned pointer.
func (a amount) read(temp *big.Int) *big.Int {
	if a.wide != nil {
		return a.wide
	}
	return temp.SetInt64(a.word)
}

func add(a, b amount) amount {
	if a.wide == nil && b.wide == nil {
		return smallOrWide(a.word + b.word)
	}
	if a == (amount{}) {
		return b
	}
	if b == (amount{}) {
		return a
	}
	var x, y big.Int
	return normalize(new(big.Int).Add(a.read(&x), b.read(&y)))
}

func subtract(a, b amount) amount {
	if a.wide == nil && b.wide == nil {
		return smallOrWide(a.word - b.word)
	}
	if b == (amount{}) {
		return a
	}
	var x, y big.Int
	return normalize(new(big.Int).Sub(a.read(&x), b.read(&y)))
}

func multiply(a, b amount) amount {
	if a == (amount{}) || b == (amount{}) {
		return amount{}
	}
	if a.word == 1 {
		return b
	}
	if b.word == 1 {
		return a
	}
	if a.wide == nil && b.wide == nil {
		u, v := a.word, b.word
		if u < 0 {
			u = -u
		}
		if v < 0 {
			v = -v
		}
		if (u < 1<<31 && v < 1<<31) || u <= inlineLimit/v {
			return amount{word: a.word * b.word}
		}
	}
	var x, y big.Int
	return normalize(new(big.Int).Mul(a.read(&x), b.read(&y)))
}

// Each byte counts occurrences of one field. With at most 48 leaves,
// multiplying terms by adding their packed exponents cannot carry.
type powers [8]uint32

type term struct {
	fields powers
	coeff  amount
}

func merge(out []term, item term) []term {
	if item.coeff == (amount{}) {
		return out
	}
	for i := range out {
		if out[i].fields == item.fields {
			out[i].coeff = add(out[i].coeff, item.coeff)
			if out[i].coeff == (amount{}) {
				out[i] = out[len(out)-1]
				return out[:len(out)-1]
			}
			return out
		}
	}
	return append(out, item)
}

func expand(e *Expr, tables [][]Row) []term {
	if e.Op == "int" || e.Op == "col" {
		var t term
		if e.Op == "int" {
			t.coeff.word = e.Value
		} else if len(tables[e.Table]) == 1 {
			t.coeff.word = tables[e.Table][0][e.Field]
		} else {
			t.coeff.word = 1
			t.fields[e.Table] = 1 << (8 * e.Field)
		}
		if t.coeff.word == 0 {
			return nil
		}
		return []term{t}
	}
	a := expand(e.L, tables)
	if e.Op == "*" && len(a) == 0 {
		return nil
	}
	b := expand(e.R, tables)
	if e.Op != "*" {
		for _, t := range b {
			if e.Op == "-" {
				t.coeff = subtract(amount{}, t.coeff)
			}
			a = merge(a, t)
		}
		return a
	}
	out := make([]term, 0, len(a)*len(b))
	for _, x := range a {
		for _, y := range b {
			t := term{coeff: multiply(x.coeff, y.coeff)}
			for i := range t.fields {
				t.fields[i] = x.fields[i] + y.fields[i]
			}
			out = merge(out, t)
		}
	}
	return out
}

// A slot is at most 16384. Entry i holds the bucket or probe for the
// comparison on child i. Entry zero marks a row rejected by a comparison.
type signature [8]uint16

type node struct {
	id        int
	rows      []Row
	op        string
	children  []*node
	scope     uint16
	slots     []signature
	injective bool
	// For a compressed table, group IDs start at one. Zero means rejected.
	membership []uint16
	counts     []uint16
	local      []amount
	localCode  uint32
	// Retain only the last projection onto this subtree.
	ready    bool
	previous powers
	sums     []amount
}

// Index the smaller input. For ordered comparisons negate both sides of <
// and <= so the normalized parent threshold always accepts a prefix.
func connect(parent, child *node, edge Edge) bool {
	if parent.slots == nil {
		parent.slots = make([]signature, len(parent.rows))
	}
	child.slots = make([]signature, len(child.rows))
	child.op = edge.Op
	indexed, other := parent, child
	a, b := edge.Left, edge.Right
	byParent := len(parent.rows) <= len(child.rows)
	if !byParent {
		indexed, other = other, indexed
		a, b = b, a
	}
	ordered := edge.Op != "==" && edge.Op != "!="
	reverse := edge.Op == "<" || edge.Op == "<="
	strict := edge.Op == "<" || edge.Op == ">"
	ids := make(map[int]uint16, len(indexed.rows))
	var keys []int
	if ordered {
		keys = make([]int, 0, len(indexed.rows))
	}
	for i := range indexed.rows {
		key := int(indexed.rows[i][a])
		if reverse {
			key = -key
		}
		slot := ids[key]
		if slot == 0 {
			slot = uint16(len(ids) + 1)
			ids[key] = slot
			if ordered {
				keys = append(keys, key)
			}
		}
		indexed.slots[i][child.id] = slot
	}
	if len(ids) == len(indexed.rows) {
		indexed.injective = true
	}
	if ordered {
		sort.Ints(keys)
		// Translate discovery IDs to sorted positions once per distinct key.
		ranks := make([]uint16, len(keys)+1)
		for j, key := range keys {
			ranks[ids[key]] = uint16(j + 1)
		}
		for i := range indexed.slots {
			indexed.slots[i][child.id] = ranks[indexed.slots[i][child.id]]
		}
	}
	anyPair := false
	for i := range other.rows {
		key := int(other.rows[i][b])
		var slot uint16
		if !ordered {
			slot = ids[key]
		} else {
			if reverse {
				key = -key
			}
			// With integer keys, lower_bound(k+1) is upper_bound(k).
			// Raw keys have magnitude at most one million.
			if byParent == strict {
				key++
			}
			at := sort.SearchInts(keys, key)
			if byParent {
				// First accepting parent, if one exists.
				if at < len(keys) {
					slot = uint16(at + 1)
				}
			} else {
				// Number of accepted distinct child keys.
				slot = uint16(at)
			}
		}
		other.slots[i][child.id] = slot
		if slot == 0 && edge.Op != "!=" {
			other.slots[i][0] = 1
		} else {
			anyPair = true
		}
	}
	if !anyPair {
		return false
	}
	child.sums = make([]amount, len(ids)+1)
	parent.children = append(parent.children, child)
	return true
}

// Rows with identical incoming buckets and child probes have the same
// neighbours. A leaf already accumulates directly into its incoming bins.
func (n *node) compact() bool {
	if n.injective || len(n.children) == 0 {
		return true
	}
	member := make([]uint16, len(n.rows))
	var single []uint16
	var multi map[signature]uint16
	childID := n.children[0].id
	if n.op == "*" && len(n.children) == 1 {
		single = make([]uint16, len(n.children[0].sums))
	} else {
		multi = make(map[signature]uint16)
	}
	groups := n.slots[:0]
	for row, sig := range n.slots {
		if sig[0] != 0 {
			continue
		}
		var id uint16
		if single != nil {
			id = single[sig[childID]]
		} else {
			id = multi[sig]
		}
		if id == 0 {
			groups = append(groups, sig)
			n.counts = append(n.counts, 0)
			id = uint16(len(groups))
			if single != nil {
				single[sig[childID]] = id
			} else {
				multi[sig] = id
			}
		}
		n.counts[id-1]++
		member[row] = id
	}
	if len(groups) == 0 {
		return false
	}
	if len(groups) == len(n.rows) {
		n.counts = nil
	} else {
		n.membership = member
		n.slots = groups
	}
	return true
}

func (p powers) project(scope uint16) powers {
	for i := range p {
		if scope&(1<<i) == 0 {
			p[i] = 0
		}
	}
	return p
}

func rowProduct(r *Row, fields []byte) amount {
	switch len(fields) {
	case 0:
		return amount{word: 1}
	case 1:
		return amount{word: r[fields[0]]}
	case 2:
		return amount{word: r[fields[0]] * r[fields[1]]}
	}
	// Each chunk contains at most three inputs, hence at most 10^18.
	out := amount{word: 1}
	for len(fields) > 3 {
		v := r[fields[0]] * r[fields[1]] * r[fields[2]]
		if v == 0 {
			return amount{}
		}
		out = multiply(out, amount{word: v})
		fields = fields[3:]
	}
	v := int64(1)
	for _, f := range fields {
		v *= r[f]
	}
	return multiply(out, amount{word: v})
}

// Only accumulate physical rows of a single table here. With at most 16384
// rows and two fields the absolute sum is at most 16384 * 10^12, below 2^62.
func (a *amount) addRow(r *Row, fields []byte) {
	switch len(fields) {
	case 0:
		a.word++
	case 1:
		a.word += r[fields[0]]
	case 2:
		a.word += r[fields[0]] * r[fields[1]]
	default:
		*a = add(*a, rowProduct(r, fields))
	}
}

func (n *node) moments(code uint32, fields []byte) {
	if code == 0 || code == n.localCode {
		return
	}
	n.localCode = code
	if n.local == nil {
		n.local = make([]amount, len(n.slots))
	} else {
		for j := range n.local {
			n.local[j] = amount{}
		}
	}
	for i, id := range n.membership {
		if id != 0 {
			n.local[id-1].addRow(&n.rows[i], fields)
		}
	}
}

func (n *node) reduce(p powers) {
	if n.ready && n.previous == p {
		return
	}
	n.ready = true
	n.previous = p
	for _, child := range n.children {
		child.reduce(p.project(child.scope))
	}

	code := p[n.id]
	var storage [48]byte
	fields := storage[:0]
	for c, j := code, byte(0); c != 0; c, j = c>>8, j+1 {
		for k := int(c & 255); k > 0; k-- {
			fields = append(fields, j)
		}
	}
	for j := range n.sums {
		n.sums[j] = amount{}
	}
	if n.slots == nil {
		if code == 0 {
			n.sums[0] = amount{word: int64(len(n.rows))}
		} else {
			for i := range n.rows {
				n.sums[0].addRow(&n.rows[i], fields)
			}
		}
		return
	}
	if n.membership != nil {
		n.moments(code, fields)
	}
	for i, sig := range n.slots {
		if sig[0] != 0 {
			continue
		}
		if len(n.children) == 0 {
			n.sums[sig[n.id]].addRow(&n.rows[i], fields)
			continue
		}
		var v amount
		if n.membership == nil {
			v = rowProduct(&n.rows[i], fields)
		} else if code == 0 {
			v.word = int64(n.counts[i])
		} else {
			v = n.local[i]
		}
		for _, child := range n.children {
			v = multiply(v, child.sums[sig[child.id]])
			if v == (amount{}) {
				break
			}
		}
		k := sig[n.id]
		n.sums[k] = add(n.sums[k], v)
	}

	switch n.op {
	case "*", "==":
		return
	case "!=":
		// Slot zero includes children whose key no indexed parent has.
		// A parent with no indexed child uses the total in slot zero.
		for k := 1; k < len(n.sums); k++ {
			n.sums[0] = add(n.sums[0], n.sums[k])
		}
		for k := 1; k < len(n.sums); k++ {
			n.sums[k] = subtract(n.sums[0], n.sums[k])
		}
	default:
		for k := 1; k < len(n.sums); k++ {
			n.sums[k] = add(n.sums[k], n.sums[k-1])
		}
	}
}

// Eliminate an independent component before processing the remaining terms.
// Equal residual products can then combine or cancel across the cut.
func contract(root *node, terms []term) []term {
	cache := make(map[powers]amount)
	out := make([]term, 0, len(terms))
	for _, t := range terms {
		projected := t.fields.project(root.scope)
		value, ok := cache[projected]
		if !ok {
			root.reduce(projected)
			value = root.sums[0]
			cache[projected] = value
		}
		for i, v := range projected {
			if v != 0 {
				t.fields[i] = 0
			}
		}
		t.coeff = multiply(t.coeff, value)
		out = merge(out, t)
	}
	return out
}

// Solve returns one exact sum, with a separate contribution per physical match.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	for _, rows := range tables {
		if len(rows) == 0 {
			return new(big.Int)
		}
	}
	terms := expand(expr, tables)
	if len(terms) == 0 {
		return new(big.Int)
	}

	nodes := make([]node, len(tables))
	for i, rows := range tables {
		n := &nodes[i]
		n.id, n.rows, n.op, n.scope = i, rows, "*", 1<<i
		if i != 0 && edges[i-1].Op != "*" {
			e := edges[i-1]
			if !connect(&nodes[e.Parent], n, e) {
				return new(big.Int)
			}
		} else {
			n.sums = make([]amount, 1)
		}
	}
	for i := len(nodes) - 1; i > 0; i-- {
		if nodes[i].op != "*" {
			nodes[edges[i-1].Parent].scope |= nodes[i].scope
		}
	}
	// Fold isolated tables before trees so a scalar cancellation can
	// eliminate pending terms without reducing their connected components.
	roots := make([]*node, 0, len(tables))
	for i := range nodes {
		n := &nodes[i]
		if n.op == "*" && len(n.children) == 0 {
			roots = append(roots, n)
		}
	}
	for i := range nodes {
		n := &nodes[i]
		if !n.compact() {
			return new(big.Int)
		}
		if n.op == "*" && len(n.children) != 0 {
			roots = append(roots, n)
		}
	}
	for len(roots) > 1 && len(terms) > 1 {
		terms = contract(roots[0], terms)
		roots = roots[1:]
		if len(terms) == 0 {
			return new(big.Int)
		}
	}
	var total amount
	for _, t := range terms {
		value := t.coeff
		for _, root := range roots {
			root.reduce(t.fields)
			value = multiply(value, root.sums[0])
			if value == (amount{}) {
				break
			}
		}
		total = add(total, value)
	}
	var result big.Int
	return total.read(&result)
}
