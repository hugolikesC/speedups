package engine

import "sort"

const lowestSigned int64 = -1 << 63

// Go defines the wrapped signed result. The sign bits identify overflow.
func addOK(x, y int64) (int64, bool) {
	z := x + y
	return z, ((x ^ z) & (y ^ z)) >= 0
}

func subOK(x, y int64) (int64, bool) {
	z := x - y
	return z, ((x ^ y) & (x ^ z)) >= 0
}

func mulOK(x, y int64) (int64, bool) {
	if x == 0 || y == 0 {
		return 0, true
	}
	if x == 1 {
		return y, true
	}
	if y == 1 {
		return x, true
	}
	// Exclude the sole division overflow before using a division check.
	if y == -1 {
		if x == lowestSigned {
			return 0, false
		}
		return -x, true
	}
	z := x * y
	if x >= -1<<31 && x <= 1<<31 && y >= -1<<31 && y <= 1<<31 {
		return z, true
	}
	return z, z/y == x
}

// At most 48 leaves fit in the expression. Each of the four fields gets
// six bits in its table's word, so multiplying powers cannot carry.
type productTerm struct {
	columns [8]uint32
	factor  int64
}

func combineTerm(list []productTerm, term productTerm, subtract bool) ([]productTerm, bool) {
	for i := range list {
		if list[i].columns != term.columns {
			continue
		}
		var c int64
		var ok bool
		if subtract {
			c, ok = subOK(list[i].factor, term.factor)
		} else {
			c, ok = addOK(list[i].factor, term.factor)
		}
		if !ok {
			return nil, false
		}
		if c == 0 {
			list[i] = list[len(list)-1]
			list = list[:len(list)-1]
		} else {
			list[i].factor = c
		}
		return list, true
	}
	if subtract {
		if term.factor == lowestSigned {
			return nil, false
		}
		term.factor = -term.factor
	}
	return append(list, term), true
}

func expand(e *Expr) ([]productTerm, bool) {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil, true
		}
		return []productTerm{{factor: e.Value}}, true
	case "col":
		t := productTerm{factor: 1}
		t.columns[e.Table] = 1 << (6 * e.Field)
		return []productTerm{t}, true
	}
	if e.Op == "-" && e.L == e.R {
		return nil, true
	}
	if e.Op == "*" && e.R.Op == "int" && e.R.Value == 0 {
		return nil, true
	}
	a, ok := expand(e.L)
	if !ok || (len(a) == 0 && e.Op == "*") {
		return nil, ok
	}
	b, ok := expand(e.R)
	if !ok {
		return nil, false
	}
	if e.Op != "*" {
		for _, t := range b {
			a, ok = combineTerm(a, t, e.Op == "-")
			if !ok {
				return nil, false
			}
		}
		return a, true
	}
	if len(b) == 0 {
		return nil, true
	}
	if len(a) == 1 && len(b) == 1 {
		a[0].factor, ok = mulOK(a[0].factor, b[0].factor)
		if !ok {
			return nil, false
		}
		for j := range a[0].columns {
			a[0].columns[j] += b[0].columns[j]
		}
		return a, true
	}
	out := make([]productTerm, 0, len(a)*len(b))
	for _, u := range a {
		for _, v := range b {
			t := u
			t.factor, ok = mulOK(u.factor, v.factor)
			if !ok {
				return nil, false
			}
			for j := range t.columns {
				t.columns[j] += v.columns[j]
			}
			out, ok = combineTerm(out, t, false)
			if !ok {
				return nil, false
			}
		}
	}
	return out, true
}

type joinMode uint8

const (
	independent joinMode = iota
	equalKey
	exceptKey
	cumulative
)

type rowPlan struct {
	rows     []Row
	live     []int
	keys     map[int64]int
	children []int

	mode   joinMode
	groups int
	bin    []int // first parent group receiving this child row
	pick   []int // one group per live parent row

	choice [64]uint8
	sums   [][]int64
}

