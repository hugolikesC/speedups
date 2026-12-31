package engine

import "sort"

const narrowMin int64 = -1 << 63

func narrowAdd(a, b int64) (int64, bool) {
	r := a + b
	return r, ((r ^ a) & (r ^ b)) >= 0
}

func narrowSub(a, b int64) (int64, bool) {
	r := a - b
	return r, ((a ^ b) & (a ^ r)) >= 0
}

func narrowMul(a, b int64) (int64, bool) {
	if a == 0 || b == 0 {
		return 0, true
	}
	if a == 1 {
		return b, true
	}
	if b == 1 {
		return a, true
	}
	if b == -1 {
		if a == narrowMin {
			return 0, false
		}
		return -a, true
	}
	if a == -1 {
		if b == narrowMin {
			return 0, false
		}
		return -b, true
	}
	result := a * b
	const small int64 = 1 << 31
	if a >= -small && a <= small && b >= -small && b <= small {
		return result, true
	}
	// Zero and both possible minimum-integer divisions were handled above.
	return result, result/b == a
}

// Six bits per field hold every exponent (at most 48 leaves).
type narrowTerm struct {
	power [8]int64
	coeff int64
}

func narrowMerge(out []narrowTerm, t narrowTerm, subtract bool) ([]narrowTerm, bool) {
	for i := range out {
		if out[i].power != t.power {
			continue
		}
		var c int64
		var ok bool
		if subtract {
			c, ok = narrowSub(out[i].coeff, t.coeff)
		} else {
			c, ok = narrowAdd(out[i].coeff, t.coeff)
		}
		if !ok {
			return nil, false
		}
		if c == 0 {
			copy(out[i:], out[i+1:])
			out = out[:len(out)-1]
		} else {
			out[i].coeff = c
		}
		return out, true
	}
	if subtract {
		if t.coeff == narrowMin {
			return nil, false
		}
		t.coeff = -t.coeff
	}
	return append(out, t), true
}

func narrowExpand(e *Expr, edges []Edge) ([]narrowTerm, bool) {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil, true
		}
		return []narrowTerm{{coeff: e.Value}}, true
	case "col":
		// Every surviving choice agrees on both sides of each equality.
		// Keep the edge for membership and multiplicity.
		i, field := e.Table, e.Field
		for i > 0 {
			edge := edges[i-1]
			if edge.Op != "==" || field != edge.Right {
				break
			}
			i, field = edge.Parent, edge.Left
		}
		t := narrowTerm{coeff: 1}
		t.power[i] = 1 << (6 * field)
		return []narrowTerm{t}, true
	case "-":
		if e.L == e.R {
			return nil, true
		}
	case "*":
		if (e.L.Op == "int" && e.L.Value == 0) || (e.R.Op == "int" && e.R.Value == 0) {
			return nil, true
		}
	}
	left, ok := narrowExpand(e.L, edges)
	if !ok || (len(left) == 0 && e.Op == "*") {
		return nil, ok
	}
	right, ok := narrowExpand(e.R, edges)
	if !ok {
		return nil, false
	}
	if e.Op != "*" {
		for _, t := range right {
			left, ok = narrowMerge(left, t, e.Op == "-")
			if !ok {
				return nil, false
			}
		}
		return left, true
	}
	out := make([]narrowTerm, 0, len(left)*len(right))
	for _, x := range left {
		for _, y := range right {
			t := x
			t.coeff, ok = narrowMul(x.coeff, y.coeff)
			if !ok {
				return nil, false
			}
			for i := range t.power {
				t.power[i] += y.power[i]
			}
			out, ok = narrowMerge(out, t, false)
			if !ok {
				return nil, false
			}
		}
	}
	return out, true
}

// The physical row numbers never change, even when another child prunes
// its parent. Each edge shares these two rank arrays across all terms.
type narrowNode struct {
	live      []int
	children  []int
	bucket    []int // physical child row to first contributing bucket
	pick      []int // physical parent row to requested answer
	sums      []int64
	op        string
	ready     bool
	lastPower int64
}

