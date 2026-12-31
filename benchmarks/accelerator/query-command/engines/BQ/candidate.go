package engine

import "sort"

// Addition overflows precisely when equal signs produce the opposite sign.
func bqAdd(a, b int64) (int64, bool) {
	s := a + b
	return s, ((s ^ a) & (s ^ b)) >= 0
}

func bqSub(a, b int64) (int64, bool) {
	s := a - b
	return s, ((a ^ b) & (a ^ s)) >= 0
}

func bqMul(a, b int64) (int64, bool) {
	if a == 0 || b == 0 {
		return 0, true
	}
	if a == 1 {
		return b, true
	}
	if b == 1 {
		return a, true
	}
	// Exclude the signed minimum divided by -1 before testing the product.
	if a == -1 {
		return bqSub(0, b)
	}
	if b == -1 {
		return bqSub(0, a)
	}
	p := a * b
	if a >= -1<<31 && a < 1<<31 && b >= -1<<31 && b < 1<<31 {
		return p, true
	}
	return p, p/a == b
}

// Every product has at most 48 leaves. Four byte-sized exponents per
// table can be added without a carry between fields.
type bqTerm struct {
	factors [8]uint32
	weight  int64
	code    [8]uint8
}

func bqMerge(dst []bqTerm, src bqTerm, subtract bool) ([]bqTerm, bool) {
	for i := range dst {
		if dst[i].factors != src.factors {
			continue
		}
		var v int64
		var ok bool
		if subtract {
			v, ok = bqSub(dst[i].weight, src.weight)
		} else {
			v, ok = bqAdd(dst[i].weight, src.weight)
		}
		if !ok {
			return nil, false
		}
		if v == 0 {
			dst[i] = dst[len(dst)-1]
			dst = dst[:len(dst)-1]
		} else {
			dst[i].weight = v
		}
		return dst, true
	}
	if subtract {
		v, ok := bqSub(0, src.weight)
		if !ok {
			return nil, false
		}
		src.weight = v
	}
	return append(dst, src), true
}

func bqExpand(e *Expr) ([]bqTerm, bool) {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil, true
		}
		return []bqTerm{{weight: e.Value}}, true
	case "col":
		t := bqTerm{weight: 1}
		t.factors[e.Table] = 1 << (8 * e.Field)
		return []bqTerm{t}, true
	case "-":
		if e.L == e.R {
			return nil, true
		}
	case "*":
		if (e.L.Op == "int" && e.L.Value == 0) || (e.R.Op == "int" && e.R.Value == 0) {
			return nil, true
		}
	}
	a, ok := bqExpand(e.L)
	if !ok || (e.Op == "*" && len(a) == 0) {
		return nil, ok
	}
	b, ok := bqExpand(e.R)
	if !ok {
		return nil, false
	}
	if e.Op != "*" {
		for _, y := range b {
			a, ok = bqMerge(a, y, e.Op == "-")
			if !ok {
				return nil, false
			}
		}
		return a, true
	}
	out := make([]bqTerm, 0, len(a)*len(b))
	for _, x := range a {
		for _, y := range b {
			z := x
			z.weight, ok = bqMul(x.weight, y.weight)
			if !ok {
				return nil, false
			}
			for i := range z.factors {
				z.factors[i] += y.factors[i]
			}
			out, ok = bqMerge(out, z, false)
			if !ok {
				return nil, false
			}
		}
	}
	return out, true
}

// A message groups all parent rows requesting the same child selection.
type bqShape struct {
	fields   uint32
	children [8]uint8
}

type bqMoment struct {
	shape bqShape
	uses  int
	saved []int64
}

type bqInput struct {
	child  int
	lookup []uint16
}

type bqNode struct {
	rows                     []Row
	live                     []uint16
	inputs                   []bqInput
	group                    []uint16
	width                    int
	prefix, exclude, needAll bool
	moments                  []bqMoment
	scratch                  []int64
}

type bqKeys []int64

func (s bqKeys) Len() int           { return len(s) }
func (s bqKeys) Less(i, j int) bool { return s[i] < s[j] }
func (s bqKeys) Swap(i, j int)      { s[i], s[j] = s[j], s[i] }

