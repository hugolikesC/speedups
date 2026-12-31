package engine

import (
	"math/big"
	"sort"
)

// A binary expression with 95 nodes has at most 48 leaves.
type powers [8][4]uint8

type term struct {
	exponents   powers
	coefficient *big.Int
}

// Each returned term owns its coefficient, including when expression nodes
// are shared by the caller. The distribution limit bounds the list length.
func distribute(e *Expr) []term {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return []term{{coefficient: big.NewInt(e.Value)}}
	case "col":
		t := term{coefficient: big.NewInt(1)}
		t.exponents[e.Table][e.Field] = 1
		return []term{t}
	}
	a := distribute(e.L)
	b := distribute(e.R)
	if e.Op == "-" {
		for _, t := range b {
			t.coefficient.Neg(t.coefficient)
		}
	}
	if e.Op != "*" {
		return append(a, b...)
	}
	out := make([]term, 0, len(a)*len(b))
	for _, x := range a {
		for _, y := range b {
			t := term{exponents: x.exponents, coefficient: new(big.Int).Mul(x.coefficient, y.coefficient)}
			for i, fields := range y.exponents {
				for j, degree := range fields {
					t.exponents[i][j] += degree
				}
			}
			out = append(out, t)
		}
	}
	return out
}

func collect(terms []term) []term {
	if len(terms) < 2 {
		return terms
	}
	ids := make(map[powers]int, len(terms))
	out := terms[:0]
	for _, t := range terms {
		if k, found := ids[t.exponents]; found {
			v := out[k].coefficient
			v.Add(v, t.coefficient)
		} else {
			ids[t.exponents] = len(out)
			out = append(out, t)
		}
	}
	live := out[:0]
	for _, t := range out {
		if t.coefficient.Sign() != 0 {
			live = append(live, t)
		}
	}
	return live
}

type thresholds []int64

func (v thresholds) Len() int           { return len(v) }
func (v thresholds) Less(i, j int) bool { return v[i] < v[j] }
func (v thresholds) Swap(i, j int)      { v[i], v[j] = v[j], v[i] }

type node struct {
	children []int
	mask     uint16
	// For each child row, slot gives its destination bucket. For each
	// parent row, rank gives the bucket read after a prefix or complement.
	slot       []int
	rank       []int
	prefix     bool
	complement bool
	sums       []big.Int
	small      []int64
}

// Prepare a filtered edge. A missing rank slice denotes an independent
// choice. False means no parent-child pair can satisfy this comparison.
func (p *node) prepare(parent, child []Row, e Edge) bool {
	ids := make(map[int64]int, len(parent))
	for _, row := range parent {
		key := row[e.Left]
		if _, ok := ids[key]; !ok {
			ids[key] = len(ids)
		}
	}
	width := len(ids)
	ordered := e.Op != "==" && e.Op != "!="
	reverse := e.Op == "<" || e.Op == "<="
	upper := e.Op == ">" || e.Op == "<="
	var keys thresholds
	if ordered {
		keys = make(thresholds, 0, width)
		for k := range ids {
			keys = append(keys, k)
		}
		sort.Sort(keys)
		for i, k := range keys {
			if reverse {
				ids[k] = width - 1 - i
			} else {
				ids[k] = i
			}
		}
	}

	slots := make([]int, len(child))
	anyPair, allPairs := false, true
	for i, row := range child {
		v := row[e.Right]
		if ordered {
			// First parent >= v, or first parent > v for the upper cut.
			start := sort.Search(width, func(j int) bool {
				return keys[j] > v || (!upper && keys[j] == v)
			})
			if reverse {
				start = width - start
			}
			anyPair = anyPair || start < width
			allPairs = allPairs && start == 0
			if start == width {
				start = -1
			}
			slots[i] = start
		} else {
			k, found := ids[v]
			if e.Op == "==" {
				anyPair = anyPair || found
				allPairs = allPairs && found && width == 1
				if !found {
					k = -1
				}
			} else {
				anyPair = anyPair || !found || width > 1
				allPairs = allPairs && !found
				if !found {
					k = width // included in the total for every parent
				}
			}
			slots[i] = k
		}
	}
	if !anyPair {
		return false
	}
	if allPairs {
		return true
	}

	p.slot = slots
	p.rank = make([]int, len(parent))
	for i, row := range parent {
		p.rank[i] = ids[row[e.Left]]
	}
	p.prefix = ordered
	p.complement = e.Op == "!="
	if p.complement {
		width++
	}
	p.sums = make([]big.Int, width)
	return true
}

