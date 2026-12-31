package engine

import (
	"math/big"
	"sort"
)

// Exponents fit in a byte since the input contains at most 48 leaves.
type amPowers [8][4]uint8

type amTerm struct {
	powers      amPowers
	degree      int
	coefficient *big.Int
}

func amExpand(x *Expr) []amTerm {
	switch x.Op {
	case "int":
		if x.Value == 0 {
			return nil
		}
		return []amTerm{{coefficient: big.NewInt(x.Value)}}
	case "col":
		t := amTerm{degree: 1, coefficient: big.NewInt(1)}
		t.powers[x.Table][x.Field] = 1
		return []amTerm{t}
	}
	a := amExpand(x.L)
	if x.Op == "*" && len(a) == 0 {
		return nil
	}
	b := amExpand(x.R)
	if x.Op != "*" {
		if x.Op == "-" {
			for i := range b {
				b[i].coefficient = new(big.Int).Neg(b[i].coefficient)
			}
		}
		return append(a, b...)
	}

	product := make([]amTerm, 0, len(a)*len(b))
	for _, s := range a {
		for _, t := range b {
			u := amTerm{
				powers:      s.powers,
				degree:      s.degree + t.degree,
				coefficient: new(big.Int).Mul(s.coefficient, t.coefficient),
			}
			for i, fields := range t.powers {
				for j, count := range fields {
					u.powers[i][j] += count
				}
			}
			product = append(product, u)
		}
	}
	return product
}

func amPolynomial(x *Expr) []amTerm {
	terms := amExpand(x)
	if len(terms) < 2 {
		return terms
	}
	seen := make(map[amPowers]int, len(terms))
	unique := terms[:0]
	for _, term := range terms {
		if i, exists := seen[term.powers]; exists {
			unique[i].coefficient.Add(unique[i].coefficient, term.coefficient)
		} else {
			seen[term.powers] = len(unique)
			unique = append(unique, term)
		}
	}
	kept := unique[:0]
	for _, term := range unique {
		if term.coefficient.Sign() != 0 {
			kept = append(kept, term)
		}
	}
	return kept
}

const (
	amEqual = iota
	amComplement
	amPrefix
)

// Slot zero denotes a missing key or an empty prefix. Roots use a single
// slot for their entire component. A wildcard edge starts another component.
type amRoute struct {
	mode int
	size int
	send []int
	take []int
}

// Orient the comparison as child <= parent, reducing a strict threshold
// by one. All routing values fit even on 32-bit systems.
func amIndex(parent, child []Row, e Edge) amRoute {
	r := amRoute{send: make([]int, len(child)), take: make([]int, len(parent))}
	direction, adjustment := 1, 0
	switch e.Op {
	case "==":
		r.mode = amEqual
	case "!=":
		r.mode = amComplement
	default:
		r.mode = amPrefix
		if e.Op == "<" || e.Op == "<=" {
			direction = -1
		}
		if e.Op == "<" || e.Op == ">" {
			adjustment = -1
		}
	}

	lo := direction * int(child[0][e.Right])
	hi := lo
	for i := range child {
		key := direction * int(child[i][e.Right])
		r.send[i] = key
		if key < lo {
			lo = key
		}
		if key > hi {
			hi = key
		}
	}
	span := hi - lo + 1
	if span <= 2*len(child) {
		r.size = span + 1
		for i, key := range r.send {
			r.send[i] = key - lo + 1
		}
		for i := range parent {
			slot := direction*int(parent[i][e.Left]) + adjustment - lo + 1
			if slot > 0 && slot <= span {
				r.take[i] = slot
			} else if r.mode == amPrefix && slot > span {
				r.take[i] = span
			}
		}
		return r
	}

	// Equality needs only a dictionary. Inequalities sort distinct child
	// keys once and store the final cutoff for every physical parent row.
	rank := make(map[int]int)
	for _, key := range r.send {
		if rank[key] == 0 {
			rank[key] = len(rank) + 1
		}
	}
	r.size = len(rank) + 1
	if r.mode == amPrefix {
		keys := make([]int, 0, len(rank))
		for key := range rank {
			keys = append(keys, key)
		}
		sort.Ints(keys)
		for i, key := range keys {
			rank[key] = i + 1
		}
		for i := range parent {
			cutoff := direction*int(parent[i][e.Left]) + adjustment
			r.take[i] = sort.SearchInts(keys, cutoff+1)
		}
	} else {
		for i := range parent {
			r.take[i] = rank[int(parent[i][e.Left])]
		}
	}
	for i, key := range r.send {
		r.send[i] = rank[key]
	}
	return r
}