// Number of distinct keys below pivot, including ties if inclusive.
func bqCut(keys bqKeys, pivot int64, inclusive bool) int {
	lo, hi := 0, len(keys)
	for lo < hi {
		mid := (lo + hi) >> 1
		if keys[mid] < pivot || (inclusive && keys[mid] == pivot) {
			lo = mid + 1
		} else {
			hi = mid
		}
	}
	return lo
}

type bqIndex struct {
	count int
	low   int64
	dense []uint16
	ids   map[int64]uint16
	keys  bqKeys
}

func bqBuild(child *bqNode, field int, ordered, reverse bool, group []uint16) bqIndex {
	lo := child.rows[child.live[0]][field]
	hi := lo
	for _, r := range child.live[1:] {
		k := child.rows[r][field]
		if k < lo {
			lo = k
		} else if k > hi {
			hi = k
		}
	}
	// For a narrow domain the cumulative presence bitmap gives both
	// exact membership and sorted ranks in linear space and time.
	span := int(hi - lo + 1)
	if span <= 2*len(child.live) {
		ranks := make([]uint16, span+1)
		for _, r := range child.live {
			ranks[child.rows[r][field]-lo+1] = 1
		}
		for i := 1; i <= span; i++ {
			ranks[i] += ranks[i-1]
		}
		count := ranks[span]
		for _, r := range child.live {
			rank := ranks[child.rows[r][field]-lo+1]
			if reverse {
				rank = count + 1 - rank
			}
			group[r] = rank
		}
		return bqIndex{count: int(count), low: lo, dense: ranks}
	}
	ids := make(map[int64]uint16)
	var keys bqKeys
	for _, r := range child.live {
		key := child.rows[r][field]
		id := ids[key]
		if id == 0 {
			id = uint16(len(ids) + 1)
			ids[key] = id
			if ordered {
				keys = append(keys, key)
			}
		}
		group[r] = id
	}
	count := len(ids)
	if ordered {
		sort.Sort(keys)
		rank := make([]uint16, count+1)
		for i, key := range keys {
			pos := i + 1
			if reverse {
				pos = count - i
			}
			rank[ids[key]] = uint16(pos)
		}
		for _, r := range child.live {
			group[r] = rank[group[r]]
		}
	}
	return bqIndex{count: count, ids: ids, keys: keys}
}

func (ix *bqIndex) cut(key int64, ordered, upper, reverse bool) uint16 {
	if !ordered {
		if ix.dense == nil {
			return ix.ids[key]
		}
		p := key - ix.low + 1
		if p <= 0 || p >= int64(len(ix.dense)) || ix.dense[p] == ix.dense[p-1] {
			return 0
		}
		return ix.dense[p]
	}
	var n int
	if ix.dense == nil {
		n = bqCut(ix.keys, key, upper)
	} else {
		p := key - ix.low
		if upper {
			p++
		}
		if p >= int64(len(ix.dense)) {
			n = ix.count
		} else if p > 0 {
			n = int(ix.dense[p])
		}
	}
	if reverse {
		n = ix.count - n
	}
	return uint16(n)
}

// All parents with the same key request the same filtered scalar.
func bqOneKey(parent, child *bqNode, e Edge) bool {
	k := parent.rows[parent.live[0]][e.Left]
	for _, r := range parent.live[1:] {
		if parent.rows[r][e.Left] != k {
			return false
		}
	}
	kept := child.live[:0]
	for _, r := range child.live {
		y := child.rows[r][e.Right]
		var match bool
		switch e.Op {
		case "==":
			match = k == y
		case "!=":
			match = k != y
		case "<":
			match = k < y
		case "<=":
			match = k <= y
		case ">":
			match = k > y
		case ">=":
			match = k >= y
		}
		if match {
			kept = append(kept, r)
		}
	}
	child.live = kept
	return true
}

