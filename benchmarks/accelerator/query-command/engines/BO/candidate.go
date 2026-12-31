package engine

import "sort"

// Go defines signed wraparound. A changed sign with same-sign addends,
// or with opposite-sign subtraction operands, detects the lost high bit.
func boAdd(a, b int64) (int64, bool) {
	s := a + b
	if (a^s)&(b^s) < 0 {
		return 0, false
	}
	return s, true
}

func boSub(a, b int64) (int64, bool) {
	s := a - b
	if (a^b)&(a^s) < 0 {
		return 0, false
	}
	return s, true
}

func boMul(a, b int64) (int64, bool) {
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
		return boSub(0, a)
	}
	if a == -1 {
		return boSub(0, b)
	}
	if a >= -1<<31 && a < 1<<31 && b >= -1<<31 && b < 1<<31 {
		return a * b, true
	}
	p := a * b
	if p/b != a {
		return 0, false
	}
	return p, true
}

// Four six-bit exponents per table. Even a single repeated field occurs
// at most 48 times, so addition of packed powers has no carry between fields.
type boPowers [8]int64

type boTerm struct {
	fields boPowers
	weight int64
}

type boAliases [8][4]int

func boMerge(list []boTerm, t boTerm, subtract bool) ([]boTerm, bool) {
	for i := range list {
		if list[i].fields != t.fields {
			continue
		}
		var v int64
		var ok bool
		if subtract {
			v, ok = boSub(list[i].weight, t.weight)
		} else {
			v, ok = boAdd(list[i].weight, t.weight)
		}
		if !ok {
			return nil, false
		}
		if v == 0 {
			list = append(list[:i], list[i+1:]...)
		} else {
			list[i].weight = v
		}
		return list, true
	}
	if subtract {
		var ok bool
		t.weight, ok = boSub(0, t.weight)
		if !ok {
			return nil, false
		}
	}
	return append(list, t), true
}

func boExpand(e *Expr, names *boAliases) ([]boTerm, bool) {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil, true
		}
		return []boTerm{{weight: e.Value}}, true
	case "col":
		name := names[e.Table][e.Field]
		t := boTerm{weight: 1}
		t.fields[name/4] = 1 << (6 * (name % 4))
		return []boTerm{t}, true
	}
	left, ok := boExpand(e.L, names)
	if !ok && e.Op == "*" {
		// A zero right factor can still prove the product is zero.
		right, valid := boExpand(e.R, names)
		return nil, valid && len(right) == 0
	}
	if !ok || e.Op == "*" && len(left) == 0 {
		return nil, ok
	}
	right, ok := boExpand(e.R, names)
	if !ok {
		return nil, false
	}
	if e.Op != "*" {
		for _, t := range right {
			left, ok = boMerge(left, t, e.Op == "-")
			if !ok {
				return nil, false
			}
		}
		return left, true
	}
	out := make([]boTerm, 0, len(left)*len(right))
	for _, a := range left {
		for _, b := range right {
			t := a
			t.weight, ok = boMul(a.weight, b.weight)
			if !ok {
				return nil, false
			}
			for i := range t.fields {
				t.fields[i] += b.fields[i]
			}
			out, ok = boMerge(out, t, false)
			if !ok {
				return nil, false
			}
		}
	}
	return out, true
}

type boItem struct {
	id     int
	copies int64
}

// Combine only rows equal on every field a predicate or term can observe.
// A mostly distinct first block stops this optional compression early.
func boRows(rows []Row, used [4]bool) []boItem {
	if used == [4]bool{} {
		return []boItem{{0, int64(len(rows))}}
	}
	active := make([]boItem, 0, len(rows))
	start := 0
	if len(rows) >= 16 {
		column, count := 0, 0
		for f, keep := range used {
			if keep {
				column = f
				count++
			}
		}
		// A single observed field is common in leaf tables. Hash just
		// that integer and avoid copying the other three fields.
		if count == 1 {
			index := make(map[int64]int)
			for ; start < len(rows); start++ {
				if start == 32 && len(active) >= 30 {
					break
				}
				key := rows[start][column]
				if pos, found := index[key]; found {
					active[pos].copies++
					continue
				}
				index[key] = len(active)
				active = append(active, boItem{start, 1})
			}
		} else {
			index := make(map[Row]int)
			for ; start < len(rows); start++ {
				if start == 32 && len(active) >= 30 {
					break
				}
				r := rows[start]
				for j, keep := range used {
					if !keep {
						r[j] = 0
					}
				}
				if pos, found := index[r]; found {
					active[pos].copies++
					continue
				}
				index[r] = len(active)
				active = append(active, boItem{start, 1})
			}
		}
	}
	for i := start; i < len(rows); i++ {
		active = append(active, boItem{i, 1})
	}
	return active
}