type amNode struct {
	rows     []Row
	parent   int
	children []*amNode
	route    amRoute
	narrow   []int64
	wide     []big.Int
	measured bool
	maxima   [4]int64
}

func amBuild(tables [][]Row, edges []Edge) []amNode {
	nodes := make([]amNode, len(tables))
	for i, rows := range tables {
		node := &nodes[i]
		node.rows = rows
		if i == 0 || edges[i-1].Op == "*" {
			node.parent = -1
			node.route.size = 1
			continue
		}
		e := edges[i-1]
		node.parent = e.Parent
		parent := &nodes[e.Parent]
		node.route = amIndex(parent.rows, rows, e)
		parent.children = append(parent.children, node)
	}
	return nodes
}

// Bound every intermediate sum separately when the full row product is
// too pessimistic. A node may sum its entire table, including a complement
// total. At each ancestor only one bucket of an equality edge can contribute
// per parent row. Wildcard components meet only in arbitrary precision.
func amRefineBudget(nodes []amNode) int64 {
	best := int64(1<<63 - 1)
	var caps [8]int64
	for i := range nodes {
		caps[i] = best
	}
	var counts []uint16
	for i := len(nodes) - 1; i >= 0; i-- {
		node := &nodes[i]
		fanout := int64(len(node.rows))
		caps[i] /= fanout
		if caps[i] < best {
			best = caps[i]
		}
		if best == 0 {
			return 0
		}
		if node.parent < 0 {
			continue
		}
		if node.route.mode == amEqual && node.route.size > 2 {
			if len(counts) < node.route.size {
				counts = make([]uint16, node.route.size)
			} else {
				for j := range counts[:node.route.size] {
					counts[j] = 0
				}
			}
			// One table has at most 16384 rows.
			fanout = 0
			for _, slot := range node.route.send {
				counts[slot]++
				if int64(counts[slot]) > fanout {
					fanout = int64(counts[slot])
				}
			}
		}
		for p := node.parent; p >= 0; p = nodes[p].parent {
			caps[p] /= fanout
		}
	}
	return best
}

// Dividing this budget successively avoids overflow even during planning.
// Clamp each maximum to at least one so the bound also covers partial
// products, including the ones formed before a zero factor is encountered.
func amFits(nodes []amNode, powers amPowers, budget int64) bool {
	if budget == 0 {
		return false
	}
	for i := range nodes {
		if powers[i] == [4]uint8{} {
			continue
		}
		node := &nodes[i]
		if !node.measured {
			peaks := [4]int64{1, 1, 1, 1}
			for _, row := range node.rows {
				for j, x := range row {
					if x < 0 {
						x = -x
					}
					if x > peaks[j] {
						peaks[j] = x
					}
				}
			}
			node.maxima = peaks
			node.measured = true
		}
		for j, count := range powers[i] {
			for ; count > 0; count-- {
				budget /= node.maxima[j]
				if budget == 0 {
					return false
				}
			}
		}
	}
	return true
}

// Each nonroot sends a sum per key. A complement is the total of all
// groups except its own. Its magnitude has the same absolute-sum bound.
func (node *amNode) finishNarrow() {
	v := node.narrow
	switch node.route.mode {
	case amPrefix:
		for i := 1; i < len(v); i++ {
			v[i] += v[i-1]
		}
	case amComplement:
		var total int64
		for _, x := range v {
			total += x
		}
		for i, x := range v {
			v[i] = total - x
		}
	}
}

// Specialize the two common ends of a two-table query. The leaf groups
// each row once. Its parent sums a dot product through the saved lookups.
func (node *amNode) narrowLeaf(fields []int) {
	v, send, rows := node.narrow, node.route.send, node.rows
	switch len(fields) {
	case 0:
		for _, g := range send {
			v[g]++
		}
	case 1:
		a := fields[0]
		for i, g := range send {
			v[g] += rows[i][a]
		}
	case 2:
		a, b := fields[0], fields[1]
		for i, g := range send {
			v[g] += rows[i][a] * rows[i][b]
		}
	default:
		for i, g := range send {
			x := int64(1)
			for _, f := range fields {
				x *= rows[i][f]
			}
			v[g] += x
		}
	}
}

func (node *amNode) narrowDot(fields []int) int64 {
	child := node.children[0]
	v, take, rows := child.narrow, child.route.take, node.rows
	var total int64
	switch len(fields) {
	case 0:
		for _, g := range take {
			total += v[g]
		}
	case 1:
		a := fields[0]
		for i, g := range take {
			total += rows[i][a] * v[g]
		}
	case 2:
		a, b := fields[0], fields[1]
		for i, g := range take {
			total += rows[i][a] * rows[i][b] * v[g]
		}
	default:
		for i, g := range take {
			x := v[g]
			for _, f := range fields {
				x *= rows[i][f]
			}
			total += x
		}
	}
	return total
}

