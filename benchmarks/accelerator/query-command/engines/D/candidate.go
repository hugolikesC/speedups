package engine

import (
	"math/big"
	"math/bits"
	"sort"
)

// Wide values are immutable once published. A small value never has a
// non-nil wide field, so copying a cell or a cached total is safe.
type exactValue struct {
	small int64
	wide  *big.Int
}

func exactSmall(v int64) exactValue { return exactValue{small: v} }

func exactResult(z *big.Int) exactValue {
	if z.IsInt64() {
		return exactSmall(z.Int64())
	}
	return exactValue{wide: z}
}

func (x exactValue) read(tmp *big.Int) *big.Int {
	if x.wide != nil {
		return x.wide
	}
	return tmp.SetInt64(x.small)
}

func (x exactValue) zero() bool { return x.small == 0 && x.wide == nil }

func (x exactValue) plus(y exactValue) exactValue {
	if x.wide == nil && y.wide == nil {
		a, b := x.small, y.small
		s := a + b
		if (a^s)&(b^s) >= 0 {
			return exactSmall(s)
		}
	} else if x.zero() {
		return y
	} else if y.zero() {
		return x
	}
	var a, b big.Int
	return exactResult(new(big.Int).Add(x.read(&a), y.read(&b)))
}

func (x exactValue) minus(y exactValue) exactValue {
	if x.wide == nil && y.wide == nil {
		a, b := x.small, y.small
		s := a - b
		if (a^b)&(a^s) >= 0 {
			return exactSmall(s)
		}
	} else if y.zero() {
		return x
	}
	var a, b big.Int
	return exactResult(new(big.Int).Sub(x.read(&a), y.read(&b)))
}

func exactMagnitude(x int64) uint64 {
	if x < 0 {
		return uint64(-(x + 1)) + 1
	}
	return uint64(x)
}

func (x exactValue) times(y exactValue) exactValue {
	if x.small == 1 {
		return y
	}
	if y.small == 1 {
		return x
	}
	if x.zero() || y.zero() {
		return exactValue{}
	}
	if x.wide == nil && y.wide == nil {
		a, b := x.small, y.small
		hi, lo := bits.Mul64(exactMagnitude(a), exactMagnitude(b))
		if hi == 0 {
			if lo < 1<<63 {
				v := int64(lo)
				if a^b < 0 {
					v = -v
				}
				return exactSmall(v)
			}
			if lo == 1<<63 && a^b < 0 {
				return exactSmall(-1 << 63)
			}
		}
	}
	var a, b big.Int
	return exactResult(new(big.Int).Mul(x.read(&a), y.read(&b)))
}

// One exponent byte per column. A term contains at most 48 column
// references, so addition of packed powers never carries between bytes.
type exactKey [8]uint32
type exactTerm struct {
	key    exactKey
	factor exactValue
}

func exactExpand(expr *Expr, tables [][]Row) []exactTerm {
	switch expr.Op {
	case "int":
		if expr.Value == 0 {
			return nil
		}
		return []exactTerm{{factor: exactSmall(expr.Value)}}
	case "col":
		if len(tables[expr.Table]) == 1 {
			c := tables[expr.Table][0][expr.Field]
			if c == 0 {
				return nil
			}
			return []exactTerm{{factor: exactSmall(c)}}
		}
		t := exactTerm{factor: exactSmall(1)}
		t.key[expr.Table] = 1 << (8 * expr.Field)
		return []exactTerm{t}
	}
	left := exactExpand(expr.L, tables)
	if expr.Op == "*" && len(left) == 0 {
		return nil
	}
	right := exactExpand(expr.R, tables)
	if expr.Op != "*" {
		if expr.Op == "-" {
			for i := range right {
				right[i].factor = exactSmall(0).minus(right[i].factor)
			}
		}
		return append(left, right...)
	}
	out := make([]exactTerm, 0, len(left)*len(right))
	for _, a := range left {
		for _, b := range right {
			t := exactTerm{factor: a.factor.times(b.factor)}
			for i := range tables {
				t.key[i] = a.key[i] + b.key[i]
			}
			out = append(out, t)
		}
	}
	return out
}

