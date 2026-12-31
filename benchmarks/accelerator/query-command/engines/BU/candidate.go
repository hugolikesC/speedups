// Package engine computes checked scalar sums over trees of comparisons.
package engine

import "sort"

const checkedMin int64 = -1 << 63

func checkedAdd(a, b int64) (int64, bool) {
	s := a + b
	return s, (s^a)&(s^b) >= 0
}

func checkedSub(a, b int64) (int64, bool) {
	s := a - b
	return s, (a^b)&(a^s) >= 0
}

func checkedMul(a, b int64) (int64, bool) {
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
		if b == checkedMin {
			return 0, false
		}
		return -b, true
	}
	if b == -1 {
		if a == checkedMin {
			return 0, false
		}
		return -a, true
	}
	p := a * b
	if a >= -1<<31 && a < 1<<31 && b >= -1<<31 && b < 1<<31 {
		return p, true
	}
	return p, p/a == b
}

// Each table uses four six-bit exponents. A tree has at most 48 leaves.
type checkedPowers [8]int64

type checkedTerm struct {
	powers checkedPowers
	value  int64
}

func checkedCombineTerm(dst []checkedTerm, t checkedTerm, subtract bool) ([]checkedTerm, bool) {
	if t.value == 0 {
		return dst, true
	}
	for i := range dst {
		if dst[i].powers != t.powers {
			continue
		}
		var v int64
		var ok bool
		if subtract {
			v, ok = checkedSub(dst[i].value, t.value)
		} else {
			v, ok = checkedAdd(dst[i].value, t.value)
		}
		if !ok {
			return nil, false
		}
		if v == 0 {
			dst[i] = dst[len(dst)-1]
			dst = dst[:len(dst)-1]
		} else {
			dst[i].value = v
		}
		return dst, true
	}
	if subtract {
		if t.value == checkedMin {
			return nil, false
		}
		t.value = -t.value
	}
	return append(dst, t), true
}

func checkedExpand(expr *Expr) ([]checkedTerm, bool) {
	switch expr.Op {
	case "int":
		if expr.Value == 0 {
			return nil, true
		}
		return []checkedTerm{{value: expr.Value}}, true
	case "col":
		t := checkedTerm{value: 1}
		t.powers[expr.Table] = 1 << (6 * expr.Field)
		return []checkedTerm{t}, true
	}
	if expr.Op == "-" && expr.L == expr.R {
		return nil, true
	}
	left, ok := checkedExpand(expr.L)
	if !ok || (expr.Op == "*" && len(left) == 0) {
		return nil, ok
	}
	right, ok := checkedExpand(expr.R)
	if !ok {
		return nil, false
	}
	if expr.Op != "*" {
		for _, t := range right {
			left, ok = checkedCombineTerm(left, t, expr.Op == "-")
			if !ok {
				return nil, false
			}
		}
		return left, true
	}
	if len(right) == 0 {
		return nil, true
	}
	if len(left) == 1 && len(right) > 1 {
		left, right = right, left
	}
	if len(right) == 1 {
		for i := range left {
			left[i].value, ok = checkedMul(left[i].value, right[0].value)
			if !ok {
				return nil, false
			}
			for j, p := range right[0].powers {
				left[i].powers[j] += p
			}
		}
		return left, true
	}
	out := make([]checkedTerm, 0, len(left)*len(right))
	for _, x := range left {
		for _, y := range right {
			t := x
			t.value, ok = checkedMul(x.value, y.value)
			if !ok {
				return nil, false
			}
			for j, p := range y.powers {
				t.powers[j] += p
			}
			out, ok = checkedCombineTerm(out, t, false)
			if !ok {
				return nil, false
			}
		}
	}
	return out, true
}

type checkedKind int

const (
	checkedDetached checkedKind = iota
	checkedImpossible
	checkedEquality
	checkedComplement
	checkedCumulative
)

type checkedLink struct {
	kind  checkedKind
	slots []int // destination per child row, negative for an unreachable row
	picks []int // result bucket read by each parent row
	width int
}

type checkedKeys []int64

func (s checkedKeys) Len() int           { return len(s) }
func (s checkedKeys) Less(i, j int) bool { return s[i] < s[j] }
func (s checkedKeys) Swap(i, j int)      { s[i], s[j] = s[j], s[i] }

