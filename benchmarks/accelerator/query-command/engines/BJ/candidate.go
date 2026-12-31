package engine

import "sort"

func add64(a, b int64) (int64, bool) {
	v := a + b
	if (a^v)&(b^v) < 0 {
		return 0, false
	}
	return v, true
}

func sub64(a, b int64) (int64, bool) {
	v := a - b
	if (a^b)&(a^v) < 0 {
		return 0, false
	}
	return v, true
}

func mul64(a, b int64) (int64, bool) {
	if a == 0 || b == 0 {
		return 0, true
	}
	if a == 1 {
		return b, true
	}
	if b == 1 {
		return a, true
	}
	// The only division that could overflow is the signed minimum divided by -1.
	if a == -1 {
		return sub64(0, b)
	}
	if b == -1 {
		return sub64(0, a)
	}
	v := a * b
	if a >= -1<<31 && a < 1<<31 && b >= -1<<31 && b < 1<<31 {
		return v, true
	}
	if v/a != b {
		return 0, false
	}
	return v, true
}

// Each field uses six bits for its exponent. There are at most 48 leaves.
type monomial struct {
	power [8]uint32
	coeff int64
}

type polynomial struct {
	alias [32]int
	terms [64]monomial
	n     int
}

// Carry the remaining factors through sums instead of building temporary polynomials.
type pendingFactor struct {
	expr *Expr
	next *pendingFactor
}

func (p *polynomial) expand(e *Expr, m monomial, negative bool, rest *pendingFactor) bool {
	for {
		switch e.Op {
		case "+", "-":
			if e.Op == "-" && e.L == e.R {
				return true
			}
			if !p.expand(e.L, m, negative, rest) {
				return false
			}
			if e.Op == "-" {
				negative = !negative
			}
			e = e.R
			continue
		case "*":
			if (e.L.Op == "int" && e.L.Value == 0) || (e.R.Op == "int" && e.R.Value == 0) {
				return true
			}
			return p.expand(e.L, m, negative, &pendingFactor{e.R, rest})
		case "int":
			v := e.Value
			if v == 0 {
				return true
			}
			if v < 0 {
				negative = !negative
				v = -v // Literal magnitude is at most one million.
			}
			// A nonpositive accumulator can hold the magnitude of the signed minimum.
			var ok bool
			m.coeff, ok = mul64(m.coeff, v)
			if !ok {
				return false
			}
		case "col":
			f := p.alias[4*e.Table+e.Field]
			m.power[f/4] += 1 << (6 * (f % 4))
		}
		if rest == nil {
			break
		}
		e, rest = rest.expr, rest.next
	}

	if !negative {
		var ok bool
		m.coeff, ok = sub64(0, m.coeff)
		if !ok {
			return false
		}
	}
	for i := 0; i < p.n; i++ {
		if p.terms[i].power != m.power {
			continue
		}
		if v, ok := add64(p.terms[i].coeff, m.coeff); ok {
			if v == 0 {
				p.n--
				p.terms[i] = p.terms[p.n]
			} else {
				p.terms[i].coeff = v
			}
			return true
		}
		// Keep separate terms if combining the coefficients would overflow.
	}
	p.terms[p.n] = m
	p.n++
	return true
}

const (
	independent = iota
	matching
	complement
	cumulative
)

// A row contributes to one bucket. A parent retrieves one completed bucket.
// Bucket numbers use at most 16384 positive values plus the sentinel zero.
type joinNode struct {
	kind     int
	put, get []uint16
	sums     []int64
	children []*joinNode
	changed  bool
}

// Only keys present on both sides need a positive bucket number.
func sharedKeys(a, b []Row, x, y int, left, right []uint16) int {
	if len(a) > len(b) {
		a, b, x, y, left, right = b, a, y, x, right, left
	}
	keys := make(map[int64]uint16, len(a))
	for i := range a {
		keys[a[i][x]] = 0
	}
	var count uint16
	for i := range b {
		key := b[i][y]
		id, found := keys[key]
		if !found {
			continue
		}
		if id == 0 {
			count++
			id = count
			keys[key] = id
		}
		right[i] = id
	}
	for i := range a {
		left[i] = keys[a[i][x]]
	}
	return int(count)
}