// Collect duplicate monomials in encounter order and remove cancellations.
func exactMerge(terms []exactTerm) []exactTerm {
	if len(terms) == 0 {
		return nil
	}
	if len(terms) == 1 {
		if terms[0].factor.zero() {
			return nil
		}
		return terms
	}
	seen := make(map[exactKey]int, len(terms))
	out := terms[:0]
	for _, t := range terms {
		if t.factor.zero() {
			continue
		}
		if j, ok := seen[t.key]; ok {
			out[j].factor = out[j].factor.plus(t.factor)
		} else {
			seen[t.key] = len(out)
			out = append(out, t)
		}
	}
	k := 0
	for _, t := range out {
		if !t.factor.zero() {
			out[k] = t
			k++
		}
	}
	return out[:k]
}

type exactKeys []int64

func (k exactKeys) Len() int           { return len(k) }
func (k exactKeys) Less(i, j int) bool { return k[i] < k[j] }
func (k exactKeys) Swap(i, j int)      { k[i], k[j] = k[j], k[i] }

// Each address fits in 16 bits, including the missing-key slot at zero.
type exactIndex struct {
	bucket  []uint16
	lookup  []uint16
	width   int
	ordered bool
	except  bool
}

// A nil index with true means every pair is eligible. A false result
// means the whole query has no matching selections.
func exactPlan(parent, child []Row, e Edge) (*exactIndex, bool) {
	if e.Op == "*" {
		return nil, true
	}
	ordered := e.Op != "==" && e.Op != "!="
	ids := make(map[int64]uint16)
	bucket := make([]uint16, len(child))
	for i := range child {
		k := child[i][e.Right]
		id := ids[k]
		if id == 0 {
			id = uint16(len(ids) + 1)
			ids[k] = id
		}
		bucket[i] = id
	}
	width := len(ids)
	reverse := e.Op == "<" || e.Op == "<="
	upper := e.Op == "<" || e.Op == ">="
	var keys exactKeys
	if ordered {
		keys = make(exactKeys, 0, width)
		for k := range ids {
			keys = append(keys, k)
		}
		sort.Sort(keys)
		rank := make([]uint16, width+1)
		for i, k := range keys {
			if reverse {
				rank[ids[k]] = uint16(width - i)
			} else {
				rank[ids[k]] = uint16(i + 1)
			}
		}
		for i, id := range bucket {
			bucket[i] = rank[id]
		}
	}

	lookup := make([]uint16, len(parent))
	possible, universal := false, true
	for i := range parent {
		v := parent[i][e.Left]
		var slot uint16
		switch e.Op {
		case "==":
			slot = ids[v]
			possible = possible || slot != 0
			universal = universal && slot != 0 && width == 1
		case "!=":
			slot = ids[v]
			possible = possible || slot == 0 || width > 1
			universal = universal && slot == 0
		default:
			// Ascending lower or upper bound. For parent < child and
			// parent <= child, reverse the buckets to use a prefix too.
			lo, hi := 0, width
			for lo < hi {
				mid := (lo + hi) / 2
				if keys[mid] < v || (upper && keys[mid] == v) {
					lo = mid + 1
				} else {
					hi = mid
				}
			}
			if reverse {
				lo = width - lo
			}
			slot = uint16(lo)
			possible = possible || lo > 0
			universal = universal && lo == width
		}
		lookup[i] = slot
	}
	if !possible {
		return nil, false
	}
	if universal {
		return nil, true
	}
	return &exactIndex{bucket: bucket, lookup: lookup, width: width, ordered: ordered, except: e.Op == "!="}, true
}

type exactNode struct {
	id       int
	rows     []Row
	link     *exactIndex
	children []*exactNode
	members  uint8

	// Two optional vectors per non-root node. A parent's row reads the
	// selected vector through the immutable lookup in this node's link.
	counts []exactValue
	work   []exactValue
	active []exactValue
	last   exactKey
}

func (n *exactNode) localKey(key exactKey) exactKey {
	for i := range key {
		if n.members&(1<<i) == 0 {
			key[i] = 0
		}
	}
	return key
}

func (n *exactNode) prepare(key exactKey) {
	local := n.localKey(key)
	if local == (exactKey{}) {
		if n.counts == nil {
			n.counts = make([]exactValue, n.link.width+1)
			n.aggregate(local, n.counts)
		}
		n.active = n.counts
		return
	}
	if n.work == nil || n.last != local {
		if n.work == nil {
			n.work = make([]exactValue, n.link.width+1)
		} else {
			for j := range n.work {
				n.work[j] = exactValue{}
			}
		}
		n.aggregate(local, n.work)
		n.last = local
	}
	n.active = n.work
}