// Process edges bottom up. The parent's remaining rows must each
// have a matching row in every child subtree processed so far.
func bqLink(parent, child *bqNode, index int, edge Edge) bool {
	if edge.Op == "*" {
		return true
	}
	if bqOneKey(parent, child, edge) {
		return len(child.live) != 0
	}
	ordered := edge.Op != "==" && edge.Op != "!="
	reverse := edge.Op == "<" || edge.Op == "<="
	upper := edge.Op == ">=" || edge.Op == "<"
	group := make([]uint16, len(child.rows))
	ix := bqBuild(child, edge.Right, ordered, reverse, group)
	count := ix.count
	lookup := make([]uint16, len(parent.rows))
	used := make([]uint16, count+1)
	distinct := 0
	kept := parent.live[:0]
	for _, r := range parent.live {
		key := parent.rows[r][edge.Left]
		cut := ix.cut(key, ordered, upper, reverse)
		if edge.Op == "!=" {
			if count == 1 && cut != 0 {
				continue
			}
		} else if cut == 0 {
			continue
		}
		kept = append(kept, r)
		lookup[r] = cut
		if used[cut] == 0 {
			distinct++
			used[cut] = 1
		}
	}
	parent.live = kept
	if distinct == 0 {
		return false
	}
	// A common selection can be factored out as a separate scalar.
	if distinct == 1 {
		cut := lookup[kept[0]]
		keep := child.live[:0]
		for _, r := range child.live {
			g := group[r]
			if (ordered && g <= cut) || (edge.Op == "==" && g == cut) ||
				(edge.Op == "!=" && g != cut) {
				keep = append(keep, r)
			}
		}
		child.live = keep
		return len(keep) != 0
	}
	// For ordered edges, keys between two requested cutoffs contribute
	// together. Map them to the next requested cutoff, or zero if unused.
	child.prefix = ordered
	child.exclude = edge.Op == "!="
	child.needAll = used[0] != 0
	level := distinct - int(used[0])
	child.width = level + 1
	used[0] = 0
	var next uint16
	for i := count; i > 0; i-- {
		if used[i] != 0 {
			next = uint16(level)
			level--
			used[i] = next
		} else if ordered {
			used[i] = next
		}
	}
	keep := child.live[:0]
	for _, r := range child.live {
		g := used[group[r]]
		if g != 0 || child.exclude {
			group[r] = g
			keep = append(keep, r)
		}
	}
	child.live = keep
	child.group = group
	for _, r := range kept {
		lookup[r] = used[lookup[r]]
	}
	parent.inputs = append(parent.inputs, bqInput{child: index, lookup: lookup})
	return true
}

// Equal local factors and equal child messages imply the same whole
// subtree sum. At most 64 distinct signatures can occur at any node.
func bqRegister(nodes []bqNode, terms []bqTerm) {
	for t := range terms {
		for i := len(nodes) - 1; i >= 0; i-- {
			n := &nodes[i]
			shape := bqShape{fields: terms[t].factors[i]}
			for _, in := range n.inputs {
				shape.children[in.child] = terms[t].code[in.child]
			}
			id := 0
			for id < len(n.moments) && n.moments[id].shape != shape {
				id++
			}
			if id == len(n.moments) {
				n.moments = append(n.moments, bqMoment{shape: shape})
			}
			n.moments[id].uses++
			terms[t].code[i] = uint8(id)
		}
	}
}

func bqLocal(r *Row, cols []uint8) (int64, bool) {
	switch len(cols) {
	case 0:
		return 1, true
	case 1:
		return r[cols[0]], true
	case 2:
		return r[cols[0]] * r[cols[1]], true
	}
	// Three input magnitudes multiply to at most 10^18.
	value := r[cols[0]] * r[cols[1]] * r[cols[2]]
	if value == 0 {
		return 0, true
	}
	for _, col := range cols[3:] {
		if r[col] == 0 {
			return 0, true
		}
	}
	for _, col := range cols[3:] {
		var ok bool
		value, ok = bqMul(value, r[col])
		if !ok {
			return 0, false
		}
	}
	return value, true
}

func bqFinish(n *bqNode, v []int64) bool {
	if n.prefix {
		for i := 2; i < len(v); i++ {
			s, ok := bqAdd(v[i-1], v[i])
			if !ok {
				return false
			}
			v[i] = s
		}
	} else if n.exclude {
		// Group zero is never excluded. Sum up to the penultimate
		// group so a full total is needed only if a parent requests it.
		last := len(v) - 1
		before := v[0]
		var ok bool
		for i := 1; i < last; i++ {
			before, ok = bqAdd(before, v[i])
			if !ok {
				return false
			}
		}
		for i := 1; i < last; i++ {
			others, good := bqSub(before, v[i])
			if !good {
				return false
			}
			v[i], ok = bqAdd(others, v[last])
			if !ok {
				return false
			}
		}
		if n.needAll {
			v[0], ok = bqAdd(before, v[last])
			if !ok {
				return false
			}
		}
		v[last] = before
	}
	return true
}

