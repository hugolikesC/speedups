package engine

import (
	"math/big"
	"math/bits"
	"sort"
)

// A product contains at most 48 leaves. Keep the coefficient separate so
// identical products can cancel before we inspect any join keys.
type sumPowers [8][4]uint8

type sumTerm struct {
	powers sumPowers
	coeff  *big.Int
}

func sumExpand(e *Expr) []sumTerm {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return []sumTerm{{coeff: big.NewInt(e.Value)}}
	case "col":
		t := sumTerm{coeff: big.NewInt(1)}
		t.powers[e.Table][e.Field] = 1
		return []sumTerm{t}
	}
	left, right := sumExpand(e.L), sumExpand(e.R)
	if e.Op != "*" {
		if e.Op == "-" {
			for _, t := range right {
				t.coeff.Neg(t.coeff)
			}
		}
		return append(left, right...)
	}
	result := make([]sumTerm, 0, len(left)*len(right))
	for _, a := range left {
		for _, b := range right {
			t := sumTerm{powers: a.powers, coeff: new(big.Int).Mul(a.coeff, b.coeff)}
			for i, fields := range b.powers {
				for j, count := range fields {
					t.powers[i][j] += count
				}
			}
			result = append(result, t)
		}
	}
	return result
}

func sumCollect(e *Expr) []sumTerm {
	terms := sumExpand(e)
	if len(terms) < 2 {
		return terms
	}
	positions := make(map[sumPowers]int, len(terms))
	unique := terms[:0]
	for _, t := range terms {
		if i, found := positions[t.powers]; found {
			unique[i].coeff.Add(unique[i].coeff, t.coeff)
		} else {
			positions[t.powers] = len(unique)
			unique = append(unique, t)
		}
	}
	kept := unique[:0]
	for _, t := range unique {
		if t.coeff.Sign() != 0 {
			kept = append(kept, t)
		}
	}
	return kept
}

type sumRow struct {
	index int // Physical row, never a distinct row value.
	group int // Destination of the weighted row before combining groups.
}

type sumNode struct {
	input    []Row
	live     []sumRow
	children []*sumNode
	slot     []int // Physical parent row to answer group.
	groups   int
	prefix   bool
	except   bool

	last    [4]uint8
	changed bool
	bound   int // Absolute sum of products is at most 2^bound.
	small   []int64
	large   []big.Int
}

func (n *sumNode) oneKey(field int) (int64, bool) {
	key := n.input[n.live[0].index][field]
	for _, r := range n.live[1:] {
		if n.input[r.index][field] != key {
			return 0, false
		}
	}
	return key, true
}

// A uniform key on either side turns this edge into a local row filter.
func (n *sumNode) filterKey(field int, op string, key int64, keyOnLeft bool) {
	kept := n.live[:0]
	for _, r := range n.live {
		a, b := n.input[r.index][field], key
		if keyOnLeft {
			a, b = b, a
		}
		var keep bool
		switch op {
		case "==":
			keep = a == b
		case "!=":
			keep = a != b
		case "<":
			keep = a < b
		case "<=":
			keep = a <= b
		case ">":
			keep = a > b
		case ">=":
			keep = a >= b
		}
		if keep {
			kept = append(kept, r)
		}
	}
	n.live = kept
}