// Upward semijoin. Surviving rows have a completion in every child subtree.
// Only the index slices are ever shortened, never the input row slices.
func prune(parent, child *rowPlan, e Edge) bool {
	keep := parent.live[:0]
	if e.Op == "==" {
		keys := make(map[int64]int, len(child.live))
		for _, id := range child.live {
			keys[child.rows[id][e.Right]] = 0
		}
		child.keys = keys
		for _, id := range parent.live {
			if _, found := keys[parent.rows[id][e.Left]]; found {
				keep = append(keep, id)
			}
		}
	} else {
		lo := child.rows[child.live[0]][e.Right]
		hi := lo
		for _, id := range child.live[1:] {
			x := child.rows[id][e.Right]
			if x < lo {
				lo = x
			}
			if x > hi {
				hi = x
			}
		}
		if e.Op == "!=" && lo != hi {
			return true
		}
		for _, id := range parent.live {
			x := parent.rows[id][e.Left]
			if (e.Op == "!=" && x != lo) ||
				(e.Op == "<" && x < hi) || (e.Op == "<=" && x <= hi) ||
				(e.Op == ">" && x > lo) || (e.Op == ">=" && x >= lo) {
				keep = append(keep, id)
			}
		}
	}
	parent.live = keep
	return len(keep) != 0
}

type orderedKeys []int64

func (a orderedKeys) Len() int           { return len(a) }
func (a orderedKeys) Less(i, j int) bool { return a[i] < a[j] }
func (a orderedKeys) Swap(i, j int)      { a[i], a[j] = a[j], a[i] }

func cut(keys orderedKeys, value int64, afterTies bool) int {
	low, high := 0, len(keys)
	for low < high {
		mid := (low + high) / 2
		if keys[mid] < value || (afterTies && keys[mid] == value) {
			low = mid + 1
		} else {
			high = mid
		}
	}
	return low
}

// Downward pass. Only parent values that remain reachable get slots. A
// range predicate puts a child in the first eligible slot in scan order.
func bind(parent, child *rowPlan, e Edge) {
	index := child.keys
	child.keys = nil
	if index == nil {
		index = make(map[int64]int, len(parent.live))
	}
	mode := cumulative
	if e.Op == "==" {
		mode = equalKey
	}
	if e.Op == "!=" {
		mode = exceptKey
	}
	size := 0
	var keys orderedKeys
	for _, id := range parent.live {
		x := parent.rows[id][e.Left]
		if index[x] == 0 {
			size++
			index[x] = size
			if mode == cumulative {
				keys = append(keys, x)
			}
		}
	}
	descending := e.Op == "<" || e.Op == "<="
	afterTies := e.Op == ">" || e.Op == "<="
	if mode == cumulative {
		sort.Sort(keys)
		for j, x := range keys {
			if descending {
				index[x] = size - j
			} else {
				index[x] = j + 1
			}
		}
	}
	all := true
	keep := child.live[:0]
	bins := make([]int, 0, len(child.live))
	for _, id := range child.live {
		x := child.rows[id][e.Right]
		var slot int
		switch mode {
		case equalKey:
			slot = index[x] - 1
			if slot < 0 {
				continue
			}
			if size > 1 {
				all = false
			}
		case exceptKey:
			slot = index[x] - 1
			if slot < 0 {
				slot = size // this row matches every parent
			} else {
				if size == 1 {
					continue
				}
				all = false
			}
		case cumulative:
			slot = cut(keys, x, afterTies)
			if descending {
				slot = size - slot
			}
			if slot == size {
				continue
			}
			if slot != 0 {
				all = false
			}
		}
		keep = append(keep, id)
		bins = append(bins, slot)
	}
	child.live = keep
	// After removing impossible rows, a universal edge can be cut.
	if all {
		return
	}
	child.mode, child.groups, child.bin = mode, size, bins
	child.pick = make([]int, len(parent.live))
	for j, id := range parent.live {
		child.pick[j] = index[parent.rows[id][e.Left]] - 1
	}
}