// Return the count below x, including ties exactly when inclusive is true.
func (s checkedKeys) cut(x int64, inclusive bool) int {
	lo, hi := 0, len(s)
	for lo < hi {
		mid := (lo + hi) / 2
		if s[mid] < x || (inclusive && s[mid] == x) {
			lo = mid + 1
		} else {
			hi = mid
		}
	}
	return lo
}

// Assign one-based ranks to the short side. The other side receives
// matching ranks for equality or counts of distinct keys below a cutoff.
func checkedRanks(small, other []Row, sf, of int, sign int64, ordered, inclusive bool) ([]int, []int, int) {
	first, second := make([]int, len(small)), make([]int, len(other))
	lo := sign * small[0][sf]
	hi := lo
	for i := 1; i < len(small); i++ {
		x := sign * small[i][sf]
		if x < lo {
			lo = x
		} else if x > hi {
			hi = x
		}
	}

	// Compact integer keys need neither a hash table nor a comparison sort.
	// The width limit bounds the extra work by the short input size.
	if hi-lo <= int64(2*len(small)+16) {
		ranks := make([]int, int(hi-lo)+2)
		for i := range small {
			ranks[sign*small[i][sf]-lo+1] = 1
		}
		n := 0
		for i, present := range ranks {
			n += present
			if ordered || present != 0 {
				ranks[i] = n
			}
		}
		for i := range small {
			first[i] = ranks[sign*small[i][sf]-lo+1]
		}
		shift := int64(1)
		if ordered && !inclusive {
			shift = 0
		}
		for i := range other {
			j := sign*other[i][of] - lo + shift
			if j > 0 {
				if j < int64(len(ranks)) {
					second[i] = ranks[j]
				} else if ordered {
					second[i] = n
				}
			}
		}
		return first, second, n
	}

	ids := make(map[int64]int)
	for i := range small {
		x := sign * small[i][sf]
		if ids[x] == 0 {
			ids[x] = len(ids) + 1
		}
	}
	if ordered {
		keys := make(checkedKeys, 0, len(ids))
		for x := range ids {
			keys = append(keys, x)
		}
		sort.Sort(keys)
		for i, x := range keys {
			ids[x] = i + 1
		}
		for i := range other {
			second[i] = keys.cut(sign*other[i][of], inclusive)
		}
	} else {
		for i := range other {
			second[i] = ids[sign*other[i][of]]
		}
	}
	for i := range small {
		first[i] = ids[sign*small[i][sf]]
	}
	return first, second, len(ids)
}

// Index the shorter input. Ordered predicates become parent > child or
// parent >= child after a possible sign change of bounded input fields.
func checkedPlan(parents, children []Row, edge Edge) checkedLink {
	if edge.Op == "*" {
		return checkedLink{kind: checkedDetached}
	}
	kind := checkedCumulative
	sign := int64(1)
	switch edge.Op {
	case "==":
		kind = checkedEquality
	case "!=":
		kind = checkedComplement
	case "<", "<=":
		sign = -1
	}

	small, other := parents, children
	sf, of := edge.Left, edge.Right
	parentIndex := len(parents) <= len(children)
	if !parentIndex {
		small, other = other, small
		sf, of = of, sf
	}

	strict := edge.Op == "<" || edge.Op == ">"
	// With parent ranks we skip all failing parents. With child ranks
	// we count passing children. A tie belongs to exactly one of those sets.
	smallIDs, otherIDs, n := checkedRanks(small, other, sf, of, sign, kind == checkedCumulative, strict == parentIndex)
	some, all := false, true
	for i, id := range otherIDs {
		if kind == checkedCumulative {
			if parentIndex {
				// First qualifying parent, or zero if no rank qualifies.
				if id == n {
					id = 0
				} else {
					id++
				}
				otherIDs[i] = id
				all = all && id == 1
			} else {
				// Last accepted child rank. Zero selects the empty prefix.
				all = all && id == n
			}
		} else {
			all = all && n == 1 && id == 1
		}
		some = some || id != 0
	}
	if kind == checkedComplement {
		some, all = !all, !some
	}
	if !some {
		return checkedLink{kind: checkedImpossible}
	}
	if all {
		return checkedLink{kind: checkedDetached}
	}

	slots, picks := otherIDs, smallIDs
	if !parentIndex {
		slots, picks = smallIDs, otherIDs
	}
	if kind != checkedComplement {
		if parentIndex {
			for i, id := range slots {
				if id == 0 {
					slots[i] = -1
				}
			}
		} else if kind == checkedEquality {
			used := make([]bool, n+1)
			for _, id := range picks {
				used[id] = true
			}
			for i, id := range slots {
				if !used[id] {
					slots[i] = -1
				}
			}
		} else {
			last := 0
			for _, id := range picks {
				if id > last {
					last = id
				}
			}
			for i, id := range slots {
				if id > last {
					slots[i] = -1
				}
			}
			n = last
		}
	}
	return checkedLink{kind: kind, slots: slots, picks: picks, width: n + 1}
}