// A leaf with up to two factors contributes at most 16384 * 10^12 in
// absolute value to any raw bucket. Only this bounded stage uses int64.
func (p *node) leaf(rows []Row, fields [4]uint8) {
	if p.slot == nil && fields == [4]uint8{} {
		p.sums[0].SetInt64(int64(len(rows)))
		return
	}
	if p.small == nil {
		p.small = make([]int64, len(p.sums))
	} else {
		for i := range p.small {
			p.small[i] = 0
		}
	}
	var indices [2]int
	n := 0
	for j, count := range fields {
		for ; count > 0; count-- {
			indices[n] = j
			n++
		}
	}
	for i := range rows {
		k := 0
		if p.slot != nil {
			k = p.slot[i]
			if k < 0 {
				continue
			}
		}
		switch n {
		case 0:
			p.small[k]++
		case 1:
			p.small[k] += rows[i][indices[0]]
		case 2:
			p.small[k] += rows[i][indices[0]] * rows[i][indices[1]]
		}
	}
	for k, sum := range p.small {
		p.sums[k].SetInt64(sum)
	}
}

// Reduce one monomial. Child totals are already indexed by the physical
// parent row. All factors of this table must use that same row.
func (p *node) reduce(rows []Row, fields [4]uint8, nodes []node) {
	if len(p.children) == 0 && fields[0]+fields[1]+fields[2]+fields[3] <= 2 {
		p.leaf(rows, fields)
	} else {
		for k := range p.sums {
			p.sums[k].SetInt64(0)
		}
		var product, field, power big.Int
	rowLoop:
		for i := range rows {
			k := 0
			if p.slot != nil {
				k = p.slot[i]
				if k < 0 {
					continue
				}
			}
			if len(p.children) == 0 {
				product.SetInt64(1)
			}
			for j, child := range p.children {
				q := &nodes[child]
				weight := &q.sums[q.rank[i]]
				if weight.Sign() == 0 {
					continue rowLoop
				}
				if j == 0 {
					product.Set(weight)
				} else {
					product.Mul(&product, weight)
				}
			}
			for j, degree := range fields {
				if degree == 0 {
					continue
				}
				v := rows[i][j]
				if v == 0 {
					continue rowLoop
				}
				if v == 1 {
					continue
				}
				if v == -1 {
					if degree&1 != 0 {
						product.Neg(&product)
					}
					continue
				}
				field.SetInt64(v)
				if degree == 2 {
					field.Mul(&field, &field)
				} else if degree > 2 {
					power.SetInt64(int64(degree))
					field.Exp(&field, &power, nil)
				}
				product.Mul(&product, &field)
			}
			p.sums[k].Add(&p.sums[k], &product)
		}
	}

	if p.prefix {
		for k := 1; k < len(p.sums); k++ {
			p.sums[k].Add(&p.sums[k], &p.sums[k-1])
		}
	} else if p.complement {
		var total big.Int
		for k := range p.sums {
			total.Add(&total, &p.sums[k])
		}
		for k := 0; k+1 < len(p.sums); k++ {
			p.sums[k].Sub(&total, &p.sums[k])
		}
	}
}

// Solve returns the exact scalar sum over all matching physical row choices.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	answer := new(big.Int)
	for _, rows := range tables {
		if len(rows) == 0 {
			return answer
		}
	}
	terms := collect(distribute(expr))
	if len(terms) == 0 {
		return answer
	}
	nodes := make([]node, len(tables))
	for i := len(nodes) - 1; i >= 0; i-- {
		p := &nodes[i]
		p.mask |= 1 << i
		if i > 0 {
			edge := edges[i-1]
			if edge.Op != "*" && !p.prepare(tables[edge.Parent], tables[i], edge) {
				return answer
			}
			if p.rank != nil {
				parent := &nodes[edge.Parent]
				parent.children = append(parent.children, i)
				parent.mask |= p.mask
				continue
			}
		}
		// The root and each unconstrained component contribute a scalar.
		p.sums = make([]big.Int, 1)
	}

	var previous powers
	var subtotal big.Int
	valid := false
	for _, t := range terms {
		var changed uint16
		for i := range nodes {
			if !valid || previous[i] != t.exponents[i] {
				changed |= 1 << i
			}
		}
		subtotal.Set(t.coefficient)
		for i := len(nodes) - 1; i >= 0; i-- {
			p := &nodes[i]
			if changed&p.mask != 0 {
				p.reduce(tables[i], t.exponents[i], nodes)
			}
			if p.rank == nil {
				subtotal.Mul(&subtotal, &p.sums[0])
			}
		}
		answer.Add(answer, &subtotal)
		previous = t.exponents
		valid = true
	}
	return answer
}
