package engine

import (
	"math/big"
	"math/bits"
	"sort"
)

// A wide value is immutable. Arithmetic always writes to a fresh destination
// and moves a result that fits back into the signed machine word.
type amount struct {
	word int64
	wide *big.Int
}

func small(x int64) amount { return amount{word: x} }

func (x amount) view(tmp *big.Int) *big.Int {
	if x.wide != nil {
		return x.wide
	}
	return tmp.SetInt64(x.word)
}

func compact(x *big.Int) amount {
	if x.IsInt64() {
		return small(x.Int64())
	}
	return amount{wide: x}
}

func plus(x, y amount) amount {
	if x.wide == nil && y.wide == nil {
		z := x.word + y.word
		if (z^x.word)&(z^y.word) >= 0 {
			return small(z)
		}
	} else if x == (amount{}) {
		return y
	} else if y == (amount{}) {
		return x
	}
	var a, b big.Int
	return compact(new(big.Int).Add(x.view(&a), y.view(&b)))
}

func minus(x, y amount) amount {
	if x.wide == nil && y.wide == nil {
		z := x.word - y.word
		if (x.word^y.word)&(x.word^z) >= 0 {
			return small(z)
		}
	} else if y == (amount{}) {
		return x
	}
	var a, b big.Int
	return compact(new(big.Int).Sub(x.view(&a), y.view(&b)))
}

func times(x, y amount) amount {
	if x.wide == nil {
		if x.word == 0 {
			return x
		}
		if x.word == 1 {
			return y
		}
	}
	if y.wide == nil {
		if y.word == 0 {
			return y
		}
		if y.word == 1 {
			return x
		}
	}
	if x.wide == nil && y.wide == nil {
		// Correct the unsigned high word for each negative operand.
		// The signed product fits iff that word is the low word's sign extension.
		hi, lo := bits.Mul64(uint64(x.word), uint64(y.word))
		hi -= uint64(x.word>>63) & uint64(y.word)
		hi -= uint64(y.word>>63) & uint64(x.word)
		if hi == uint64(int64(lo)>>63) {
			return small(int64(lo))
		}
	}
	var a, b big.Int
	return compact(new(big.Int).Mul(x.view(&a), y.view(&b)))
}

func power(base amount, exponent uint32) amount {
	result := small(1)
	for exponent != 0 {
		if exponent&1 != 0 {
			result = times(result, base)
		}
		exponent >>= 1
		if exponent != 0 {
			base = times(base, base)
		}
	}
	return result
}

// The direct path is bounded by the number of possible row selections.
func matches(x, y int64, op string) bool {
	switch op {
	case "==":
		return x == y
	case "!=":
		return x != y
	case "<":
		return x < y
	case "<=":
		return x <= y
	case ">":
		return x > y
	case ">=":
		return x >= y
	}
	return true
}

func literal(e *Expr, rows *[8]Row) amount {
	switch e.Op {
	case "int":
		return small(e.Value)
	case "col":
		return small(rows[e.Table][e.Field])
	case "+":
		return plus(literal(e.L, rows), literal(e.R, rows))
	case "-":
		return minus(literal(e.L, rows), literal(e.R, rows))
	}
	return times(literal(e.L, rows), literal(e.R, rows))
}

func tiny(tables [][]Row, edges []Edge, e *Expr, rows *[8]Row, i int) amount {
	if i == len(tables) {
		return literal(e, rows)
	}
	var sum amount
	var edge Edge
	if i != 0 {
		edge = edges[i-1]
	}
	for _, row := range tables[i] {
		if i != 0 && !matches(rows[edge.Parent][edge.Left], row[edge.Right], edge.Op) {
			continue
		}
		rows[i] = row
		sum = plus(sum, tiny(tables, edges, e, rows, i+1))
	}
	return sum
}

// Six bits per exponent cover all 48 possible leaves in a product.
type term struct {
	powers [8]uint32
	factor amount
}

type pending struct {
	expr *Expr
	rest *pending
}

// Distribute a product by continuing each additive branch with its remaining
// factors. The output holds only distinct, nonzero monomials.
func expand(tables [][]Row, e *Expr, rest *pending, t term, out *[]term) {
	switch e.Op {
	case "int":
		t.factor = times(t.factor, small(e.Value))
	case "col":
		if len(tables[e.Table]) == 1 {
			t.factor = times(t.factor, small(tables[e.Table][0][e.Field]))
		} else {
			t.powers[e.Table] += uint32(1) << (6 * e.Field)
		}
	case "*":
		more := pending{e.R, rest}
		expand(tables, e.L, &more, t, out)
		return
	default:
		expand(tables, e.L, rest, t, out)
		if e.Op == "-" {
			t.factor = minus(amount{}, t.factor)
		}
		expand(tables, e.R, rest, t, out)
		return
	}
	if t.factor == (amount{}) {
		return
	}
	if rest != nil {
		expand(tables, rest.expr, rest.rest, t, out)
		return
	}
	for i := range *out {
		prior := &(*out)[i]
		if prior.powers == t.powers {
			prior.factor = plus(prior.factor, t.factor)
			if prior.factor == (amount{}) {
				last := len(*out) - 1
				*prior = (*out)[last]
				*out = (*out)[:last]
			}
			return
		}
	}
	*out = append(*out, t)
}

