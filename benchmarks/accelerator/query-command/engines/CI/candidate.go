package engine

import "sort"

// Only this private signal asks the caller to retry with wider integers.
type checkedOverflow struct{}

func checkedAdd(a, b int64) int64 {
	s := a + b
	if (a^s)&(b^s) < 0 {
		panic(checkedOverflow{})
	}
	return s
}

func checkedSub(a, b int64) int64 {
	d := a - b
	if (a^b)&(a^d) < 0 {
		panic(checkedOverflow{})
	}
	return d
}

func checkedMul(a, b int64) int64 {
	const small int64 = 1 << 31
	if a >= -small && a < small && b >= -small && b < small {
		return a * b
	}
	if a == 0 || b == 0 {
		return 0
	}
	if a == 1 {
		return b
	}
	if b == 1 {
		return a
	}
	// Handle both orientations of MinInt64 times -1 before division.
	if a == -1 {
		return checkedSub(0, b)
	}
	if b == -1 {
		return checkedSub(0, a)
	}
	product := a * b
	if product/a != b {
		panic(checkedOverflow{})
	}
	return product
}

// Each exponent occupies a byte. At most 48 leaves contribute to any term.
type monomial struct {
	powers      [8]uint32
	coefficient int64
}

type expansion struct {
	terms [64]monomial
	used  int
	edges []Edge
}

type continuation struct {
	factor *Expr
	next   *continuation
}

func (p *expansion) collect(term monomial) {
	for i := 0; i < p.used; i++ {
		if p.terms[i].powers == term.powers {
			v := checkedAdd(p.terms[i].coefficient, term.coefficient)
			if v == 0 {
				p.used--
				p.terms[i] = p.terms[p.used]
			} else {
				p.terms[i].coefficient = v
			}
			return
		}
	}
	p.terms[p.used] = term
	p.used++
}

// Carry the pending factors through each sum. No intermediate lists of
// cross products are built. Joined equal fields name the same variable.
func (p *expansion) expand(e *Expr, term monomial, rest *continuation) {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return
		}
		term.coefficient = checkedMul(term.coefficient, e.Value)
	case "col":
		t, f := e.Table, e.Field
		for t > 0 {
			edge := p.edges[t-1]
			if edge.Op != "==" || edge.Right != f {
				break
			}
			t, f = edge.Parent, edge.Left
		}
		term.powers[t] += uint32(1) << (8 * f)
	case "+", "-":
		p.expand(e.L, term, rest)
		if e.Op == "-" {
			term.coefficient = checkedSub(0, term.coefficient)
		}
		p.expand(e.R, term, rest)
		return
	case "*":
		if e.R.Op == "int" && e.R.Value == 0 {
			return
		}
		p.expand(e.L, term, &continuation{e.R, rest})
		return
	}
	if rest != nil {
		p.expand(rest.factor, term, rest.next)
	} else {
		p.collect(term)
	}
}

func rowProduct(row *Row, powers uint32) int64 {
	switch powers {
	case 1:
		return row[0]
	case 1 << 8:
		return row[1]
	case 1 << 16:
		return row[2]
	case 1 << 24:
		return row[3]
	}
	// Test zero factors first so large, irrelevant powers need no arithmetic.
	for k, bits := 0, powers; bits != 0; k, bits = k+1, bits>>8 {
		if bits&255 != 0 && row[k] == 0 {
			return 0
		}
	}
	value := int64(1)
	for k := 0; powers != 0; k, powers = k+1, powers>>8 {
		base := row[k]
		for power := powers & 255; power != 0; {
			if power&1 != 0 {
				value = checkedMul(value, base)
			}
			power >>= 1
			if power != 0 {
				base = checkedMul(base, base)
			}
		}
	}
	return value
}

type keyList []int64

func (s keyList) Len() int           { return len(s) }
func (s keyList) Less(i, j int) bool { return s[i] < s[j] }
func (s keyList) Swap(i, j int)      { s[i], s[j] = s[j], s[i] }

