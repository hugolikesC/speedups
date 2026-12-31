package engine

import (
	"math/big"
	"math/bits"
	"sort"
)

// Each table contributes four byte-sized exponents. No exponent can exceed
// the 48 leaves of a legal binary tree, so addition cannot carry across fields.
type powers [8]uint32

type term struct {
	fields      powers
	coefficient *big.Int
}

func expand(e *Expr, alias *[32]int) []term {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return []term{{coefficient: big.NewInt(e.Value)}}
	case "col":
		j := alias[4*e.Table+e.Field]
		var p powers
		p[j/4] = 1 << (8 * (j % 4))
		return []term{{fields: p, coefficient: big.NewInt(1)}}
	}

	left := expand(e.L, alias)
	if e.Op == "*" && len(left) == 0 {
		return nil
	}
	right := expand(e.R, alias)
	if e.Op == "*" {
		products := make([]term, 0, len(left)*len(right))
		for _, x := range left {
			for _, y := range right {
				p := x.fields
				for i := range p {
					p[i] += y.fields[i]
				}
				products = append(products, term{p, new(big.Int).Mul(x.coefficient, y.coefficient)})
			}
		}
		return products
	}
	if e.Op == "-" {
		for i := range right {
			right[i].coefficient = new(big.Int).Neg(right[i].coefficient)
		}
	}
	return append(left, right...)
}

func collect(terms []term) []term {
	if len(terms) < 2 {
		return terms
	}
	seen := make(map[powers]int, len(terms))
	merged := terms[:0]
	for _, t := range terms {
		if i, ok := seen[t.fields]; ok {
			merged[i].coefficient = new(big.Int).Add(merged[i].coefficient, t.coefficient)
		} else {
			seen[t.fields] = len(merged)
			merged = append(merged, t)
		}
	}
	out := merged[:0]
	for _, t := range merged {
		if t.coefficient.Sign() != 0 {
			out = append(out, t)
		}
	}
	return out
}

// Cells stay in place. Every promoted cell owns its digits. Resetting the
// active representation leaves that storage available on the next promotion.
type cell struct {
	small int64
	wide  bool
	exact big.Int
}

const maxSigned = 1<<63 - 1
const minSigned = -1 << 63

func (x *cell) reset(v int64) {
	x.small, x.wide = v, false
}

func (x *cell) zero() bool {
	if x.wide {
		return x.exact.Sign() == 0
	}
	return x.small == 0
}

func (x *cell) read(tmp *big.Int) *big.Int {
	if x.wide {
		return &x.exact
	}
	return tmp.SetInt64(x.small)
}

func (x *cell) promote() *big.Int {
	if !x.wide {
		x.exact.SetInt64(x.small)
		x.wide = true
	}
	return &x.exact
}

func (x *cell) add(y *cell, tmp *big.Int) {
	if !x.wide && !y.wide {
		a, b := x.small, y.small
		if (b >= 0 && a <= maxSigned-b) || (b < 0 && a >= minSigned-b) {
			x.small = a + b
			return
		}
	}
	z := x.promote()
	z.Add(z, y.read(tmp))
}

// Replace x with total minus x. Neither branch negates a signed minimum.
func (x *cell) complement(total *cell, tmp *big.Int) {
	if !x.wide && !total.wide {
		a, b := total.small, x.small
		if (b >= 0 && a >= minSigned+b) || (b < 0 && a <= maxSigned+b) {
			x.small = a - b
			return
		}
	}
	z := x.promote()
	z.Sub(total.read(tmp), z)
}

func magnitude(v int64) uint64 {
	if v < 0 {
		return uint64(-(v + 1)) + 1
	}
	return uint64(v)
}

func (x *cell) scale(v int64, tmp *big.Int) {
	if v == 1 {
		return
	}
	if v == 0 {
		x.reset(0)
		return
	}
	if !x.wide {
		hi, lo := bits.Mul64(magnitude(x.small), magnitude(v))
		if hi == 0 && lo <= maxSigned {
			x.small *= v
			return
		}
	}
	z := x.promote()
	z.Mul(z, tmp.SetInt64(v))
}