type narrowKeys []int64

func (a narrowKeys) Len() int           { return len(a) }
func (a narrowKeys) Less(i, j int) bool { return a[i] < a[j] }
func (a narrowKeys) Swap(i, j int)      { a[i], a[j] = a[j], a[i] }

// Compute all exclusions without forming the full sum. Only used when
// the total itself overflows. Bucket zero matches every parent.
func narrowSides(s []int64) bool {
	right := make([]int64, len(s))
	for i := len(s) - 2; i >= 1; i-- {
		x, ok := narrowAdd(right[i+1], s[i+1])
		if !ok {
			return false
		}
		right[i] = x
	}
	left := s[0]
	for i := 1; i < len(s); i++ {
		next := s[i]
		x, ok := narrowAdd(left, right[i])
		if !ok {
			return false
		}
		s[i] = x
		if i+1 < len(s) {
			left, ok = narrowAdd(left, next)
			if !ok {
				return false
			}
		}
	}
	return true
}

func (node *narrowNode) finish() bool {
	s := node.sums
	switch node.op {
	case "!=":
		var total int64
		for _, v := range s {
			x, ok := narrowAdd(total, v)
			if !ok {
				return narrowSides(s)
			}
			total = x
		}
		for i := 1; i < len(s); i++ {
			x, ok := narrowSub(total, s[i])
			if !ok {
				return false
			}
			s[i] = x
		}
	case "<", "<=", ">", ">=":
		for i := 2; i < len(s); i++ {
			x, ok := narrowAdd(s[i-1], s[i])
			if !ok {
				return false
			}
			s[i] = x
		}
	}
	return true
}

// Layout also propagates existence from leaves to root. These initial
// counts are counts of physical rows, bounded by 16384 on each edge.
func narrowLayout(child, parent *narrowNode, rows, parents []Row, e Edge) bool {
	child.op = e.Op
	child.ready = len(child.children) == 0
	if e.Op == "*" {
		child.sums = []int64{int64(len(child.live))}
		return true
	}
	ordered := e.Op != "==" && e.Op != "!="
	flip := e.Op == "<" || e.Op == "<="
	inclusive := e.Op == ">=" || e.Op == "<="
	ranks := make(map[int64]int)
	var keys narrowKeys
	child.pick = make([]int, len(parents))
	for _, id := range parent.live {
		v := parents[id][e.Left]
		// All input keys are bounded by one million in magnitude.
		if flip {
			v = -v
		}
		slot := ranks[v]
		if slot == 0 {
			slot = len(ranks) + 1
			ranks[v] = slot
			if ordered {
				keys = append(keys, v)
			}
		}
		child.pick[id] = slot
	}
	if ordered {
		sort.Sort(keys)
		for i, k := range keys {
			ranks[k] = i + 1
		}
		for _, id := range parent.live {
			k := parents[id][e.Left]
			if flip {
				k = -k
			}
			child.pick[id] = ranks[k]
		}
	}

	child.sums = make([]int64, len(ranks)+1)
	child.bucket = make([]int, len(rows))
	keep := child.live[:0]
	for _, id := range child.live {
		key := rows[id][e.Right]
		var bucket int
		if ordered {
			if flip {
				key = -key
			}
			// First parent threshold above the child, or equal when inclusive.
			lo, hi := 0, len(keys)
			for lo < hi {
				mid := (lo + hi) / 2
				if keys[mid] > key || (inclusive && keys[mid] == key) {
					hi = mid
				} else {
					lo = mid + 1
				}
			}
			if lo == len(keys) {
				continue
			}
			bucket = lo + 1
		} else {
			bucket = ranks[key]
			if e.Op == "==" && bucket == 0 {
				continue
			}
			if e.Op == "!=" && len(ranks) == 1 && bucket != 0 {
				continue
			}
		}
		child.bucket[id] = bucket
		child.sums[bucket]++
		keep = append(keep, id)
	}
	child.live = keep
	if !child.finish() {
		return false
	}
	keep = parent.live[:0]
	for _, id := range parent.live {
		if child.sums[child.pick[id]] != 0 {
			keep = append(keep, id)
		}
	}
	parent.live = keep
	return true
}