type boMemo struct {
	key  boPowers
	sums []int64
	zero bool
}

type boNode struct {
	rows        []Row
	live        []boItem
	up          Edge
	bucket      []int
	route       []int
	size        int
	children    []int
	members     []int
	count, last boMemo
	values      []int64
}

// An ordered edge selects either keys below a cut or keys at least as
// large as the cut. Sort distinct keys on the smaller side. If that is
// the parent, no parent can distinguish keys between consecutive cuts.
func boOrdered(child, parent *boNode) bool {
	e := child.up
	prefix := e.Op == ">" || e.Op == ">="
	delta := 0
	if e.Op == ">=" || e.Op == "<" {
		delta = 1
	}
	byParent := len(parent.live) < len(child.live)
	source, field, offset := child, e.Right, 0
	if byParent {
		source, field, offset = parent, e.Left, delta
	}
	// All keys and the next integer after each fit even a 32-bit int.
	rank := make(map[int]int, len(source.live))
	keys := make([]int, 0)
	for _, item := range source.live {
		k := int(source.rows[item.id][field]) + offset
		if _, found := rank[k]; !found {
			rank[k] = 0
			keys = append(keys, k)
		}
	}
	sort.Ints(keys)
	for i, k := range keys {
		rank[k] = i
	}
	child.size = len(keys)
	low, high := 0, child.size-1
	if byParent {
		// With m cuts there are m+1 intervals, possibly empty.
		child.size++
		low, high = child.size, -1
	}
	for _, item := range child.live {
		k := int(child.rows[item.id][e.Right])
		if byParent {
			b := sort.SearchInts(keys, k+1) // number of cuts at or below k
			child.bucket[item.id] = b
			if b < low {
				low = b
			}
			if b > high {
				high = b
			}
		} else {
			child.bucket[item.id] = rank[k]
		}
	}
	kept := parent.live[:0]
	for _, item := range parent.live {
		k := int(parent.rows[item.id][e.Left]) + delta
		var cut int
		if byParent {
			cut = rank[k] + 1
		} else {
			cut = sort.SearchInts(keys, k)
		}
		if prefix && cut <= low || !prefix && cut > high {
			continue
		}
		child.route[item.id] = cut
		kept = append(kept, item)
	}
	parent.live = kept
	return len(kept) != 0
}

// Routes use original row positions, even as the live lists shrink.
func boConnect(child, parent *boNode) bool {
	e := child.up
	child.bucket = make([]int, len(child.rows))
	child.route = make([]int, len(parent.rows))
	if e.Op != "==" && e.Op != "!=" {
		return boOrdered(child, parent)
	}
	ids := make(map[int64]int, len(child.live))
	for _, item := range child.live {
		k := child.rows[item.id][e.Right]
		slot, found := ids[k]
		if !found {
			slot = len(ids)
			ids[k] = slot
		}
		child.bucket[item.id] = slot
	}
	child.size = len(ids)
	kept := parent.live[:0]
	for _, item := range parent.live {
		k := parent.rows[item.id][e.Left]
		cut, found := ids[k]
		if e.Op == "==" && !found || e.Op == "!=" && found && child.size == 1 {
			continue
		}
		if !found {
			cut = child.size
		}
		child.route[item.id] = cut
		kept = append(kept, item)
	}
	parent.live = kept
	return len(kept) != 0
}