// Rows map to one bucket each. Zero is reserved for a row that cannot
// join any reachable parent. All row and bucket indices fit in 16 bits.
type stage struct {
	children   [7]int
	childCount int
	slots      []uint16
	picks      []uint16
	sums       []int64
	scalar     int64
	prefix     bool
	complement bool
	valid      bool
	last       uint32
}

func match(a int64, op string, b int64) bool {
	switch op {
	case "==":
		return a == b
	case "!=":
		return a != b
	case "<":
		return a < b
	case "<=":
		return a <= b
	case ">":
		return a > b
	default:
		return a >= b
	}
}

// A single parent key needs no lookup array. Allocate a filter only if
// the child has a rejected row and will be read again.
func (s *stage) uniform(rows []Row, edge Edge, key int64, countOnly bool) bool {
	found := false
	for i := range rows {
		if match(key, edge.Op, rows[i][edge.Right]) {
			found = true
			if countOnly {
				s.scalar++
			} else if s.slots != nil {
				s.slots[i] = 1
			}
		} else if !countOnly && s.slots == nil {
			s.slots = make([]uint16, len(rows))
			for j := 0; j < i; j++ {
				s.slots[j] = 1
			}
		}
	}
	s.valid = countOnly
	return found
}

func (s *stage) finish() {
	if s.prefix {
		for i := 2; i < len(s.sums); i++ {
			s.sums[i] = checkedAdd(s.sums[i], s.sums[i-1])
		}
	} else if s.complement {
		// The common sum can overflow even when every requested
		// complement fits. Build the first complement directly.
		first := s.sums[1]
		var rest int64
		for _, v := range s.sums[2:] {
			rest = checkedAdd(rest, v)
		}
		s.sums[1] = rest
		// The final bucket occurs in every complement. For opposite
		// signs it is safe to add first. Otherwise remove before adding.
		if first^rest < 0 {
			all := checkedAdd(first, rest)
			for i := 2; i+1 < len(s.sums); i++ {
				s.sums[i] = checkedSub(all, s.sums[i])
			}
		} else {
			for i := 2; i+1 < len(s.sums); i++ {
				s.sums[i] = checkedAdd(checkedSub(rest, s.sums[i]), first)
			}
		}
	}
}

func firstRank(keys keyList, threshold int64) uint16 {
	lo, hi := 0, len(keys)
	for lo < hi {
		mid := (lo + hi) / 2
		if keys[mid] < threshold {
			lo = mid + 1
		} else {
			hi = mid
		}
	}
	if lo == len(keys) {
		return 0
	}
	return uint16(lo + 1)
}

func (s *stage) index(parent *stage, parents, rows []Row, edge Edge, countOnly bool) bool {
	ids := make(map[int64]uint16)
	var single int64
	for i := range parents {
		if parent.slots != nil && parent.slots[i] == 0 {
			continue
		}
		single = parents[i][edge.Left]
		if ids[single] == 0 {
			ids[single] = uint16(len(ids) + 1)
		}
	}
	if len(ids) == 0 {
		return false
	}
	if len(ids) == 1 {
		return s.uniform(rows, edge, single, countOnly)
	}

	s.complement = edge.Op == "!="
	s.prefix = edge.Op != "==" && !s.complement
	reverse := edge.Op == "<" || edge.Op == "<="
	strict := edge.Op == "<" || edge.Op == ">"
	var keys keyList
	if s.prefix {
		keys = make(keyList, 0, len(ids))
		for v := range ids {
			if reverse {
				v = -v
			}
			keys = append(keys, v)
		}
		sort.Sort(keys)
		for i, v := range keys {
			if reverse {
				v = -v
			}
			ids[v] = uint16(i + 1)
		}
	}
	size := len(ids) + 1
	if s.complement {
		size++
	}
	s.sums = make([]int64, size)
	s.picks = make([]uint16, len(parents))
	for i := range parents {
		s.picks[i] = ids[parents[i][edge.Left]]
	}
	if !countOnly {
		s.slots = make([]uint16, len(rows))
	}
	found := false
	for i := range rows {
		v := rows[i][edge.Right]
		var slot uint16
		if s.prefix {
			// Normalize to parent >= threshold. Only original bounded
			// fields are negated or incremented in this rank calculation.
			if reverse {
				v = -v
			}
			if strict {
				v++
			}
			slot = firstRank(keys, v)
		} else {
			slot = ids[v]
			if slot == 0 && s.complement {
				slot = uint16(size - 1)
			}
		}
		if slot != 0 {
			found = true
			if countOnly {
				s.sums[slot]++
			} else {
				s.slots[i] = slot
			}
		}
	}
	if countOnly {
		s.finish()
		s.valid = true
	}
	return found
}

