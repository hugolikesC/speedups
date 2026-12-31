package engine

import "sort"

func coAdd(a, b int64) (int64, bool) {
	s := a + b
	return s, (a^s)&(b^s) >= 0
}

func coSub(a, b int64) (int64, bool) {
	d := a - b
	return d, (a^b)&(a^d) >= 0
}

func coMul(a, b int64) (int64, bool) {
	if b == 0 || a == 0 {
		return 0, true
	}
	if b == -1 {
		return coSub(0, a)
	}
	v := a * b
	if (a >= -1<<31 && a < 1<<31 && b >= -1<<31 && b < 1<<31) || b == 1 {
		return v, true
	}
	return v, v/b == a
}

// At most 48 leaves can contribute factors to one product.
type coPowers [8][4]int8
type coTerm struct {
	powers coPowers
	scale  int64
}

func coExpand(e *Expr, sign int64) ([]coTerm, bool) {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil, true
		}
		return []coTerm{{scale: sign * e.Value}}, true
	case "col":
		t := coTerm{scale: sign}
		t.powers[e.Table][e.Field] = 1
		return []coTerm{t}, true
	}
	left, ok := coExpand(e.L, sign)
	if !ok {
		return nil, false
	}
	if e.Op != "*" {
		if e.Op == "-" {
			sign = -sign
		}
		right, ok := coExpand(e.R, sign)
		return append(left, right...), ok
	}
	if len(left) == 0 {
		return nil, true
	}
	right, ok := coExpand(e.R, 1)
	if !ok {
		return nil, false
	}
	out := make([]coTerm, 0, len(left)*len(right))
	for _, a := range left {
		for _, b := range right {
			t := a
			t.scale, ok = coMul(a.scale, b.scale)
			if !ok {
				return nil, false
			}
			for i, row := range b.powers {
				for f, p := range row {
					t.powers[i][f] += p
				}
			}
			out = append(out, t)
		}
	}
	return out, true
}

// Combine like products without imposing an extra overflow requirement.
func coCollect(terms []coTerm) []coTerm {
	if len(terms) < 2 {
		return terms
	}
	index := make(map[coPowers]int, len(terms))
	out := terms[:0]
	for _, t := range terms {
		if i, present := index[t.powers]; present {
			if sum, ok := coAdd(out[i].scale, t.scale); ok {
				out[i].scale = sum
				continue
			}
		}
		index[t.powers] = len(out)
		out = append(out, t)
	}
	return out
}

type coRow struct {
	id     int
	bucket int
}

type coNode struct {
	live     []coRow
	children []*coNode
	mode     string
	keys     map[int64]int
	// read is indexed by position in the final parent slice. A nil read
	// broadcasts a single total. Slot zero also holds unrequested != keys.
	read           []int
	sums           []int64
	last           [4]int8
	valid, changed bool
}

// Bottom up, keep exactly the parent rows with support in this subtree.
// The equality set is reused to number groups in the reverse pass.
func coPrune(child, parent *coNode, rows, parents []Row, edge Edge) {
	child.mode = "*"
	if edge.Op == "*" {
		return
	}
	lo := rows[child.live[0].id][edge.Right]
	hi := lo
	if edge.Op == "==" {
		child.keys = make(map[int64]int, len(child.live))
	}
	for _, r := range child.live {
		key := rows[r.id][edge.Right]
		if key < lo {
			lo = key
		}
		if key > hi {
			hi = key
		}
		if edge.Op == "==" {
			child.keys[key] = 0
		}
	}
	kept := parent.live[:0]
	for _, r := range parent.live {
		v := parents[r.id][edge.Left]
		var keep, full bool
		switch edge.Op {
		case "==":
			_, keep = child.keys[v]
			full = lo == hi
		case "!=":
			keep, full = v != lo || v != hi, v < lo || v > hi
		case ">":
			keep, full = v > lo, v > hi
		case ">=":
			keep, full = v >= lo, v >= hi
		case "<":
			keep, full = v < hi, v < lo
		case "<=":
			keep, full = v <= hi, v <= lo
		}
		if keep {
			kept = append(kept, r)
			if !full {
				child.mode = edge.Op
			}
		}
	}
	parent.live = kept
}