// Hash only parent keys. Allocate groups only for keys on both sides.
// For !=, group zero contains children that match every parent.
func sumEquality(p, c *sumNode, e Edge) {
	ids := make(map[int64]int, len(p.live))
	for _, r := range p.live {
		ids[p.input[r.index][e.Left]] = 0
	}
	exclude := e.Op == "!="
	count := 0
	retained := c.live[:0]
	for _, r := range c.live {
		key := c.input[r.index][e.Right]
		id, shared := ids[key]
		if !shared {
			if !exclude {
				continue
			}
		} else if id == 0 {
			count++
			id = count
			ids[key] = id
		}
		r.group = id
		if !exclude {
			r.group--
		}
		retained = append(retained, r)
	}
	c.live = retained
	if len(c.live) == 0 || (exclude && count == 0) {
		return
	}
	// The child has at least two distinct keys, so != always has support.
	if exclude {
		c.except = true
		c.groups = count + 1
	} else {
		c.groups = count
	}
	if c.groups > 1 {
		c.slot = make([]int, len(p.input))
	}
	parents := p.live[:0]
	for _, r := range p.live {
		id := ids[p.input[r.index][e.Left]]
		if !exclude && id == 0 {
			continue
		}
		if c.groups > 1 {
			if !exclude {
				id--
			}
			c.slot[r.index] = id
		}
		parents = append(parents, r)
	}
	p.live = parents
}

// Normalize the comparison to parent >= child + strict. All keys, even
// after negation and the unit adjustment, fit a signed 32-bit int.
func sumOrdered(p, c *sumNode, e Edge) {
	sign, strict := 1, 0
	if e.Op == "<" || e.Op == "<=" {
		sign = -1
	}
	if e.Op == "<" || e.Op == ">" {
		strict = 1
	}
	keys := make([]int, len(p.live))
	for i, r := range p.live {
		keys[i] = sign * int(p.input[r.index][e.Left])
	}
	sort.Ints(keys)
	starts := make([]int, len(keys))
	retained := c.live[:0]
	for _, r := range c.live {
		key := sign*int(c.input[r.index][e.Right]) + strict
		k := sort.SearchInts(keys, key)
		if k == len(keys) {
			continue
		}
		starts[k] = 1
		r.group = k
		retained = append(retained, r)
	}
	c.live = retained
	if len(retained) == 0 {
		return
	}
	// Compress thresholds with no new matching child into the previous
	// group. A negative group means no match is possible yet.
	count := 0
	for i, cut := range starts {
		count += cut
		starts[i] = count - 1
	}
	for i := range c.live {
		r := &c.live[i]
		r.group = starts[r.group]
	}
	c.groups = count
	if count > 1 {
		c.prefix = true
		c.slot = make([]int, len(p.input))
	}
	parents := p.live[:0]
	for _, r := range p.live {
		key := sign * int(p.input[r.index][e.Left])
		id := starts[sort.SearchInts(keys, key)]
		if id < 0 {
			continue
		}
		if count > 1 {
			c.slot[r.index] = id
		}
		parents = append(parents, r)
	}
	p.live = parents
}

func sumPlan(tables [][]Row, edges []Edge) []sumNode {
	nodes := make([]sumNode, len(tables))
	for i, table := range tables {
		live := make([]sumRow, len(table))
		for j := range live {
			live[j].index = j
		}
		nodes[i] = sumNode{input: table, live: live, groups: 1}
	}
	for i := len(nodes) - 1; i > 0; i-- {
		e := edges[i-1]
		p, c := &nodes[e.Parent], &nodes[i]
		if e.Op == "*" {
			continue
		}
		if key, ok := p.oneKey(e.Left); ok {
			c.filterKey(e.Right, e.Op, key, true)
		} else if key, ok := c.oneKey(e.Right); ok {
			p.filterKey(e.Left, e.Op, key, false)
		} else if e.Op == "==" || e.Op == "!=" {
			sumEquality(p, c, e)
		} else {
			sumOrdered(p, c, e)
		}
		if len(p.live) == 0 || len(c.live) == 0 {
			return nil
		}
		// If all surviving parents take the same set, this subtree is
		// independent. Multiply its total once at the end of the term.
		if c.groups > 1 {
			p.children = append(p.children, c)
		}
	}
	return nodes
}