// Evaluate a projected monomial. A child sum is used exactly once,
// irrespective of how many of its columns occur in the expression.
func (node *narrowNode) evaluate(rows []Row, nodes []narrowNode, power int64) bool {
	for i := range node.sums {
		node.sums[i] = 0
	}
	var fields [48]int
	used := 0
	for j := 0; power != 0; j++ {
		for k := power & 63; k > 0; k-- {
			fields[used] = j
			used++
		}
		power >>= 6
	}

rowLoop:
	for _, id := range node.live {
		value := int64(1)
		var ok bool
		if used != 0 {
			row := &rows[id]
			if used > 3 {
				// A later zero can erase a product too wide to form.
				for _, j := range fields[:used] {
					if row[j] == 0 {
						continue rowLoop
					}
				}
			}
			value = row[fields[0]]
			for _, j := range fields[1:used] {
				value, ok = narrowMul(value, row[j])
				if !ok {
					return false
				}
			}
		}
		for _, index := range node.children {
			if value == 0 {
				break
			}
			child := &nodes[index]
			slot := 0
			if child.pick != nil {
				slot = child.pick[id]
			}
			value, ok = narrowMul(value, child.sums[slot])
			if !ok {
				return false
			}
		}
		slot := 0
		if node.bucket != nil {
			slot = node.bucket[id]
		}
		node.sums[slot], ok = narrowAdd(node.sums[slot], value)
		if !ok {
			return false
		}
	}
	return node.finish()
}

// Try returns an exact scalar sum or declines if checked arithmetic fails.
func Try(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	for _, rows := range tables {
		if len(rows) == 0 {
			return 0, true
		}
	}
	if len(tables) == 1 && expr.Op == "col" {
		var total int64
		for i := range tables[0] {
			total += tables[0][i][expr.Field] // at most 16384 * 1000000 in magnitude
		}
		return total, true
	}
	terms, ok := narrowExpand(expr, edges)
	if !ok {
		return 0, false
	}
	if len(terms) == 0 {
		return 0, true
	}
	if len(terms) == 1 && terms[0].power == [8]int64{} {
		free := true
		for _, edge := range edges {
			if edge.Op != "*" {
				free = false
				break
			}
		}
		if free {
			total := terms[0].coeff
			for _, table := range tables {
				total, ok = narrowMul(total, int64(len(table)))
				if !ok {
					return 0, false
				}
			}
			return total, true
		}
	}

	nodes := make([]narrowNode, len(tables))
	for i, rows := range tables {
		live := make([]int, len(rows))
		for j := range live {
			live[j] = j
		}
		nodes[i].live = live
	}
	for i := len(tables) - 1; i > 0; i-- {
		edge := edges[i-1]
		p := edge.Parent
		nodes[p].children = append(nodes[p].children, i)
		if !narrowLayout(&nodes[i], &nodes[p], tables[i], tables[p], edge) {
			return 0, false
		}
		if len(nodes[i].live) == 0 || len(nodes[p].live) == 0 {
			return 0, true
		}
	}
	nodes[0].sums = make([]int64, 1)
	var answer int64
	for _, t := range terms {
		var changed [8]bool
		for i := len(nodes) - 1; i >= 0; i-- {
			node := &nodes[i]
			refresh := !node.ready || node.lastPower != t.power[i]
			if !refresh {
				for _, j := range node.children {
					if changed[j] {
						refresh = true
						break
					}
				}
			}
			if refresh {
				if !node.evaluate(tables[i], nodes, t.power[i]) {
					return 0, false
				}
				node.lastPower = t.power[i]
				node.ready = true
				changed[i] = true
			}
		}
		amount, ok := narrowMul(t.coeff, nodes[0].sums[0])
		if !ok {
			return 0, false
		}
		answer, ok = narrowAdd(answer, amount)
		if !ok {
			return 0, false
		}
	}
	return answer, true
}