const (
	separate = iota
	equalKey
	excludeKey
	prefix
	suffix
)

type link struct {
	mode int
	slot []uint16
	take []uint16
	sums []amount
}

// Each child contributes to one slot. Each parent reads one completed sum.
// Rank indices up to 16384 inclusive fit in uint16.
func prepare(parents, children []Row, e Edge) (link, bool) {
	if e.Op == "*" {
		return link{}, true
	}
	if len(parents) == 1 && len(children) == 1 {
		return link{}, matches(parents[0][e.Left], children[0][e.Right], e.Op)
	}
	storage := make([]uint16, len(parents)+len(children))
	out := link{take: storage[:len(parents)], slot: storage[len(parents):]}
	parentFirst := len(parents) < len(children)
	first, second := parents, children
	a, b := e.Left, e.Right
	ranks, cuts := out.take, out.slot
	if !parentFirst {
		first, second = children, parents
		a, b = e.Right, e.Left
		ranks, cuts = out.slot, out.take
	}
	// A singleton needs just a mask. In either orientation, slot one
	// holds matches and no matching pair uses slot zero.
	if len(first) == 1 {
		ranks[0] = 1
		x := first[0][a]
		hits := 0
		for i := range second {
			left, right := x, second[i][b]
			if !parentFirst {
				left, right = right, left
			}
			if matches(left, right, e.Op) {
				cuts[i] = 1
				hits++
			}
		}
		if hits == 0 || hits == len(second) {
			return link{}, hits != 0
		}
		out.mode = equalKey
		out.sums = make([]amount, 2)
		return out, true
	}
	if e.Op == "==" || e.Op == "!=" {
		ids := make(map[int64]uint16, len(first))
		for i := range first {
			x := first[i][a]
			id := ids[x]
			if id == 0 {
				id = uint16(len(ids) + 1)
				ids[x] = id
			}
			ranks[i] = id
		}
		hit, miss := false, false
		for i := range second {
			id := ids[second[i][b]]
			cuts[i] = id
			if id == 0 {
				miss = true
			} else {
				hit = true
			}
		}
		if !hit {
			return link{}, e.Op == "!="
		}
		if len(ids) == 1 && !miss {
			return link{}, e.Op == "=="
		}
		out.mode = equalKey
		if e.Op == "!=" {
			out.mode = excludeKey
		}
		out.sums = make([]amount, len(ids)+1)
		return out, true
	}

	// Sorting only the smaller side bounds both the search and the bins.
	// Field values, even with a unit adjustment, fit a signed 32-bit int.
	keys := make([]int, len(first))
	for i := range first {
		keys[i] = int(first[i][a])
	}
	sort.Ints(keys)
	distinct := 0
	for _, key := range keys {
		if distinct == 0 || key != keys[distinct-1] {
			keys[distinct] = key
			distinct++
		}
	}
	keys = keys[:distinct]
	useSuffix := e.Op == "<" || e.Op == "<="
	out.mode = prefix
	if useSuffix {
		out.mode = suffix
	}

	// With child ranks, a cut counts the child keys below a boundary.
	// With parent ranks, a cut instead marks where a child begins or ends.
	shift := 0
	if parentFirst == useSuffix {
		shift = 1
	}
	for i := range first {
		ranks[i] = uint16(sort.SearchInts(keys, int(first[i][a])) + shift)
	}
	bump := 0
	if e.Op == ">" || e.Op == "<=" {
		bump = 1
	}
	if !parentFirst {
		bump = 1 - bump
	}
	low, high := distinct, 0
	for i := range second {
		cut := sort.SearchInts(keys, int(second[i][b])+bump)
		cuts[i] = uint16(cut)
		if cut < low {
			low = cut
		}
		if cut > high {
			high = cut
		}
	}
	if low == high && (low == 0 || low == distinct) {
		all := (shift == 0 && low == 0) || (shift == 1 && low == distinct)
		return link{}, all
	}
	out.sums = make([]amount, distinct+1)
	return out, true
}

func (l *link) finish() {
	bins := l.sums
	switch l.mode {
	case excludeKey:
		var total amount
		for _, x := range bins {
			total = plus(total, x)
		}
		for i, x := range bins {
			bins[i] = minus(total, x)
		}
	case prefix:
		for i := 1; i < len(bins); i++ {
			bins[i] = plus(bins[i-1], bins[i])
		}
	case suffix:
		for i := len(bins) - 2; i >= 0; i-- {
			bins[i] = plus(bins[i+1], bins[i])
		}
	}
}