func exactPower(v exactValue, p uint32) exactValue {
	out := exactSmall(1)
	for p != 0 {
		if p&1 != 0 {
			out = out.times(v)
		}
		p >>= 1
		if p != 0 {
			v = v.times(v)
		}
	}
	return out
}

func (n *exactNode) aggregate(key exactKey, totals []exactValue) {
	for _, child := range n.children {
		child.prepare(key)
	}
	link := n.link
	local := key[n.id]
	if local == 0 && len(n.children) == 0 {
		if link == nil {
			totals[0] = exactSmall(int64(len(n.rows)))
			return
		}
		// This leaf count cannot exceed 16,384 physical rows.
		for _, slot := range link.bucket {
			totals[slot].small++
		}
	} else {
		var columns [4]int
		var powers [4]uint32
		fields := 0
		for j := 0; local != 0; j++ {
			if p := local & 255; p != 0 {
				columns[fields], powers[fields] = j, p
				fields++
			}
			local >>= 8
		}
		// Siblings become independent only after fixing this specific row.
	rows:
		for r := range n.rows {
			value := exactSmall(1)
			for _, child := range n.children {
				v := child.active[child.link.lookup[r]]
				if v.zero() {
					continue rows
				}
				value = value.times(v)
			}
			for k := 0; k < fields; k++ {
				v := exactSmall(n.rows[r][columns[k]])
				if v.zero() {
					continue rows
				}
				if powers[k] > 1 {
					v = exactPower(v, powers[k])
				}
				value = value.times(v)
			}
			slot := uint16(0)
			if link != nil {
				slot = link.bucket[r]
			}
			totals[slot] = totals[slot].plus(value)
		}
	}
	if link == nil {
		return
	}
	if link.ordered {
		for j := 1; j < len(totals); j++ {
			totals[j] = totals[j].plus(totals[j-1])
		}
	} else if link.except {
		var all exactValue
		for _, v := range totals[1:] {
			all = all.plus(v)
		}
		// Missing keys use slot zero and therefore receive all contributions.
		for j, v := range totals {
			totals[j] = all.minus(v)
		}
	}
}

func (n *exactNode) total(key exactKey) exactValue {
	var result [1]exactValue
	n.aggregate(key, result[:])
	return result[0]
}

// Disconnected components produce scalars. Shared local powers are summed
// once, then coefficients with identical remaining powers can cancel.
func (n *exactNode) eliminate(terms []exactTerm) []exactTerm {
	if len(terms) == 1 {
		t := &terms[0]
		local := n.localKey(t.key)
		t.factor = t.factor.times(n.total(local))
		if t.factor.zero() {
			return nil
		}
		for k := range local {
			t.key[k] ^= local[k]
		}
		return terms
	}
	cache := make(map[exactKey]exactValue)
	for j := range terms {
		t := &terms[j]
		local := n.localKey(t.key)
		v, ok := cache[local]
		if !ok {
			v = n.total(local)
			cache[local] = v
		}
		t.factor = t.factor.times(v)
		for k := range local {
			t.key[k] ^= local[k]
		}
	}
	return exactMerge(terms)
}

// Solve sums the expression once per matching selection of physical rows.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	for _, rows := range tables {
		if len(rows) == 0 {
			return new(big.Int)
		}
	}
	terms := exactMerge(exactExpand(expr, tables))
	if len(terms) == 0 {
		return new(big.Int)
	}

	nodes := make([]exactNode, len(tables))
	for i, rows := range tables {
		nodes[i] = exactNode{id: i, rows: rows, members: 1 << i}
	}
	// Each child has already collected all its constrained descendants.
	for i := len(tables) - 1; i > 0; i-- {
		e := edges[i-1]
		child, parent := &nodes[i], &nodes[e.Parent]
		link, ok := exactPlan(parent.rows, child.rows, e)
		if !ok {
			return new(big.Int)
		}
		if link != nil {
			child.link = link
			parent.children = append(parent.children, child)
			parent.members |= child.members
		}
	}

	// The first table always belongs to a root and is evaluated last.
	for i := 1; i < len(nodes); i++ {
		if nodes[i].link == nil {
			terms = nodes[i].eliminate(terms)
			if len(terms) == 0 {
				return new(big.Int)
			}
		}
	}
	var sum exactValue
	for _, t := range terms {
		sum = sum.plus(t.factor.times(nodes[0].total(t.key)))
	}
	if sum.wide != nil {
		return new(big.Int).Set(sum.wide)
	}
	return big.NewInt(sum.small)
}