// Normalize to sign*parent >= sign*child + gap. Only bounded input keys
// are converted to int, including shifted keys in [-1000001,1000001].
func orderedKeys(parent, child []Row, e Edge, get, put []uint16) int {
	sign, gap := 1, 0
	if e.Op == "<" || e.Op == "<=" {
		sign = -1
	}
	if e.Op == "<" || e.Op == ">" {
		gap = 1
	}
	base, field := parent, e.Left
	if len(child) < len(parent) {
		base, field = child, e.Right
	}
	keys := make([]int, len(base))
	for i := range base {
		keys[i] = sign * int(base[i][field])
	}
	sort.Ints(keys)
	n := 0
	for _, k := range keys {
		if n == 0 || k != keys[n-1] {
			keys[n] = k
			n++
		}
	}
	keys = keys[:n]

	if len(parent) <= len(child) {
		// Start each child's contribution at the first qualifying parent rank.
		for i := range parent {
			get[i] = uint16(1 + sort.SearchInts(keys, sign*int(parent[i][e.Left])))
		}
		any := false
		for i := range child {
			j := sort.SearchInts(keys, sign*int(child[i][e.Right])+gap)
			if j < n {
				put[i] = uint16(j + 1)
				any = true
			}
		}
		if !any {
			return 0
		}
		return n
	}

	// Here the parent reads through the last qualifying child rank.
	last := 0
	for i := range parent {
		j := sort.SearchInts(keys, sign*int(parent[i][e.Left])+1-gap)
		get[i] = uint16(j)
		if j > last {
			last = j
		}
	}
	for i := range child {
		j := sort.SearchInts(keys, sign*int(child[i][e.Right]))
		if j < last {
			put[i] = uint16(j + 1)
		}
	}
	return last
}

// With one shared key, a constant parent selects exactly the unshared rows.
// Excluded rows can be ignored even when their products would overflow.
func (j *joinNode) singleExclusion() bool {
	for _, id := range j.get {
		if id == 0 {
			return true // Some parents need the full total.
		}
	}
	j.kind = matching
	found := false
	for i, id := range j.put {
		j.put[i] = 1 - id
		found = found || id == 0
	}
	return found
}

func (j *joinNode) prepare(parent, child []Row, e Edge) bool {
	j.put = make([]uint16, len(child))
	j.get = make([]uint16, len(parent))
	var n int
	switch e.Op {
	case "==", "!=":
		n = sharedKeys(parent, child, e.Left, e.Right, j.get, j.put)
		j.kind = matching
		if e.Op == "!=" {
			if n == 0 {
				// Disjoint keys leave two independent components.
				j.kind = independent
				j.sums = make([]int64, 1)
				return true
			}
			j.kind = complement
			if n == 1 && !j.singleExclusion() {
				return false
			}
		}
	default:
		n = orderedKeys(parent, child, e, j.get, j.put)
		j.kind = cumulative
	}
	if n == 0 {
		return false
	}
	j.sums = make([]int64, n+1)
	return true
}

// With at most two fields and no descendants, every partial sum has
// magnitude at most 16384 * 1000000^2, strictly below the signed limit.
func (j *joinNode) shortLeaf(rows []Row, fields []uint8) {
	s := j.sums
	if j.kind == independent {
		var total int64
		switch len(fields) {
		case 0:
			total = int64(len(rows))
		case 1:
			a := fields[0]
			for i := range rows {
				total += rows[i][a]
			}
		case 2:
			a, b := fields[0], fields[1]
			for i := range rows {
				total += rows[i][a] * rows[i][b]
			}
		}
		s[0] = total
		return
	}

	switch len(fields) {
	case 0:
		for _, id := range j.put {
			s[id]++
		}
	case 1:
		a := fields[0]
		for i, id := range j.put {
			s[id] += rows[i][a]
		}
	case 2:
		a, b := fields[0], fields[1]
		for i, id := range j.put {
			s[id] += rows[i][a] * rows[i][b]
		}
	}
	if j.kind != complement {
		s[0] = 0
	}
}