// Aggregate as each row is evaluated. A root or a uniform edge needs
// just one scalar. No temporary vector of row products is materialized.
func (s *stage) reduce(rows []Row, powers uint32, stages *[8]stage) {
	s.last = powers
	s.valid = true
	if powers == 0 && s.childCount == 0 && s.slots == nil && s.sums == nil {
		s.scalar = int64(len(rows))
		return
	}
	s.scalar = 0
	for i := range s.sums {
		s.sums[i] = 0
	}
rowLoop:
	for i := range rows {
		var slot uint16
		if s.slots != nil {
			slot = s.slots[i]
			if slot == 0 {
				continue
			}
		}
		value := int64(1)
		for _, child := range s.children[:s.childCount] {
			c := &stages[child]
			factor := c.scalar
			if c.sums != nil {
				factor = c.sums[c.picks[i]]
			}
			if factor == 0 {
				continue rowLoop
			}
			value = checkedMul(value, factor)
		}
		if powers != 0 {
			value = checkedMul(value, rowProduct(&rows[i], powers))
		}
		if s.sums == nil {
			s.scalar = checkedAdd(s.scalar, value)
		} else {
			s.sums[slot] = checkedAdd(s.sums[slot], value)
		}
	}
	s.finish()
}

// Try returns the exact answer, or (0, false) on checked arithmetic overflow.
func Try(tables [][]Row, edges []Edge, expr *Expr) (answer int64, ok bool) {
	defer func() {
		if why := recover(); why != nil {
			if _, overflow := why.(checkedOverflow); !overflow {
				panic(why)
			}
			answer, ok = 0, false
		}
	}()
	for _, rows := range tables {
		if len(rows) == 0 {
			return 0, true
		}
	}
	poly := expansion{edges: edges}
	poly.expand(expr, monomial{coefficient: 1}, nil)
	if poly.used == 0 {
		return 0, true
	}

	var stages [8]stage
	var referenced [8]bool
	for i := 0; i < poly.used; i++ {
		for t, p := range poly.terms[i].powers {
			if p != 0 {
				referenced[t] = true
			}
		}
	}
	var roots [8]int
	rootCount := 1 // table zero is always a root
	for k, e := range edges {
		j := k + 1
		if e.Op == "*" {
			roots[rootCount] = j
			rootCount++
		} else {
			p := &stages[e.Parent]
			p.children[p.childCount] = j
			p.childCount++
		}
	}
	for k, e := range edges {
		i := k + 1
		if e.Op == "*" {
			continue
		}
		s := &stages[i]
		counts := s.childCount == 0 && !referenced[i]
		if !s.index(&stages[e.Parent], tables[e.Parent], tables[i], e, counts) {
			return 0, true
		}
	}

	for term := range poly.terms[:poly.used] {
		m := &poly.terms[term]
		var changed [8]bool
		for i := len(tables) - 1; i >= 0; i-- {
			s := &stages[i]
			if s.valid && !changed[i] && s.last == m.powers[i] {
				continue
			}
			s.reduce(tables[i], m.powers[i], &stages)
			if i > 0 && edges[i-1].Op != "*" {
				changed[edges[i-1].Parent] = true
			}
		}
		contribution := m.coefficient
		for _, root := range roots[:rootCount] {
			if stages[root].scalar == 0 {
				contribution = 0
				break
			}
		}
		if contribution != 0 {
			for _, root := range roots[:rootCount] {
				contribution = checkedMul(contribution, stages[root].scalar)
			}
			answer = checkedAdd(answer, contribution)
		}
	}
	return answer, true
}