func (x *cell) multiply(y *cell, tmp *big.Int) {
	if !y.wide {
		x.scale(y.small, tmp)
		return
	}
	z := x.promote()
	z.Mul(z, &y.exact)
}

// One reusable index per parent field. Input values fit even a 32-bit int.
type domain struct {
	keys  []int
	ids   map[int]int
	slots []int
}

func makeDomain(rows []Row, field int, ordered bool) *domain {
	d := &domain{ids: make(map[int]int), slots: make([]int, len(rows))}
	for i := range rows {
		k := int(rows[i][field])
		pos, ok := d.ids[k]
		if !ok {
			pos = len(d.keys)
			d.ids[k] = pos
			d.keys = append(d.keys, k)
		}
		d.slots[i] = pos
	}
	if ordered {
		sort.Ints(d.keys)
		for i, k := range d.keys {
			d.ids[k] = i
		}
		for i := range rows {
			d.slots[i] = d.ids[int(rows[i][field])]
		}
	}
	return d
}

// A child row enters a single bucket. For inequalities the bucket is the
// start of an eligible suffix or the end of an eligible prefix.
func (d *domain) route(op string, k int) int {
	switch op {
	case "==", "!=":
		if j, ok := d.ids[k]; ok {
			return j
		}
		if op == "!=" {
			return len(d.keys) // shared contribution to every parent
		}
		return -1
	case "<":
		return sort.SearchInts(d.keys, k) - 1
	case "<=":
		return sort.SearchInts(d.keys, k+1) - 1
	case ">":
		return sort.SearchInts(d.keys, k+1)
	default: // >=
		return sort.SearchInts(d.keys, k)
	}
}

type node struct {
	rows     []Row
	children []*node
	op       string
	scatter  []int
	gather   []int
	sums     []cell
	mask     powers
	last     powers
	ready    bool
	live     bool
}

func plan(tables [][]Row, edges []Edge) []node {
	var ordered [8][4]bool
	for _, e := range edges {
		if e.Op != "*" && e.Op != "==" && e.Op != "!=" {
			ordered[e.Parent][e.Left] = true
		}
	}
	var domains [8][4]*domain
	nodes := make([]node, len(tables))
	for i, rows := range tables {
		n := &nodes[i]
		n.mask[i] = ^uint32(0)
		n.rows = rows
		if i == 0 || edges[i-1].Op == "*" {
			// Cut independent edges. Multiply the resulting component totals once.
			n.op = "*"
			n.sums = make([]cell, 1)
			continue
		}
		e := edges[i-1]
		parent := &nodes[e.Parent]
		parent.children = append(parent.children, n)
		d := domains[e.Parent][e.Left]
		if d == nil {
			d = makeDomain(parent.rows, e.Left, ordered[e.Parent][e.Left])
			domains[e.Parent][e.Left] = d
		}
		n.op = e.Op
		n.gather = d.slots
		size := len(d.keys)
		if e.Op == "!=" {
			size++
		}
		n.sums = make([]cell, size)
		n.scatter = make([]int, len(rows))
		for j := range rows {
			pos := d.route(e.Op, int(rows[j][e.Right]))
			if pos >= size {
				pos = -1
			}
			n.scatter[j] = pos
		}
	}
	for i := len(nodes) - 1; i > 0; i-- {
		if nodes[i].op != "*" {
			parent := &nodes[edges[i-1].Parent]
			for j, v := range nodes[i].mask {
				parent.mask[j] |= v
			}
		}
	}
	return nodes
}

// Expand field multiplicities once for the whole row scan.
func indices(code uint32, dst *[48]int) int {
	used := 0
	for j := 0; code != 0; j++ {
		for k := int(code & 255); k > 0; k-- {
			dst[used] = j
			used++
		}
		code >>= 8
	}
	return used
}