func (node *amNode) foldNarrow(fields []int) {
	if node.narrow == nil {
		node.narrow = make([]int64, node.route.size)
	} else {
		for i := range node.narrow {
			node.narrow[i] = 0
		}
	}
	if node.parent < 0 {
		if len(node.children) == 1 {
			node.narrow[0] = node.narrowDot(fields)
			return
		}
		if len(node.children) == 0 && len(fields) == 0 {
			node.narrow[0] = int64(len(node.rows))
			return
		}
	} else if len(node.children) == 0 {
		node.narrowLeaf(fields)
		node.finishNarrow()
		return
	}

	for i := range node.rows {
		x := int64(1)
		for _, child := range node.children {
			x *= child.narrow[child.route.take[i]]
			if x == 0 {
				break
			}
		}
		if x == 0 {
			continue
		}
		for _, f := range fields {
			x *= node.rows[i][f]
		}
		g := 0
		if node.parent >= 0 {
			g = node.route.send[i]
		}
		node.narrow[g] += x
	}
	node.finishNarrow()
}

func (node *amNode) foldWide(fields []int) {
	if node.wide == nil {
		node.wide = make([]big.Int, node.route.size)
	} else {
		for i := range node.wide {
			node.wide[i].SetInt64(0)
		}
	}
	v := node.wide
	if node.parent < 0 && len(node.children) == 0 && len(fields) == 0 {
		v[0].SetInt64(int64(len(node.rows)))
		return
	}

	var x, factor big.Int
	for i := range node.rows {
		x.SetInt64(1)
		for _, child := range node.children {
			x.Mul(&x, &child.wide[child.route.take[i]])
			if x.Sign() == 0 {
				break
			}
		}
		if x.Sign() == 0 {
			continue
		}
		for _, f := range fields {
			x.Mul(&x, factor.SetInt64(node.rows[i][f]))
		}
		g := 0
		if node.parent >= 0 {
			g = node.route.send[i]
		}
		v[g].Add(&v[g], &x)
	}
	switch node.route.mode {
	case amPrefix:
		for i := 1; i < len(v); i++ {
			v[i].Add(&v[i], &v[i-1])
		}
	case amComplement:
		var total big.Int
		for i := range v {
			total.Add(&total, &v[i])
		}
		for i := range v {
			v[i].Sub(&total, &v[i])
		}
	}
}

// Solve returns a fresh exact sum. Each precision keeps only its most
// recent subtree messages. Changes propagate through filtered edges.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	answer := new(big.Int)
	budget := int64(1<<63 - 1)
	for _, rows := range tables {
		if len(rows) == 0 {
			return answer
		}
		budget /= int64(len(rows))
	}
	terms := amPolynomial(expr)
	if len(terms) == 0 {
		return answer
	}
	nodes := amBuild(tables, edges)
	guaranteed := 0
	for available := budget; available >= 1000000; available /= 1000000 {
		guaranteed++
	}

	var previous [2]amPowers
	var valid [2]bool
	var fieldBuffer [48]int
	var contribution, component big.Int
	refined := len(nodes) == 1
	for _, term := range terms {
		safe := budget > 0 && (term.degree <= guaranteed || amFits(nodes, term.powers, budget))
		if !safe && !refined {
			refined = true
			if better := amRefineBudget(nodes); better > budget {
				budget = better
				safe = amFits(nodes, term.powers, budget)
			}
		}
		lane := 0
		if !safe {
			lane = 1
		}
		var changed [8]bool
		contribution.Set(term.coefficient)
		for i := len(nodes) - 1; i >= 0; i-- {
			node := &nodes[i]
			if !valid[lane] || changed[i] || previous[lane][i] != term.powers[i] {
				fields := fieldBuffer[:0]
				for f, count := range term.powers[i] {
					for ; count > 0; count-- {
						fields = append(fields, f)
					}
				}
				if lane == 0 {
					node.foldNarrow(fields)
				} else {
					node.foldWide(fields)
				}
				if node.parent >= 0 {
					changed[node.parent] = true
				}
			}
			if node.parent < 0 {
				if lane == 0 {
					contribution.Mul(&contribution, component.SetInt64(node.narrow[0]))
				} else {
					contribution.Mul(&contribution, &node.wide[0])
				}
			}
		}
		answer.Add(answer, &contribution)
		previous[lane] = term.powers
		valid[lane] = true
	}
	return answer
}