type node struct {
	link
	children uint16
	scalar   amount
}

func product(row *Row, code uint32) amount {
	value := small(1)
	for code != 0 {
		f := bits.TrailingZeros32(code) / 6
		count := (code >> (6 * f)) & 63
		factor := small(row[f])
		if factor.word == 0 {
			return factor
		}
		if count > 1 {
			factor = power(factor, count)
		}
		value = times(value, factor)
		code ^= count << (6 * f)
	}
	return value
}

func (n *node) reduce(rows []Row, code uint32, tree *[8]node, reuse bool) {
	bins := n.sums
	if reuse {
		for j := range bins {
			bins[j] = amount{}
		}
	}
	// Even two fields multiplied per leaf row give an absolute sum
	// bounded by 16384 * 10^12, so these paths need no widening.
	if n.children == 0 {
		if code == 0 {
			if n.mode == separate {
				n.scalar = small(int64(len(rows)))
				return
			}
			for _, j := range n.slot {
				bins[j].word++
			}
			n.finish()
			return
		}
		field := bits.TrailingZeros32(code) / 6
		remaining := code - (uint32(1) << (6 * field))
		if remaining == 0 {
			if n.mode == separate {
				var total int64
				for i := range rows {
					total += rows[i][field]
				}
				n.scalar = small(total)
				return
			}
			for i, j := range n.slot {
				bins[j].word += rows[i][field]
			}
			n.finish()
			return
		}
		other := bits.TrailingZeros32(remaining) / 6
		if remaining == uint32(1)<<(6*other) {
			if n.mode == separate {
				var total int64
				for i := range rows {
					total += rows[i][field] * rows[i][other]
				}
				n.scalar = small(total)
				return
			}
			for i, j := range n.slot {
				bins[j].word += rows[i][field] * rows[i][other]
			}
			n.finish()
			return
		}
	}

	var sum amount
	for i := range rows {
		if n.mode == equalKey && n.slot[i] == 0 {
			continue
		}
		value := product(&rows[i], code)
		for children := n.children; children != 0 && value != (amount{}); children &= children - 1 {
			child := &tree[bits.TrailingZeros16(children)]
			value = times(value, child.sums[child.take[i]])
		}
		if n.mode == separate {
			sum = plus(sum, value)
		} else {
			j := n.slot[i]
			bins[j] = plus(bins[j], value)
		}
	}
	n.scalar = sum
	n.finish()
}

func query(tables [][]Row, edges []Edge, expr *Expr) amount {
	choices := 1
	for _, rows := range tables {
		if len(rows) == 0 {
			return amount{}
		}
		if choices <= 16 {
			choices *= len(rows)
		}
	}
	if choices <= 16 {
		var selected [8]Row
		return tiny(tables, edges, expr, &selected, 0)
	}

	var initial [8]term
	terms := initial[:0]
	expand(tables, expr, nil, term{factor: small(1)}, &terms)
	if len(terms) == 0 {
		return amount{}
	}

	var tree [8]node
	for i, e := range edges {
		child := i + 1
		plan, ok := prepare(tables[e.Parent], tables[child], e)
		if !ok {
			return amount{}
		}
		tree[child].link = plan
		if plan.mode != separate {
			tree[e.Parent].children |= uint16(1) << child
		}
	}
	var result amount
	for t := range terms {
		contribution := terms[t].factor
		var dirty uint16
		for i := len(tables) - 1; i >= 0; i-- {
			n := &tree[i]
			code := terms[t].powers[i]
			if t == 0 || code != terms[t-1].powers[i] || dirty&(uint16(1)<<i) != 0 {
				n.reduce(tables[i], code, &tree, t != 0)
				if n.mode != separate {
					dirty |= uint16(1) << edges[i-1].Parent
				}
			}
			if n.mode == separate {
				contribution = times(contribution, n.scalar)
			}
		}
		result = plus(result, contribution)
	}
	return result
}

// Solve returns a new exact integer. All query state is local to this call.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	if expr.Op == "int" && expr.Value == 0 {
		return new(big.Int)
	}
	// A single literal or column over independent tables needs no plan.
	if expr.Op == "int" || expr.Op == "col" {
		for _, edge := range edges {
			if edge.Op != "*" {
				return query(tables, edges, expr).view(new(big.Int))
			}
		}
		skip := -1
		value := small(expr.Value)
		if expr.Op == "col" {
			skip = expr.Table
			var sum int64
			for i := range tables[skip] {
				sum += tables[skip][i][expr.Field]
			}
			value = small(sum)
		}
		for i, rows := range tables {
			if i != skip {
				value = times(value, small(int64(len(rows))))
			}
		}
		return value.view(new(big.Int))
	}
	answer := query(tables, edges, expr)
	return answer.view(new(big.Int))
}