func checkedFinish(kind checkedKind, sums []int64) bool {
	switch kind {
	case checkedCumulative:
		for i := 1; i < len(sums); i++ {
			v, ok := checkedAdd(sums[i-1], sums[i])
			if !ok {
				return false
			}
			sums[i] = v
		}
	case checkedComplement:
		// Slot zero holds child keys missing from the parent index. It
		// becomes the full sum for parent keys missing from a child index.
		total := int64(0)
		for _, value := range sums {
			v, ok := checkedAdd(total, value)
			if !ok {
				return false
			}
			total = v
		}
		for i := 1; i < len(sums); i++ {
			v, ok := checkedSub(total, sums[i])
			if !ok {
				return false
			}
			sums[i] = v
		}
		sums[0] = total
	}
	return true
}

type checkedNode struct {
	index    int
	rows     []Row
	edge     checkedLink
	children []*checkedNode
	mask     int
	counts   []int64
	last     checkedPowers
	weighted []int64
}

func checkedProject(p checkedPowers, mask int) (out checkedPowers) {
	for i := range p {
		if mask&(1<<i) != 0 {
			out[i] = p[i]
		}
	}
	return out
}

// Keep at most two buckets per rank, one for counts and one for the most
// recent weighted projection. A parent consumes each vector before reuse.
func (node *checkedNode) evaluate(p checkedPowers) ([]int64, bool) {
	plain := p == (checkedPowers{})
	if plain && node.counts != nil {
		return node.counts, true
	}
	if !plain && node.weighted != nil && node.last == p {
		return node.weighted, true
	}
	var messages [8][]int64
	for i, child := range node.children {
		vector, ok := child.evaluate(checkedProject(p, child.mask))
		if !ok {
			return nil, false
		}
		messages[i] = vector
	}

	var fields [48]int
	degree := 0
	for field, code := 0, p[node.index]; code != 0; field, code = field+1, code>>6 {
		for k := code & 63; k != 0; k-- {
			fields[degree] = field
			degree++
		}
	}
	width := node.edge.width
	if node.edge.kind == checkedDetached {
		width = 1
	}
	sums := node.weighted
	if plain || sums == nil {
		sums = make([]int64, width)
	} else {
		for i := range sums {
			sums[i] = 0
		}
	}
	if plain {
		node.counts = sums
	} else {
		node.last, node.weighted = p, sums
	}

	// A single unfiltered table of degree at most two contributes at most
	// 16384 * 10^12 in absolute value. No per-row overflow checks are needed.
	if node.edge.kind == checkedDetached && len(node.children) == 0 && degree <= 2 {
		var total int64
		switch degree {
		case 0:
			total = int64(len(node.rows))
		case 1:
			for i := range node.rows {
				total += node.rows[i][fields[0]]
			}
		case 2:
			for i := range node.rows {
				total += node.rows[i][fields[0]] * node.rows[i][fields[1]]
			}
		}
		sums[0] = total
		return sums, true
	}

rows:
	for i := range node.rows {
		slot := 0
		if node.edge.kind != checkedDetached {
			slot = node.edge.slots[i]
			if slot < 0 {
				continue
			}
		}
		row := &node.rows[i]
		var value int64 = 1
		if degree > 0 {
			value = row[fields[0]]
		}
		if degree > 1 {
			value *= row[fields[1]]
		}
		if degree > 2 {
			value *= row[fields[2]]
		}
		if value == 0 {
			continue
		}
		if degree > 3 {
			for k := 3; k < degree; k++ {
				if row[fields[k]] == 0 {
					continue rows
				}
			}
			for k := 3; k < degree; k++ {
				next, ok := checkedMul(value, row[fields[k]])
				if !ok {
					return nil, false
				}
				value = next
			}
		}
		for j, child := range node.children {
			factor := messages[j][child.edge.picks[i]]
			if factor == 0 {
				continue rows
			}
			next, ok := checkedMul(value, factor)
			if !ok {
				return nil, false
			}
			value = next
		}
		next, ok := checkedAdd(sums[slot], value)
		if !ok {
			return nil, false
		}
		sums[slot] = next
	}
	if !checkedFinish(node.edge.kind, sums) {
		return nil, false
	}
	return sums, true
}

