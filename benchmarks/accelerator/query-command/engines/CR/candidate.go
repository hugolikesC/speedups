package engine

import "sort"

const minSigned int64 = -1 << 63

// A sum can overflow only when like signs produce a different sign.
// A difference can overflow only when unlike signs change the left sign.
func checkedAdd(a, b int64) (int64, bool) {
	s := a + b
	if (a^s)&(b^s) < 0 {
		return 0, false
	}
	return s, true
}

func checkedSub(a, b int64) (int64, bool) {
	s := a - b
	if (a^b)&(a^s) < 0 {
		return 0, false
	}
	return s, true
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
	if (a == minSigned && b == -1) || (b == minSigned && a == -1) {
		return 0, false
	}
	result := a * b
	if a >= -(1<<31) && a < 1<<31 && b >= -(1<<31) && b < 1<<31 {
		return result, true
	}
	if result/b != a {
		return 0, false
	}
	return result, true
}

// Each table uses four six-bit exponents. There are at most 48 leaves,
// so multiplying monomials by adding these codes cannot carry.
type term struct {
	powers      [8]int64
	coefficient int64
}

func combine(dst []term, t term, minus bool) ([]term, bool) {
	for i := range dst {
		if dst[i].powers != t.powers {
			continue
		}
		var v int64
		var ok bool
		if minus {
			v, ok = checkedSub(dst[i].coefficient, t.coefficient)
		} else {
			v, ok = checkedAdd(dst[i].coefficient, t.coefficient)
		}
		if !ok {
			return nil, false
		}
		if v == 0 {
			return append(dst[:i], dst[i+1:]...), true
		}
		dst[i].coefficient = v
		return dst, true
	}
	if minus {
		if t.coefficient == minSigned {
			return nil, false
		}
		t.coefficient = -t.coefficient
	}
	return append(dst, t), true
}

func expand(e *Expr, aliases *[8][4]int) ([]term, bool) {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil, true
		}
		return []term{{coefficient: e.Value}}, true
	case "col":
		k := aliases[e.Table][e.Field]
		t := term{coefficient: 1}
		t.powers[k/4] = int64(1) << (6 * (k % 4))
		return []term{t}, true
	}
	if e.Op == "-" && e.L == e.R {
		return nil, true
	}
	left, ok := expand(e.L, aliases)
	if !ok || (e.Op == "*" && len(left) == 0) {
		return nil, ok
	}
	right, ok := expand(e.R, aliases)
	if !ok {
		return nil, false
	}
	if e.Op != "*" {
		for _, t := range right {
			left, ok = combine(left, t, e.Op == "-")
			if !ok {
				return nil, false
			}
		}
		return left, true
	}
	out := make([]term, 0, len(left)*len(right))
	for _, a := range left {
		for _, b := range right {
			c, fits := checkedMul(a.coefficient, b.coefficient)
			if !fits {
				return nil, false
			}
			t := term{coefficient: c}
			for j := range t.powers {
				t.powers[j] = a.powers[j] + b.powers[j]
			}
			out, ok = combine(out, t, false)
			if !ok {
				return nil, false
			}
		}
	}
	return out, true
}

type thresholds []int64

func (v thresholds) Len() int           { return len(v) }
func (v thresholds) Less(i, j int) bool { return v[i] < v[j] }
func (v thresholds) Swap(i, j int)      { v[i], v[j] = v[j], v[i] }

// A child contributes to one bucket. Parent rows read either a single
// bucket, a complement or a cumulative total in threshold order.
type route struct {
	op     string
	slots  int
	child  []int
	parent []int
}

func build(parent, child []Row, e Edge) (route, bool) {
	r := route{op: e.Op}
	if e.Op == "*" {
		return r, true
	}
	ordered := e.Op != "==" && e.Op != "!="
	descending := e.Op == "<" || e.Op == "<="
	positions := make(map[int64]int)
	var keys thresholds
	for i := range parent {
		x := parent[i][e.Left]
		if positions[x] == 0 {
			positions[x] = len(positions) + 1
			if ordered {
				keys = append(keys, x)
			}
		}
	}
	r.slots = len(positions)
	if ordered {
		sort.Sort(keys)
		for i, x := range keys {
			if descending {
				positions[x] = len(keys) - i
			} else {
				positions[x] = i + 1
			}
		}
	}
	r.parent = make([]int, len(parent))
	for i := range parent {
		r.parent[i] = positions[parent[i][e.Left]]
	}
	r.child = make([]int, len(child))
	anyMatch := false
	if !ordered {
		// A single parent key needs just the sum of unlike rows. Avoid
		// building a possibly overflowing total of the excluded rows.
		invert := e.Op == "!=" && r.slots == 1
		if invert {
			r.op = "=="
		}
		for i := range child {
			slot := positions[child[i][e.Right]]
			if invert {
				slot = 1 - slot
			}
			r.child[i] = slot
			anyMatch = anyMatch || slot != 0 || r.op == "!="
		}
		return r, anyMatch
	}
	// For > and <= the cut is the first parent key strictly above x.
	// For >= and < it is the first key at least x. For < and <=,
	// numbering in descending order turns each answer into a prefix.
	upper := e.Op == ">" || e.Op == "<="
	for i := range child {
		x := child[i][e.Right]
		start := sort.Search(len(keys), func(j int) bool {
			return keys[j] > x || (!upper && keys[j] == x)
		})
		if descending {
			start = len(keys) - start
		}
		if start < len(keys) {
			r.child[i] = start + 1
			anyMatch = true
		}
	}
	return r, anyMatch
}