type coSorted []int64

func (a coSorted) Len() int           { return len(a) }
func (a coSorted) Less(i, j int) bool { return a[i] < a[j] }
func (a coSorted) Swap(i, j int)      { a[i], a[j] = a[j], a[i] }

// Top down, partition surviving child rows by the parent keys they satisfy.
// Order comparisons use the first accepting threshold in sorted order.
func coPlan(child, parent *coNode, rows, parents []Row, edge Edge) {
	if child.mode == "*" {
		child.keys = nil
		child.sums = make([]int64, 1)
		return
	}
	ordered := edge.Op != "==" && edge.Op != "!="
	sign := int64(1)
	if edge.Op == "<" || edge.Op == "<=" {
		sign = -1
	}
	slots := child.keys
	child.keys = nil
	if slots == nil {
		slots = make(map[int64]int, len(parent.live))
	}
	var cuts coSorted
	count := 0
	for _, r := range parent.live {
		key := sign * parents[r.id][edge.Left]
		if slots[key] == 0 {
			count++
			slots[key] = count
			if ordered {
				cuts = append(cuts, key)
			}
		}
	}
	if ordered {
		sort.Sort(cuts)
		for i, key := range cuts {
			slots[key] = i + 1
		}
	}
	single := count == 1
	if !single {
		child.read = make([]int, len(parent.live))
		for i, r := range parent.live {
			child.read[i] = slots[sign*parents[r.id][edge.Left]]
		}
	}
	kept := child.live[:0]
	for _, r := range child.live {
		key := sign * rows[r.id][edge.Right]
		var bucket int
		if ordered {
			// Normalized keys are between -1000000 and 1000000.
			if edge.Op == ">" || edge.Op == "<" {
				key++
			}
			low, high := 0, len(cuts)
			for low < high {
				mid := (low + high) / 2
				if cuts[mid] < key {
					low = mid + 1
				} else {
					high = mid
				}
			}
			if low == len(cuts) {
				continue
			}
			bucket = low + 1
		} else {
			bucket = slots[key]
			if edge.Op == "==" && bucket == 0 {
				continue
			}
			if edge.Op == "!=" && single && bucket != 0 {
				continue
			}
		}
		if !single {
			r.bucket = bucket
		}
		kept = append(kept, r)
	}
	child.live = kept
	if single {
		child.mode = "*"
		count = 0
	}
	child.sums = make([]int64, count+1)
}

// Transform each requested key's subtotal into the sum for every other key.
// If a grand total overflows, try exclusive prefix and suffix sums instead.
func coExcept(s []int64) bool {
	total := s[0]
	var ok bool
	for _, x := range s[1:] {
		total, ok = coAdd(total, x)
		if !ok {
			before := make([]int64, len(s))
			before[1] = s[0]
			for j := 2; j < len(s); j++ {
				before[j], ok = coAdd(before[j-1], s[j-1])
				if !ok {
					return false
				}
			}
			var after int64
			for j := len(s) - 1; j >= 1; j-- {
				previous := s[j]
				s[j], ok = coAdd(before[j], after)
				if !ok {
					return false
				}
				if j > 1 {
					after, ok = coAdd(after, previous)
					if !ok {
						return false
					}
				}
			}
			return true
		}
	}
	for i := 1; i < len(s); i++ {
		s[i], ok = coSub(total, s[i])
		if !ok {
			return false
		}
	}
	return true
}

