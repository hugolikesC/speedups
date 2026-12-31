package engine

import "sort"

// Signed overflow changes the sign of the result relative to both equal-sign
// addends, or relative to the left operand when subtracting opposite signs.
func add64(a, b int64) (int64, bool) {
	c := a + b
	return c, (a^c)&(b^c) >= 0
}

func sub64(a, b int64) (int64, bool) {
	c := a - b
	return c, (a^b)&(a^c) >= 0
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
	// Never use the quotient test on MinInt64 divided by -1.
	if a == -1 {
		return sub64(0, b)
	}
	if b == -1 {
		return sub64(0, a)
	}
	c := a * b
	if a >= -1<<31 && a < 1<<31 && b >= -1<<31 && b < 1<<31 {
		return c, true
	}
	return c, c/b == a
}

// Exponents are structural indices. A legal expression has at most 48 leaves.
type degrees [4]uint8
type term struct {
	powers      [8]degrees
	coefficient int64
}

func insertTerm(dst []term, t term, subtract bool) ([]term, bool) {
	for i := range dst {
		if dst[i].powers != t.powers {
			continue
		}
		var ok bool
		if subtract {
			dst[i].coefficient, ok = sub64(dst[i].coefficient, t.coefficient)
		} else {
			dst[i].coefficient, ok = add64(dst[i].coefficient, t.coefficient)
		}
		if !ok {
			return nil, false
		}
		if dst[i].coefficient == 0 {
			dst[i] = dst[len(dst)-1]
			dst = dst[:len(dst)-1]
		}
		return dst, true
	}
	if subtract {
		var ok bool
		t.coefficient, ok = sub64(0, t.coefficient)
		if !ok {
			return nil, false
		}
	}
	return append(dst, t), true
}

func expand(e *Expr, edges []Edge) ([]term, bool) {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil, true
		}
		return []term{{coefficient: e.Value}}, true
	case "col":
		i, f := e.Table, e.Field
		// Matched child keys can be replaced by their equal parent keys.
		for i > 0 {
			edge := edges[i-1]
			if edge.Op != "==" || edge.Right != f {
				break
			}
			i, f = edge.Parent, edge.Left
		}
		t := term{coefficient: 1}
		t.powers[i][f] = 1
		return []term{t}, true
	}
	left, ok := expand(e.L, edges)
	if !ok || (e.Op == "*" && len(left) == 0) {
		return nil, ok
	}
	right, ok := expand(e.R, edges)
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

	result := make([]term, 0, len(left)*len(right))
	for _, x := range left {
		for _, y := range right {
			z := x
			z.coefficient, ok = mul64(x.coefficient, y.coefficient)
			if !ok {
				return nil, false
			}
			for i := 0; i <= len(edges); i++ {
				for f := range z.powers[i] {
					z.powers[i][f] += y.powers[i][f]
				}
			}
			result, ok = insertTerm(result, z, false)
			if !ok {
				return nil, false
			}
		}
	}
	return result, true
}

const (
	scalar = iota
	equal
	excluding
	prefix
)

type node struct {
	rows     []Row
	live     []int // original row indices, possibly sorted
	children []*node
	kind     int
	group    []int // key bucket for each original child position
	groups   int
	pick     []int // parent position to bucket or prefix length
	sums     []int64
	mask     uint16 // tables contributing to this message
}

// Ordered joins pick prefixes. Sorting indices leaves caller rows untouched.
type keyOrder struct {
	rows       []Row
	ids        []int
	field      int
	descending bool
}

func (k keyOrder) Len() int      { return len(k.ids) }
func (k keyOrder) Swap(i, j int) { k.ids[i], k.ids[j] = k.ids[j], k.ids[i] }
func (k keyOrder) Less(i, j int) bool {
	a, b := k.rows[k.ids[i]][k.field], k.rows[k.ids[j]][k.field]
	if k.descending {
		return a > b
	}
	return a < b
}

func (n *node) soleKey(field int) (int64, bool) {
	key := n.rows[n.live[0]][field]
	for _, id := range n.live[1:] {
		if n.rows[id][field] != key {
			return 0, false
		}
	}
	return key, true
}