// Slot zero contributes nowhere except under !=, where it matches
// every parent. Discard unusable rows before evaluating their powers.
func (r *route) initWeights(values []int64) {
	if r.child == nil || r.op == "!=" {
		for i := range values {
			values[i] = 1
		}
		return
	}
	for i, slot := range r.child {
		values[i] = 1
		if slot == 0 {
			values[i] = 0
		}
	}
}

func checkedSum(values []int64) (int64, bool) {
	var total int64
	for _, v := range values {
		next, ok := checkedAdd(total, v)
		if !ok {
			return 0, false
		}
		total = next
	}
	return total, true
}

// Return whether a nonzero parent weight remains, and whether arithmetic fit.
func (r *route) send(parent, child, scratch []int64) (bool, bool) {
	if r.op == "*" {
		total, ok := checkedSum(child)
		if !ok || total == 0 {
			return false, ok
		}
		if total != 1 {
			for i, v := range parent {
				parent[i], ok = checkedMul(v, total)
				if !ok {
					return false, false
				}
			}
		}
		return true, true
	}

	bins := scratch[:r.slots+1]
	for i := range bins {
		bins[i] = 0
	}
	for i, v := range child {
		slot := r.child[i]
		if slot != 0 {
			next, ok := checkedAdd(bins[slot], v)
			if !ok {
				return false, false
			}
			bins[slot] = next
		}
	}
	if r.op == "!=" {
		total, ok := checkedSum(child)
		if !ok {
			return false, false
		}
		for i := 1; i <= r.slots; i++ {
			bins[i], ok = checkedSub(total, bins[i])
			if !ok {
				return false, false
			}
		}
	} else if r.op != "==" {
		for i := 2; i <= r.slots; i++ {
			v, ok := checkedAdd(bins[i-1], bins[i])
			if !ok {
				return false, false
			}
			bins[i] = v
		}
	}
	alive := false
	for i, v := range parent {
		if v == 0 {
			continue
		}
		next, ok := checkedMul(v, bins[r.parent[i]])
		if !ok {
			return false, false
		}
		parent[i] = next
		alive = alive || next != 0
	}
	return alive, true
}

// All factors for one row must read that same physical row.
func scaleRows(rows []Row, values []int64, code int64) bool {
	var fields [4]int
	var powers [4]int64
	used := 0
	for j := 0; code != 0; j++ {
		if power := code & 63; power != 0 {
			fields[used] = j
			powers[used] = power
			used++
		}
		code >>= 6
	}
	if used == 1 && powers[0] == 1 {
		for i, v := range values {
			next, ok := checkedMul(v, rows[i][fields[0]])
			if !ok {
				return false
			}
			values[i] = next
		}
		return true
	}
rowLoop:
	for i, v := range values {
		if v == 0 {
			continue
		}
		row := &rows[i]
		for _, k := range fields[:used] {
			if row[k] == 0 {
				values[i] = 0
				continue rowLoop
			}
		}
		for j, k := range fields[:used] {
			x := row[k]
			for exponent := powers[j]; exponent > 0; exponent >>= 1 {
				var ok bool
				if exponent&1 != 0 {
					v, ok = checkedMul(v, x)
					if !ok {
						return false
					}
				}
				if exponent > 1 {
					x, ok = checkedMul(x, x)
					if !ok {
						return false
					}
				}
			}
		}
		values[i] = v
	}
	return true
}

// Try computes a scalar sum and declines if a required signed operation overflows.
func Try(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	var aliases [8][4]int
	size := 0
	for i, rows := range tables {
		if len(rows) == 0 {
			return 0, true
		}
		size += len(rows)
		for j := range aliases[i] {
			aliases[i][j] = i*4 + j
		}
		if i > 0 {
			e := edges[i-1]
			if e.Op == "==" {
				aliases[i][e.Right] = aliases[e.Parent][e.Left]
			}
		}
	}
	terms, ok := expand(expr, &aliases)
	if !ok || len(terms) == 0 {
		return 0, ok
	}

	var routes [8]route
	maxSlots := 0
	for j, e := range edges {
		r, possible := build(tables[e.Parent], tables[j+1], e)
		if !possible {
			return 0, true
		}
		routes[j+1] = r
		if r.slots > maxSlots {
			maxSlots = r.slots
		}
	}
	scratch := make([]int64, maxSlots+1)
	work := make([]int64, size)
	var values [8][]int64
	offset := 0
	for i, table := range tables {
		values[i] = work[offset : offset+len(table)]
		offset += len(table)
	}

	var answer int64
nextTerm:
	for _, t := range terms {
		for i := range tables {
			routes[i].initWeights(values[i])
		}
		for i := len(tables) - 1; i >= 0; i-- {
			if power := t.powers[i]; power != 0 && !scaleRows(tables[i], values[i], power) {
				return 0, false
			}
			if i != 0 {
				alive, fits := routes[i].send(values[edges[i-1].Parent], values[i], scratch)
				if !fits {
					return 0, false
				}
				if !alive {
					continue nextTerm
				}
			}
		}
		subtotal, fits := checkedSum(values[0])
		if !fits {
			return 0, false
		}
		contribution, fits := checkedMul(subtotal, t.coefficient)
		if !fits {
			return 0, false
		}
		answer, fits = checkedAdd(answer, contribution)
		if !fits {
			return 0, false
		}
	}
	return answer, true
}