// Remove keys unreachable from any remaining parent. A common cut means
// every surviving child row can be selected independently of the parent.
func boRestrict(child, parent *boNode) {
	first := child.route[parent.live[0].id]
	lo, hi := first, first
	var allowed []bool
	if child.up.Op == "==" {
		allowed = make([]bool, child.size)
	}
	for _, item := range parent.live {
		cut := child.route[item.id]
		if cut < lo {
			lo = cut
		}
		if cut > hi {
			hi = cut
		}
		if allowed != nil {
			allowed[cut] = true
		}
	}
	kept := child.live[:0]
	for _, item := range child.live {
		b := child.bucket[item.id]
		var keep bool
		switch child.up.Op {
		case "==":
			keep = allowed[b]
		case "!=":
			keep = lo != hi || b != first
		case ">", ">=":
			keep = b < hi
		case "<", "<=":
			keep = b >= lo
		}
		if keep {
			kept = append(kept, item)
		}
	}
	child.live = kept
	if lo == hi {
		child.up.Op = "*"
		child.route, child.bucket = nil, nil
		child.size = 1
	} else if child.up.Op == "!=" && child.size == 2 && hi < 2 {
		// Each parent excludes exactly one of two keys. Route directly
		// to the other bucket without forming a potentially wider total.
		for _, item := range parent.live {
			child.route[item.id] = 1 - child.route[item.id]
		}
		child.up.Op = "=="
	}
}

func boPlan(tables [][]Row, edges []Edge, terms []boTerm) []boNode {
	var used [8][4]bool
	for j, e := range edges {
		if e.Op != "*" {
			used[e.Parent][e.Left] = true
			used[j+1][e.Right] = true
		}
	}
	for _, t := range terms {
		for i, code := range t.fields {
			for f := 0; code != 0; f++ {
				if code&63 != 0 {
					used[i][f] = true
				}
				code >>= 6
			}
		}
	}
	nodes := make([]boNode, len(tables))
	for i, table := range tables {
		n := &nodes[i]
		n.rows, n.live = table, boRows(table, used[i])
		n.members, n.size = []int{i}, 1
		if i == 0 {
			n.up.Op = "*"
		} else {
			n.up = edges[i-1]
		}
	}
	for i := len(nodes) - 1; i > 0; i-- {
		n := &nodes[i]
		if n.up.Op != "*" && !boConnect(n, &nodes[n.up.Parent]) {
			return nil
		}
	}
	for i := 1; i < len(nodes); i++ {
		n := &nodes[i]
		if n.up.Op != "*" {
			boRestrict(n, &nodes[n.up.Parent])
			if len(n.live) == 0 {
				return nil
			}
		}
	}
	// Independent components each contribute a scalar to every term.
	for i := len(nodes) - 1; i > 0; i-- {
		n := &nodes[i]
		if n.up.Op != "*" {
			p := &nodes[n.up.Parent]
			p.children = append(p.children, i)
			p.members = append(p.members, n.members...)
		}
	}
	return nodes
}

// One extra slot supports absent equality keys and the open end of a cut.
func boSweep(sums []int64, op string) bool {
	end := len(sums) - 1
	var total int64
	var ok bool
	switch op {
	case "!=":
		for _, v := range sums[:end] {
			total, ok = boAdd(total, v)
			if !ok {
				return false
			}
		}
		for j, v := range sums[:end] {
			sums[j], ok = boSub(total, v)
			if !ok {
				return false
			}
		}
		sums[end] = total
	case ">", ">=":
		for j, v := range sums[:end] {
			sums[j] = total
			total, ok = boAdd(total, v)
			if !ok {
				return false
			}
		}
		sums[end] = total
	case "<", "<=":
		for j := end - 1; j >= 0; j-- {
			sums[j], ok = boAdd(sums[j], sums[j+1])
			if !ok {
				return false
			}
		}
	}
	return true
}

func boLocal(row Row, fields []int) (int64, bool) {
	// Up to three raw factors have magnitude at most 10^18.
	switch len(fields) {
	case 0:
		return 1, true
	case 1:
		return row[fields[0]], true
	case 2:
		return row[fields[0]] * row[fields[1]], true
	case 3:
		return row[fields[0]] * row[fields[1]] * row[fields[2]], true
	}
	for _, f := range fields {
		if row[f] == 0 {
			return 0, true
		}
	}
	v := row[fields[0]] * row[fields[1]] * row[fields[2]]
	for _, f := range fields[3:] {
		var ok bool
		v, ok = boMul(v, row[f])
		if !ok {
			return 0, false
		}
	}
	return v, true
}