// The wildcard is handled before reaching this comparison.
func permits(x int64, op string, y int64) bool {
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

// Process children first. A parent position survives only if it can be
// extended through every child subtree.
func (n *node) connect(p *node, e Edge) {
	if e.Op == "*" {
		return
	}
	// A fixed key turns the edge into a filter on just the other table.
	// The surviving sides can then be summed independently.
	if x, fixed := p.soleKey(e.Left); fixed {
		kept := n.live[:0]
		for _, id := range n.live {
			if permits(x, e.Op, n.rows[id][e.Right]) {
				kept = append(kept, id)
			}
		}
		n.live = kept
		if len(kept) == 0 {
			p.live = p.live[:0]
		}
		return
	}
	if y, fixed := n.soleKey(e.Right); fixed {
		kept := p.live[:0]
		for _, id := range p.live {
			if permits(p.rows[id][e.Left], e.Op, y) {
				kept = append(kept, id)
			}
		}
		p.live = kept
		return
	}
	n.pick = make([]int, len(p.rows))
	kept := p.live[:0]
	if e.Op == "==" || e.Op == "!=" {
		n.kind = equal
		if e.Op == "!=" {
			n.kind = excluding
		}
		index := make(map[int64]int)
		n.group = make([]int, len(n.rows))
		for _, id := range n.live {
			key := n.rows[id][e.Right]
			bucket := index[key]
			if bucket == 0 {
				n.groups++
				bucket = n.groups
				index[key] = bucket
			}
			n.group[id] = bucket
		}
		for _, id := range p.live {
			bucket := index[p.rows[id][e.Left]]
			if n.kind == equal && bucket == 0 {
				continue
			}
			n.pick[id] = bucket
			kept = append(kept, id)
		}
	} else {
		n.kind = prefix
		descending := e.Op == "<" || e.Op == "<="
		inclusive := e.Op == "<=" || e.Op == ">="
		sort.Sort(keyOrder{n.rows, n.live, e.Right, descending})
		for _, id := range p.live {
			value := p.rows[id][e.Left]
			lo, hi := 0, len(n.live)
			for lo < hi {
				mid := (lo + hi) / 2
				key := n.rows[n.live[mid]][e.Right]
				if (descending && key > value) || (!descending && key < value) ||
					(inclusive && key == value) {
					lo = mid + 1
				} else {
					hi = mid
				}
			}
			if lo > 0 {
				n.pick[id] = lo
				kept = append(kept, id)
			}
		}
	}
	p.live = kept
}

// Walk back down to keep only children reached from surviving parents.
// Uniform requests detach a component with one scalar subtotal.
func (n *node) restrict(p *node) {
	if n.kind == scalar {
		return
	}
	first := n.pick[p.live[0]]
	uniform := true
	largest := first
	var needed []bool
	if n.kind != prefix {
		needed = make([]bool, n.groups+1)
	}
	for _, id := range p.live {
		choice := n.pick[id]
		if choice != first {
			uniform = false
		}
		if choice > largest {
			largest = choice
		}
		if n.kind != prefix {
			needed[choice] = true
		}
	}
	if n.kind == prefix {
		n.live = n.live[:largest]
	} else if n.kind == equal || uniform {
		// For exclusion, two different requests together cover every row.
		kept := n.live[:0]
		for _, id := range n.live {
			g := n.group[id]
			if (n.kind == equal && needed[g]) || (n.kind == excluding && g != first) {
				kept = append(kept, id)
			}
		}
		n.live = kept
	} else if n.groups == 2 && !needed[0] {
		// Excluding one of two keys requests precisely the other group.
		// Avoid building a total that no parent needs and that may overflow.
		n.kind = equal
		for _, id := range p.live {
			n.pick[id] = 3 - n.pick[id]
		}
	} else {
		// Unrequested exclusions contribute only to the shared total.
		for _, id := range n.live {
			if !needed[n.group[id]] {
				n.group[id] = 0
			}
		}
	}
	if uniform {
		n.kind = scalar
		n.pick, n.group = nil, nil
	} else {
		p.children = append(p.children, n)
	}
}

// Leaves with at most two field factors have a hard absolute sum bound
// of 16384 * 1000000^2, including every subset and complement. Negative
// field indices stand for omitted factors.
func (n *node) reduceLeaf(f, g int) {
	if f < 0 {
		if n.kind == scalar {
			n.sums[0] = int64(len(n.live))
			return
		}
		if n.kind == prefix {
			for i := range n.sums {
				n.sums[i] = int64(i)
			}
			return
		}
	}
	var total int64
	for pos, id := range n.live {
		v := int64(1)
		if f >= 0 {
			v = n.rows[id][f]
			if g >= 0 {
				v *= n.rows[id][g]
			}
		}
		total += v
		switch n.kind {
		case prefix:
			n.sums[pos+1] = total
		case equal, excluding:
			if bucket := n.group[id]; bucket != 0 {
				n.sums[bucket] += v
			}
		}
	}
	if n.kind == scalar {
		n.sums[0] = total
	} else if n.kind == excluding {
		for i, excluded := range n.sums {
			n.sums[i] = total - excluded
		}
	}
}

func (n *node) reduce(powers degrees) bool {
	var fields [4]int
	used, degree := 0, 0
	for f, exponent := range powers {
		if exponent != 0 {
			fields[used] = f
			used++
			degree += int(exponent)
		}
	}
	if n.kind == equal || n.kind == excluding {
		for j := range n.sums {
			n.sums[j] = 0
		}
	}
	if len(n.children) == 0 && degree <= 2 {
		switch degree {
		case 0:
			n.reduceLeaf(-1, -1)
		case 1:
			n.reduceLeaf(fields[0], -1)
		case 2:
			n.reduceLeaf(fields[0], fields[used-1])
		}
		return true
	}
	var total int64
	for pos, id := range n.live {
		value, ok := int64(1), true
		for _, child := range n.children {
			v := child.sums[child.pick[id]]
			if v == 0 {
				value, ok = 0, true
				break
			}
			if ok {
				value, ok = mul64(value, v)
			}
		}
		if value != 0 || !ok {
			for _, f := range fields[:used] {
				v := n.rows[id][f]
				if v == 0 {
					value, ok = 0, true
					break
				}
				for k := powers[f]; k > 0 && ok; k-- {
					value, ok = mul64(value, v)
				}
			}
		}
		if !ok {
			return false
		}
		if n.kind != equal {
			total, ok = add64(total, value)
			if !ok {
				return false
			}
		}
		switch n.kind {
		case prefix:
			n.sums[pos+1] = total
		case equal, excluding:
			g := n.group[id]
			if g == 0 {
				continue
			}
			n.sums[g], ok = add64(n.sums[g], value)
			if !ok {
				return false
			}
		}
	}
	if n.kind == scalar {
		n.sums[0] = total
	} else if n.kind == excluding {
		for i, excluded := range n.sums {
			v, ok := sub64(total, excluded)
			if !ok {
				return false
			}
			n.sums[i] = v
		}
	}
	return true
}

// Try computes a checked scalar sum. On any consequential overflow the
// caller can retry using an arbitrary-precision engine.
func Try(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	for _, rows := range tables {
		if len(rows) == 0 {
			return 0, true
		}
	}
	terms, valid := expand(expr, edges)
	if valid && len(terms) == 0 {
		return 0, true
	}

	nodes := make([]node, len(tables))
	for i, rows := range tables {
		n := &nodes[i]
		n.rows = rows
		n.live = make([]int, len(rows))
		for j := range n.live {
			n.live[j] = j
		}
	}
	for i := len(nodes) - 1; i > 0; i-- {
		e := edges[i-1]
		p := &nodes[e.Parent]
		nodes[i].connect(p, e)
		if len(p.live) == 0 {
			return 0, true
		}
	}
	if !valid {
		return 0, false
	}
	for i, e := range edges {
		nodes[i+1].restrict(&nodes[e.Parent])
	}

	var roots []*node
	for i := len(nodes) - 1; i >= 0; i-- {
		n := &nodes[i]
		n.mask |= 1 << i
		width := 1
		if n.kind == scalar {
			roots = append(roots, n)
		} else {
			nodes[edges[i-1].Parent].mask |= n.mask
			if n.kind == prefix {
				width = len(n.live) + 1
			} else {
				width = n.groups + 1
			}
		}
		n.sums = make([]int64, width)
	}

	var answer int64
	var previous [8]degrees
	for k, t := range terms {
		var dirty uint16
		for i := range nodes {
			if k == 0 || previous[i] != t.powers[i] {
				dirty |= 1 << i
			}
		}
		previous = t.powers
		for i := len(nodes) - 1; i >= 0; i-- {
			n := &nodes[i]
			if n.mask&dirty != 0 && !n.reduce(t.powers[i]) {
				return 0, false
			}
		}
		value := t.coefficient
		ok := true
		for _, root := range roots {
			if root.sums[0] == 0 {
				value, ok = 0, true
				break
			}
			if ok {
				value, ok = mul64(value, root.sums[0])
			}
		}
		if !ok {
			return 0, false
		}
		answer, ok = add64(answer, value)
		if !ok {
			return 0, false
		}
	}
	return answer, true
}