// A detached root represents one independent component. Sum each distinct
// projection once, erase its exponents, and collect equal remaining terms.
func checkedReduceComponent(root *checkedNode, terms []checkedTerm) ([]checkedTerm, bool) {
	out := terms[:0]
	var memo map[checkedPowers]int64
	// The final component has no repeated projections after collection.
	if len(terms) > 1 {
		for _, term := range terms {
			if checkedProject(term.powers, root.mask) != term.powers {
				memo = make(map[checkedPowers]int64, len(terms))
				break
			}
		}
	}
	for _, term := range terms {
		part := checkedProject(term.powers, root.mask)
		total, found := memo[part]
		if !found {
			values, ok := root.evaluate(part)
			if !ok {
				return nil, false
			}
			total = values[0]
			if memo != nil {
				memo[part] = total
			}
		}
		if total == 0 {
			continue
		}
		for i := range part {
			term.powers[i] -= part[i]
		}
		var ok bool
		term.value, ok = checkedMul(term.value, total)
		if !ok {
			return nil, false
		}
		out, ok = checkedCombineTerm(out, term, false)
		if !ok {
			return nil, false
		}
	}
	return out, true
}

// Try reports an exact signed sum, declining on an unrepresentable intermediate.
func Try(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	for _, table := range tables {
		if len(table) == 0 {
			return 0, true
		}
	}
	terms, ok := checkedExpand(expr)
	if !ok || len(terms) == 0 {
		return 0, ok
	}

	referenced, linked, done := 0, 0, 0
	for _, t := range terms {
		for i, fields := range t.powers {
			if fields != 0 {
				referenced |= 1 << i
			}
		}
	}
	for index, edge := range edges {
		if edge.Op != "*" {
			linked |= (1 << (index + 1)) | (1 << edge.Parent)
		}
	}

	var nodes [8]checkedNode
	for i, table := range tables {
		nodes[i].index = i
		nodes[i].rows = table
		nodes[i].mask = 1 << i
		// Isolated data can make the expression vanish before any join
		// index is allocated. Defer unused multiplicities to the last pass.
		if referenced&nodes[i].mask != 0 && linked&nodes[i].mask == 0 {
			terms, ok = checkedReduceComponent(&nodes[i], terms)
			if !ok || len(terms) == 0 {
				return 0, ok
			}
			done |= nodes[i].mask
		}
	}
	for i := len(tables) - 1; i > 0; i-- {
		e := edges[i-1]
		node, parent := &nodes[i], &nodes[e.Parent]
		node.edge = checkedPlan(parent.rows, node.rows, e)
		switch node.edge.kind {
		case checkedImpossible:
			return 0, true
		case checkedDetached:
			continue
		}
		parent.children = append(parent.children, node)
		parent.mask |= node.mask
	}
	// A comparison that passed every pair may have exposed new components.
	for pass := 0; pass < 3; pass++ {
		for i := range tables {
			node := &nodes[i]
			if node.edge.kind != checkedDetached || done&node.mask != 0 {
				continue
			}
			order := 0
			if referenced&node.mask == 0 {
				order = 2
			} else if len(node.children) > 0 {
				order = 1
			}
			if order != pass {
				continue
			}
			terms, ok = checkedReduceComponent(node, terms)
			if !ok || len(terms) == 0 {
				return 0, ok
			}
		}
	}
	return terms[0].value, true
}