// Keep only two vectors per edge, one count and one recent weighted sum.
// A cache key includes the powers of every still-dependent descendant.
func boAggregate(nodes []boNode, i int, powers boPowers) bool {
	n := &nodes[i]
	var key boPowers
	for _, j := range n.members {
		key[j] = powers[j]
	}
	memo := &n.last
	if key == (boPowers{}) {
		memo = &n.count
	}
	if memo.sums != nil && memo.key == key {
		n.values = memo.sums
		if memo.zero {
			n.values = nil
		}
		return true
	}
	if memo.sums == nil {
		memo.sums = make([]int64, n.size+1)
	} else {
		for j := range memo.sums {
			memo.sums[j] = 0
		}
	}
	memo.key = key
	var factors [48]int
	fields := factors[:0]
	code := powers[i]
	for f := 0; code != 0; f++ {
		for k := code & 63; k > 0; k-- {
			fields = append(fields, f)
		}
		code >>= 6
	}
	var childValues [8]int64
rows:
	for _, item := range n.live {
		for j, c := range n.children {
			child := &nodes[c]
			x := child.values[child.route[item.id]]
			if x == 0 {
				continue rows
			}
			childValues[j] = x
		}
		v, ok := boLocal(n.rows[item.id], fields)
		if !ok {
			return false
		}
		if v == 0 {
			continue
		}
		for j := range n.children {
			v, ok = boMul(v, childValues[j])
			if !ok {
				return false
			}
		}
		if item.copies != 1 {
			v, ok = boMul(v, item.copies)
			if !ok {
				return false
			}
		}
		b := 0
		if n.bucket != nil {
			b = n.bucket[item.id]
		}
		memo.sums[b], ok = boAdd(memo.sums[b], v)
		if !ok {
			return false
		}
	}
	memo.zero = true
	for _, v := range memo.sums {
		if v != 0 {
			memo.zero = false
			break
		}
	}
	if memo.zero {
		n.values = nil
		return true
	}
	n.values = memo.sums
	return boSweep(n.values, n.up.Op)
}

// Try returns the exact sum on success. The caller must use its exact
// fallback if any required intermediate cannot be represented in int64.
func Try(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	var names boAliases
	for i, rows := range tables {
		if len(rows) == 0 {
			return 0, true
		}
		for f := range names[i] {
			names[i][f] = 4*i + f
		}
		if i > 0 {
			e := edges[i-1]
			if e.Op == "==" {
				names[i][e.Right] = names[e.Parent][e.Left]
			}
		}
	}
	terms, ok := boExpand(expr, &names)
	if ok && len(terms) == 0 {
		return 0, true
	}
	nodes := boPlan(tables, edges, terms)
	if nodes == nil {
		return 0, true
	}
	if !ok {
		return 0, false
	}

	// Store positive and negative scalar contributions at opposite ends.
	// Consume opposite signs whenever possible to avoid artificial overflow.
	var partial [64]int64
	pos, neg := 0, len(partial)
termsLoop:
	for _, term := range terms {
		for i := len(nodes) - 1; i >= 0; i-- {
			if !boAggregate(nodes, i, term.fields) {
				return 0, false
			}
			if nodes[i].values == nil {
				continue termsLoop
			}
		}
		v := term.weight
		for i := range nodes {
			if nodes[i].up.Op == "*" {
				v, ok = boMul(v, nodes[i].values[0])
				if !ok {
					return 0, false
				}
			}
		}
		if v < 0 {
			neg--
			partial[neg] = v
		} else {
			partial[pos] = v
			pos++
		}
	}
	var answer int64
	for pos > 0 || neg < len(partial) {
		var v int64
		if neg == len(partial) || answer <= 0 && pos > 0 {
			pos--
			v = partial[pos]
		} else {
			v = partial[neg]
			neg++
		}
		answer, ok = boAdd(answer, v)
		if !ok {
			return 0, false
		}
	}
	return answer, true
}