// For != the final slot contains rows whose key is absent in the parent.
// Usually subtraction from the total suffices. If the total overflows,
// combine disjoint prefixes and suffixes without constructing that total.
func excludeOwn(groups []int64) bool {
	n := len(groups) - 1
	total := groups[n]
	ok := true
	for _, v := range groups[:n] {
		total, ok = addOK(total, v)
		if !ok {
			break
		}
	}
	if ok {
		for i, v := range groups[:n] {
			groups[i], ok = subOK(total, v)
			if !ok {
				return false
			}
		}
		return true
	}
	left := make([]int64, n)
	left[0] = groups[n]
	for i := 1; i < n; i++ {
		left[i], ok = addOK(left[i-1], groups[i-1])
		if !ok {
			return false
		}
	}
	var right int64
	for i := n - 1; i >= 0; i-- {
		old := groups[i]
		groups[i], ok = addOK(left[i], right)
		if !ok {
			return false
		}
		if i > 0 {
			right, ok = addOK(right, old)
			if !ok {
				return false
			}
		}
	}
	return true
}

type contribution struct {
	pick []int
	sums []int64
}

// A zero anywhere makes the row product zero, even if an earlier partial
// product was too wide. Continue looking for that zero on an overflow.
func rowProduct(row *Row, fields []uint8, parts []contribution, pos int) (int64, bool) {
	v, ok := int64(1), true
	for _, field := range fields {
		x := row[field]
		if x == 0 {
			return 0, true
		}
		if ok {
			v, ok = mulOK(v, x)
		}
	}
	for _, part := range parts {
		x := part.sums[part.pick[pos]]
		if x == 0 {
			return 0, true
		}
		if ok {
			v, ok = mulOK(v, x)
		}
	}
	return v, ok
}

func (p *rowPlan) aggregate(nodes []rowPlan, powers uint32, term int) ([]int64, bool) {
	var fields [48]uint8
	count := 0
	for f := uint8(0); powers != 0; f++ {
		for repeats := powers & 63; repeats != 0; repeats-- {
			fields[count] = f
			count++
		}
		powers >>= 6
	}
	var parts [8]contribution
	for j, child := range p.children {
		c := &nodes[child]
		parts[j] = contribution{pick: c.pick, sums: c.sums[c.choice[term]]}
	}
	size := p.groups
	if p.mode == independent {
		size = 1
	}
	if p.mode == exceptKey {
		size++
	}
	values := make([]int64, size)
	if count == 0 && len(p.children) == 0 {
		if p.mode == independent {
			values[0] = int64(len(p.live))
		} else {
			// At most 16384 units can enter any leaf bucket.
			for _, slot := range p.bin {
				values[slot]++
			}
		}
	} else if len(p.children) == 0 && count <= 2 {
		// A leaf sum of at most 16384 products of two fields has
		// magnitude at most 16384 * 10^12, including every partial sum.
		first, second := fields[0], fields[1]
		for pos, id := range p.live {
			v := p.rows[id][first]
			if count == 2 {
				v *= p.rows[id][second]
			}
			slot := 0
			if p.mode != independent {
				slot = p.bin[pos]
			}
			values[slot] += v
		}
	} else {
		for pos, id := range p.live {
			v, ok := rowProduct(&p.rows[id], fields[:count], parts[:len(p.children)], pos)
			if !ok {
				return nil, false
			}
			slot := 0
			if p.mode != independent {
				slot = p.bin[pos]
			}
			values[slot], ok = addOK(values[slot], v)
			if !ok {
				return nil, false
			}
		}
	}
	switch p.mode {
	case cumulative:
		for k := 1; k < len(values); k++ {
			v, ok := addOK(values[k-1], values[k])
			if !ok {
				return nil, false
			}
			values[k] = v
		}
	case exceptKey:
		if !excludeOwn(values) {
			return nil, false
		}
	}
	return values, true
}