func coReduce(node *coNode, rows []Row, powers [4]int8, negativeRoot bool) bool {
	sums := node.sums
	for i := range sums {
		sums[i] = 0
	}
	var fields [48]int
	width := 0
	for f, repeats := range powers {
		for ; repeats > 0; repeats-- {
			fields[width] = f
			width++
		}
	}
	count := width + len(node.children)
	if count == 0 {
		// A plain leaf count cannot exceed the number of physical rows.
		if len(sums) == 1 {
			sums[0] = int64(len(node.live))
			if negativeRoot {
				sums[0] = -sums[0]
			}
			return true
		}
		for _, r := range node.live {
			sums[r.bucket]++
		}
	} else {
		// Gather all nonzero factors before multiplying. A zero in any
		// sibling makes even a large product of the other factors irrelevant.
		var factors [48 + 7]int64
	rowLoop:
		for i, r := range node.live {
			for j, f := range fields[:width] {
				x := rows[r.id][f]
				if x == 0 {
					continue rowLoop
				}
				factors[j] = x
			}
			for j, c := range node.children {
				slot := 0
				if c.read != nil {
					slot = c.read[i]
				}
				x := c.sums[slot]
				if x == 0 {
					continue rowLoop
				}
				factors[width+j] = x
			}
			value := factors[0]
			var ok bool
			for _, x := range factors[1:count] {
				value, ok = coMul(value, x)
				if !ok {
					return false
				}
			}
			// A negative term can reach exactly MinInt64 even though its
			// unsigned count would exceed the upper signed limit.
			if negativeRoot {
				sums[r.bucket], ok = coSub(sums[r.bucket], value)
			} else {
				sums[r.bucket], ok = coAdd(sums[r.bucket], value)
			}
			if !ok {
				return false
			}
		}
	}

	switch node.mode {
	case "*", "==":
		return true
	case "!=":
		return coExcept(sums)
	default:
		for i := 2; i < len(sums); i++ {
			v, ok := coAdd(sums[i], sums[i-1])
			if !ok {
				return false
			}
			sums[i] = v
		}
		return true
	}
}

// Try evaluates a filtered sum and declines when an intermediate cannot be
// represented safely. All compiled state belongs to this call.
func Try(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	for _, rows := range tables {
		if len(rows) == 0 {
			return 0, true
		}
	}
	terms, fits := coExpand(expr, 1)
	if fits {
		terms = coCollect(terms)
		active := terms[:0]
		for _, term := range terms {
			if term.scale != 0 {
				active = append(active, term)
			}
		}
		terms = active
		if len(terms) == 0 {
			return 0, true
		}
	}
	nodes := make([]coNode, len(tables))
	for i, rows := range tables {
		nodes[i].live = make([]coRow, len(rows))
		for k := range rows {
			nodes[i].live[k].id = k
		}
		if i > 0 {
			parent := &nodes[edges[i-1].Parent]
			parent.children = append(parent.children, &nodes[i])
		}
	}
	for i := len(tables) - 1; i > 0; i-- {
		edge := edges[i-1]
		p := edge.Parent
		coPrune(&nodes[i], &nodes[p], tables[i], tables[p], edge)
		if len(nodes[p].live) == 0 {
			return 0, true
		}
	}
	if !fits {
		return 0, false
	}
	nodes[0].mode = "*"
	nodes[0].sums = make([]int64, 1)
	for i, edge := range edges {
		p := edge.Parent
		coPlan(&nodes[i+1], &nodes[p], tables[i+1], tables[p], edge)
	}

	var answer int64
	for _, t := range terms {
		negativeRoot := t.scale == -1
		if negativeRoot {
			t.scale = 1
		}
		for i := len(nodes) - 1; i >= 0; i-- {
			node := &nodes[i]
			node.changed = i == 0 || !node.valid || node.last != t.powers[i]
			if !node.changed {
				for _, child := range node.children {
					if child.changed {
						node.changed = true
						break
					}
				}
			}
			if node.changed {
				if !coReduce(node, tables[i], t.powers[i], i == 0 && negativeRoot) {
					return 0, false
				}
				node.last = t.powers[i]
				node.valid = true
			}
		}
		value, ok := coMul(t.scale, nodes[0].sums[0])
		if !ok {
			return 0, false
		}
		answer, ok = coAdd(answer, value)
		if !ok {
			return 0, false
		}
	}
	return answer, true
}