// Evaluate one projected monomial. An unchanged subtree keeps its last vector.
func (j *joinNode) project(rows []Row, power uint32, changed bool) bool {
	for _, c := range j.children {
		changed = changed || c.changed
	}
	j.changed = changed
	if !changed {
		return true
	}
	s := j.sums
	for i := range s {
		s[i] = 0
	}
	var fields [48]uint8
	count := 0
	for f := uint8(0); power != 0; f++ {
		for k := power & 63; k > 0; k-- {
			fields[count] = f
			count++
		}
		power >>= 6
	}

	if len(j.children) == 0 && count <= 2 {
		j.shortLeaf(rows, fields[:count])
	} else if !j.reduce(rows, fields[:count]) {
		return false
	}
	return j.finish()
}

func (j *joinNode) reduce(rows []Row, fields []uint8) bool {
	s := j.sums
rowLoop:
	for i := range rows {
		var bucket uint16
		if j.kind != independent {
			bucket = j.put[i]
			if bucket == 0 && j.kind != complement {
				continue
			}
		}
		v := int64(1)
		// A later factor of zero nullifies even a product too large to hold.
		overflow := false
		var ok bool
		for _, c := range j.children {
			x := c.sums[c.get[i]]
			if x == 0 {
				continue rowLoop
			}
			v, ok = mul64(v, x)
			if !ok {
				overflow = true
			}
		}
		for _, f := range fields {
			x := rows[i][f]
			if x == 0 {
				continue rowLoop
			}
			v, ok = mul64(v, x)
			if !ok {
				overflow = true
			}
		}
		if overflow {
			return false
		}
		s[bucket], ok = add64(s[bucket], v)
		if !ok {
			return false
		}
	}
	return true
}

func (j *joinNode) finish() bool {
	s := j.sums
	switch j.kind {
	case cumulative:
		for i := 2; i < len(s); i++ {
			v, ok := add64(s[i-1], s[i])
			if !ok {
				return false
			}
			s[i] = v
		}
	case complement:
		// Bucket zero holds children with no equal parent. Every parent
		// accepts these. A parent lacking an equal child reads the total.
		total := s[0]
		for _, x := range s[1:] {
			v, ok := add64(total, x)
			if !ok {
				return false
			}
			total = v
		}
		for i := 1; i < len(s); i++ {
			v, ok := sub64(total, s[i])
			if !ok {
				return false
			}
			s[i] = v
		}
		s[0] = total
	}
	return true
}

// Try sums expr over matching physical tuples. A false result requests exact fallback.
func Try(tables [][]Row, edges []Edge, expr *Expr) (int64, bool) {
	for _, rows := range tables {
		if len(rows) == 0 {
			return 0, true
		}
	}

	var poly polynomial
	for i := range poly.alias {
		poly.alias[i] = i
	}
	// Equality makes the joined fields interchangeable on every valid tuple.
	for i, e := range edges {
		if e.Op == "==" {
			poly.alias[4*(i+1)+e.Right] = poly.alias[4*e.Parent+e.Left]
		}
	}
	if !poly.expand(expr, monomial{coeff: -1}, false, nil) {
		return 0, false
	}
	if poly.n == 0 {
		return 0, true
	}

	var nodes [8]joinNode
	var roots [8]*joinNode
	nroots := 0
	for i, rows := range tables {
		node := &nodes[i]
		if i == 0 || edges[i-1].Op == "*" {
			node.sums = make([]int64, 1)
		} else {
			e := edges[i-1]
			if !node.prepare(tables[e.Parent], rows, e) {
				return 0, true
			}
			if node.kind != independent {
				parent := &nodes[e.Parent]
				parent.children = append(parent.children, node)
				continue
			}
		}
		roots[nroots] = node
		nroots++
	}

	var answer int64
	var prev [8]uint32
termLoop:
	for k := 0; k < poly.n; k++ {
		m := &poly.terms[k]
		for i := len(tables) - 1; i >= 0; i-- {
			if !nodes[i].project(tables[i], m.power[i], k == 0 || m.power[i] != prev[i]) {
				return 0, false
			}
		}
		prev = m.power
		for _, root := range roots[:nroots] {
			if root.sums[0] == 0 {
				continue termLoop
			}
		}
		v := m.coeff
		var ok bool
		for _, root := range roots[:nroots] {
			v, ok = mul64(v, root.sums[0])
			if !ok {
				return 0, false
			}
		}
		answer, ok = add64(answer, v)
		if !ok {
			return 0, false
		}
	}
	return answer, true
}