// A projection is completely determined by this row's powers and the
// projection selected for each child. IDs never exceed 63.
func project(nodes []rowPlan, i int, terms []productTerm) bool {
	p := &nodes[i]
	var seen [64][8]uint32
	for k := range terms {
		var key [8]uint32
		key[i] = terms[k].columns[i]
		for _, j := range p.children {
			key[j] = uint32(nodes[j].choice[k])
		}
		slot := 0
		for slot < len(p.sums) && key != seen[slot] {
			slot++
		}
		p.choice[k] = uint8(slot)
		if slot == len(p.sums) {
			sums, ok := p.aggregate(nodes, key[i], k)
			if !ok {
				return false
			}
			seen[slot] = key
			p.sums = append(p.sums, sums)
		}
	}
	for _, j := range p.children {
		nodes[j].sums = nil
	}
	return true
}

func finish(nodes []rowPlan, roots []int, terms []productTerm) (int64, bool) {
	// Pack positive and negative terms at opposite ends. Always take a
	// term of the opposite sign when available to avoid transient overflow.
	var amounts [64]int64
	end, start := 0, len(terms)
	for k, term := range terms {
		v, ok := term.factor, true
		for _, i := range roots {
			root := &nodes[i]
			x := root.sums[root.choice[k]][0]
			if x == 0 {
				v, ok = 0, true
				break
			}
			if ok {
				v, ok = mulOK(v, x)
			}
		}
		if !ok {
			return 0, false
		}
		if v < 0 {
			start--
			amounts[start] = v
		} else if v > 0 {
			amounts[end] = v
			end++
		}
	}
	var sum int64
	for pos := 0; pos < end || start < len(terms); {
		var v int64
		if pos < end && (sum <= 0 || start == len(terms)) {
			v = amounts[pos]
			pos++
		} else {
			v = amounts[start]
			start++
		}
		var ok bool
		sum, ok = addOK(sum, v)
		if !ok {
			return 0, false
		}
	}
	return sum, true
}

// Try evaluates one scalar query. A false flag requests an exact wider retry.
func Try(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	for _, rows := range tables {
		if len(rows) == 0 {
			return 0, true
		}
	}
	terms, representable := expand(expr)
	if representable && len(terms) == 0 {
		return 0, true
	}
	if representable && len(terms) == 1 && terms[0].columns == [8]uint32{} {
		free := true
		for _, e := range edges {
			if e.Op != "*" {
				free = false
				break
			}
		}
		if free {
			v := terms[0].factor
			for _, rows := range tables {
				next, ok := mulOK(v, int64(len(rows)))
				if !ok {
					return 0, false
				}
				v = next
			}
			return v, true
		}
	}
	nodes := make([]rowPlan, len(tables))
	for i, rows := range tables {
		live := make([]int, len(rows))
		for j := range live {
			live[j] = j
		}
		nodes[i].rows, nodes[i].live = rows, live
	}
	for i := len(nodes) - 1; i > 0; i-- {
		e := edges[i-1]
		if e.Op != "*" && !prune(&nodes[e.Parent], &nodes[i], e) {
			return 0, true
		}
	}
	if !representable {
		return 0, false
	}
	roots := []int{0}
	for i := 1; i < len(nodes); i++ {
		e := edges[i-1]
		parent, child := &nodes[e.Parent], &nodes[i]
		if e.Op != "*" {
			bind(parent, child, e)
			if len(child.live) == 0 {
				return 0, true
			}
		}
		if child.mode == independent {
			roots = append(roots, i)
		} else {
			parent.children = append(parent.children, i)
		}
	}
	for i := len(nodes) - 1; i >= 0; i-- {
		if !project(nodes, i, terms) {
			return 0, false
		}
	}
	return finish(nodes, roots, terms)
}