func bqFill(n *bqNode, fields uint32, values *[8][]int64, dst []int64) bool {
	if len(n.inputs) == 0 && fields == 0 && n.width == 1 {
		dst[0] = int64(len(n.live))
		return true
	}
	var cols [48]uint8
	size := 0
	for field := uint8(0); fields != 0; field++ {
		for k := int(fields & 255); k > 0; k-- {
			cols[size] = field
			size++
		}
		fields >>= 8
	}
	if len(n.inputs) == 0 && size <= 2 {
		// Even a whole bucket is bounded by 16384 * 10^12.
		for _, r := range n.live {
			v := int64(1)
			if size != 0 {
				v = n.rows[r][cols[0]]
				if size == 2 {
					v *= n.rows[r][cols[1]]
				}
			}
			var g uint16
			if n.group != nil {
				g = n.group[r]
			}
			dst[g] += v
		}
		return bqFinish(n, dst)
	}
	var parts [7]int64
rows:
	for _, r := range n.live {
		// A zero child annihilates the row, including large local powers.
		for j, in := range n.inputs {
			v := values[in.child][in.lookup[r]]
			if v == 0 {
				continue rows
			}
			parts[j] = v
		}
		v, ok := bqLocal(&n.rows[r], cols[:size])
		if !ok {
			return false
		}
		if v == 0 {
			continue
		}
		for j := range n.inputs {
			v, ok = bqMul(v, parts[j])
			if !ok {
				return false
			}
		}
		var g uint16
		if n.group != nil {
			g = n.group[r]
		}
		dst[g], ok = bqAdd(dst[g], v)
		if !ok {
			return false
		}
	}
	return bqFinish(n, dst)
}

func bqRead(n *bqNode, id uint8, values *[8][]int64) ([]int64, bool) {
	m := &n.moments[id]
	v := m.saved
	if v == nil {
		v = n.scratch
		n.scratch = nil
		if v == nil {
			v = make([]int64, n.width)
		} else {
			for i := range v {
				v[i] = 0
			}
		}
		if !bqFill(n, m.shape.fields, values, v) {
			return nil, false
		}
	}
	m.uses--
	if m.uses == 0 {
		m.saved = nil
		// The parent consumes v before this table is visited again.
		n.scratch = v
	} else {
		m.saved = v
	}
	return v, true
}

// Try returns a checked sum or (0, false) when wider arithmetic is needed.
func Try(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	for _, rows := range tables {
		if len(rows) == 0 {
			return 0, true
		}
	}
	terms, ok := bqExpand(expr)
	if ok && len(terms) == 0 {
		return 0, true
	}
	nodes := make([]bqNode, len(tables))
	for i, rows := range tables {
		live := make([]uint16, len(rows))
		for j := range live {
			live[j] = uint16(j)
		}
		nodes[i] = bqNode{rows: rows, live: live, width: 1}
	}
	for i := len(nodes) - 1; i > 0; i-- {
		edge := edges[i-1]
		if !bqLink(&nodes[edge.Parent], &nodes[i], i, edge) {
			return 0, true
		}
	}
	// A structurally empty result above is exact even if the polynomial
	// coefficients did not fit during expansion.
	if !ok {
		return 0, false
	}
	if len(terms) > 1 {
		bqRegister(nodes, terms)
	}
	var values [8][]int64
	var answer int64
products:
	for _, term := range terms {
		for i := len(nodes) - 1; i >= 0; i-- {
			if len(terms) == 1 {
				values[i] = make([]int64, nodes[i].width)
				ok = bqFill(&nodes[i], term.factors[i], &values, values[i])
			} else {
				values[i], ok = bqRead(&nodes[i], term.code[i], &values)
			}
			if !ok {
				return 0, false
			}
			if nodes[i].width == 1 && values[i][0] == 0 {
				continue products
			}
		}
		v := term.weight
		for i := range nodes {
			if nodes[i].width == 1 {
				v, ok = bqMul(v, values[i][0])
				if !ok {
					return 0, false
				}
			}
		}
		answer, ok = bqAdd(answer, v)
		if !ok {
			return 0, false
		}
	}
	return answer, true
}