// This path runs only when every partial product and sum fits. The bound
// includes all physical rows retained in this component, even combinations
// subsequently disallowed by an edge.
func (n *sumNode) narrow(fields []uint8) {
	if n.small == nil {
		n.small = make([]int64, n.groups)
	} else {
		for i := range n.small {
			n.small[i] = 0
		}
	}
	if n.groups == 1 && len(fields) == 0 && len(n.children) == 0 {
		n.small[0] = int64(len(n.live))
		return
	}
	for _, r := range n.live {
		v := int64(1)
		for _, field := range fields {
			v *= n.input[r.index][field]
		}
		for _, child := range n.children {
			v *= child.small[child.slot[r.index]]
			if v == 0 {
				break
			}
		}
		n.small[r.group] += v
	}
	if n.prefix {
		for i := 1; i < n.groups; i++ {
			n.small[i] += n.small[i-1]
		}
	} else if n.except {
		for i := 1; i < n.groups; i++ {
			n.small[0] += n.small[i]
		}
		for i := 1; i < n.groups; i++ {
			n.small[i] = n.small[0] - n.small[i]
		}
	}
}

func (n *sumNode) wide(fields []uint8) {
	if n.large == nil {
		n.large = make([]big.Int, n.groups)
	} else {
		for i := range n.large {
			n.large[i].SetInt64(0)
		}
	}
	var product, factor big.Int
rows:
	for _, r := range n.live {
		product.SetInt64(1)
		for _, child := range n.children {
			slot := child.slot[r.index]
			var v *big.Int
			if child.bound <= 62 {
				v = factor.SetInt64(child.small[slot])
			} else {
				v = &child.large[slot]
			}
			if v.Sign() == 0 {
				continue rows
			}
			product.Mul(&product, v)
		}
		// Three field values have product of magnitude at most 10^18.
		for rest := fields; len(rest) > 0; {
			size := len(rest)
			if size > 3 {
				size = 3
			}
			v := int64(1)
			for _, field := range rest[:size] {
				v *= n.input[r.index][field]
			}
			if v == 0 {
				continue rows
			}
			product.Mul(&product, factor.SetInt64(v))
			rest = rest[size:]
		}
		acc := &n.large[r.group]
		acc.Add(acc, &product)
	}
	if n.prefix {
		for i := 1; i < n.groups; i++ {
			n.large[i].Add(&n.large[i], &n.large[i-1])
		}
	} else if n.except {
		for i := 1; i < n.groups; i++ {
			n.large[0].Add(&n.large[0], &n.large[i])
		}
		for i := 1; i < n.groups; i++ {
			n.large[i].Sub(&n.large[0], &n.large[i])
		}
	}
}

func (n *sumNode) update(powers [4]uint8, first bool) {
	n.changed = first || n.last != powers
	for _, child := range n.children {
		if child.changed {
			n.changed = true
		}
	}
	if !n.changed {
		return
	}
	n.last = powers
	var storage [48]uint8
	fields := storage[:0]
	for column, count := range powers {
		for k := uint8(0); k < count; k++ {
			fields = append(fields, uint8(column))
		}
	}
	n.bound = bits.Len(uint(len(n.live)-1)) + 20*len(fields)
	for _, child := range n.children {
		n.bound += child.bound
	}
	if n.bound <= 62 {
		n.narrow(fields)
	} else {
		n.wide(fields)
	}
}

// Solve sums a polynomial over all matching physical row choices.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	answer := new(big.Int)
	for _, table := range tables {
		if len(table) == 0 {
			return answer
		}
	}
	terms := sumCollect(expr)
	if len(terms) == 0 {
		return answer
	}
	nodes := sumPlan(tables, edges)
	if len(nodes) == 0 {
		return answer
	}
	var term, factor big.Int
	for j, t := range terms {
		term.Set(t.coeff)
		for i := len(nodes) - 1; i >= 0; i-- {
			n := &nodes[i]
			n.update(t.powers[i], j == 0)
			if n.groups == 1 {
				if n.bound <= 62 {
					term.Mul(&term, factor.SetInt64(n.small[0]))
				} else {
					term.Mul(&term, &n.large[0])
				}
			}
		}
		answer.Add(answer, &term)
	}
	return answer
}