func (n *node) accumulate(code uint32, tmp *big.Int) {
	for i := range n.sums {
		n.sums[i].reset(0)
	}
	var fields [48]int
	count := indices(code, &fields)
	if len(n.children) == 0 && count <= 2 {
		// At most 16384 summands of absolute value at most 10^12 per bucket.
		if count == 0 && n.scatter == nil {
			n.sums[0].small = int64(len(n.rows))
			return
		}
		for i := range n.rows {
			bucket := 0
			if n.scatter != nil {
				bucket = n.scatter[i]
				if bucket < 0 {
					continue
				}
			}
			v := int64(1)
			if count > 0 {
				v = n.rows[i][fields[0]]
				if count == 2 {
					v *= n.rows[i][fields[1]]
				}
			}
			n.sums[bucket].small += v
		}
		return
	}
	// The first three factors have absolute product at most 10^18.
	first := count
	if first > 3 {
		first = 3
	}
	var weight cell
rows:
	for i := range n.rows {
		bucket := 0
		if n.scatter != nil {
			bucket = n.scatter[i]
			if bucket < 0 {
				continue
			}
		}
		row := &n.rows[i]
		local := int64(1)
		for _, j := range fields[:first] {
			local *= row[j]
		}
		if local == 0 {
			continue
		}
		weight.reset(local)
		for _, j := range fields[first:count] {
			if row[j] == 0 {
				continue rows
			}
			weight.scale(row[j], tmp)
		}
		for _, child := range n.children {
			factor := &child.sums[child.gather[i]]
			if factor.zero() {
				continue rows
			}
			weight.multiply(factor, tmp)
		}
		n.sums[bucket].add(&weight, tmp)
	}
}

func (n *node) finish(tmp *big.Int) bool {
	a := n.sums
	switch n.op {
	case ">", ">=":
		for i := 1; i < len(a); i++ {
			a[i].add(&a[i-1], tmp)
		}
	case "<", "<=":
		for i := len(a) - 2; i >= 0; i-- {
			a[i].add(&a[i+1], tmp)
		}
	case "!=":
		var total cell
		for i := range a {
			total.add(&a[i], tmp)
		}
		// A signed zero total can still have nonzero complements.
		a = a[:len(a)-1]
		for i := range a {
			a[i].complement(&total, tmp)
		}
	}
	for i := range a {
		if !a[i].zero() {
			return true
		}
	}
	return false
}

// Solve sums the expression over physical row tuples. No input or computed
// result is retained across invocations.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	answer := new(big.Int)
	for _, rows := range tables {
		if len(rows) == 0 {
			return answer
		}
	}
	var alias [32]int
	for i := range alias {
		alias[i] = i
	}
	for i, e := range edges {
		if e.Op == "==" {
			alias[4*(i+1)+e.Right] = alias[4*e.Parent+e.Left]
		}
	}
	terms := collect(expand(expr, &alias))
	if len(terms) == 0 {
		return answer
	}
	nodes := plan(tables, edges)
	var contribution, tmp big.Int
termsLoop:
	for _, t := range terms {
		contribution.Set(t.coefficient)
		for i := len(nodes) - 1; i >= 0; i-- {
			n := &nodes[i]
			var signature powers
			for j, mask := range n.mask {
				signature[j] = t.fields[j] & mask
			}
			// Only the last message per node survives. This bounds memory
			// independently of how many distinct terms use a large table.
			if !n.ready || n.last != signature {
				n.accumulate(signature[i], &tmp)
				n.live = n.finish(&tmp)
				n.last, n.ready = signature, true
			}
			if !n.live {
				continue termsLoop
			}
			if n.op == "*" {
				contribution.Mul(&contribution, n.sums[0].read(&tmp))
			}
		}
		answer.Add(answer, &contribution)
	}
	return answer
}
