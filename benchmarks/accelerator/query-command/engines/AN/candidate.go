// Package engine sums arithmetic expressions over related tables.
package engine

import (
	"math/big"
	"math/bits"
	"sort"
)

// An amount is either a signed machine integer or a read-only *big.Int.
// All large arithmetic writes into a fresh receiver. Values can be shared
// between buckets without making their future updates affect each other.
type amount struct {
	small int64
	large *big.Int
}

func (x amount) zero() bool { return x.small == 0 && x.large == nil }

func (x amount) read(temp *big.Int) *big.Int {
	if x.large != nil {
		return x.large
	}
	return temp.SetInt64(x.small)
}

func compact(x *big.Int) amount {
	if x.IsInt64() {
		return amount{small: x.Int64()}
	}
	return amount{large: x}
}

func plus(x, y amount) amount {
	if x.large == nil && y.large == nil {
		a, b := x.small, y.small
		s := a + b
		if (a^s)&(b^s) >= 0 {
			return amount{small: s}
		}
	}
	if x.zero() {
		return y
	}
	if y.zero() {
		return x
	}
	var a, b big.Int
	return compact(new(big.Int).Add(x.read(&a), y.read(&b)))
}

func minus(x, y amount) amount {
	if x.large == nil && y.large == nil {
		a, b := x.small, y.small
		s := a - b
		if (a^b)&(a^s) >= 0 {
			return amount{small: s}
		}
	}
	if y.zero() {
		return x
	}
	var a, b big.Int
	return compact(new(big.Int).Sub(x.read(&a), y.read(&b)))
}

func times(x, y amount) amount {
	if x.small == 1 {
		return y
	}
	if y.small == 1 {
		return x
	}
	if x.large == nil && y.large == nil {
		a, b := x.small, y.small
		hi, lo := bits.Mul64(uint64(a), uint64(b))
		// Correct the high word for the two signed operands, then require
		// it to equal the sign extension of the low word.
		if a < 0 {
			hi -= uint64(b)
		}
		if b < 0 {
			hi -= uint64(a)
		}
		if hi == uint64(int64(lo)>>63) {
			return amount{small: int64(lo)}
		}
	}
	if x.zero() || y.zero() {
		return amount{}
	}
	var a, b big.Int
	return compact(new(big.Int).Mul(x.read(&a), y.read(&b)))
}

// Each table has a byte for each field exponent. A legal product has
// at most 48 leaves, so exponent addition cannot carry between bytes.
type powers [8]uint32

type monomial struct {
	fields powers
	coeff  amount
}

func distribute(e *Expr) []monomial {
	switch e.Op {
	case "int":
		if e.Value == 0 {
			return nil
		}
		return []monomial{{coeff: amount{small: e.Value}}}
	case "col":
		term := monomial{coeff: amount{small: 1}}
		term.fields[e.Table] = uint32(1) << (8 * e.Field)
		return []monomial{term}
	}
	left := distribute(e.L)
	if e.Op == "*" && len(left) == 0 {
		return nil
	}
	right := distribute(e.R)
	if e.Op == "-" {
		for i := range right {
			right[i].coeff = minus(amount{}, right[i].coeff)
		}
	}
	if e.Op != "*" {
		return append(left, right...)
	}
	terms := make([]monomial, 0, len(left)*len(right))
	for _, a := range left {
		for _, b := range right {
			t := monomial{coeff: times(a.coeff, b.coeff)}
			for i := range t.fields {
				t.fields[i] = a.fields[i] + b.fields[i]
			}
			terms = append(terms, t)
		}
	}
	return terms
}

func collect(terms []monomial) []monomial {
	if len(terms) < 2 {
		return terms
	}
	ids := make(map[powers]int, len(terms))
	unique := terms[:0]
	for _, term := range terms {
		if i, ok := ids[term.fields]; ok {
			unique[i].coeff = plus(unique[i].coeff, term.coeff)
		} else {
			ids[term.fields] = len(unique)
			unique = append(unique, term)
		}
	}
	live := unique[:0]
	for _, term := range unique {
		if !term.coeff.zero() {
			live = append(live, term)
		}
	}
	return live
}

func rowFactor(row *Row, code uint32) amount {
	result := amount{small: 1}
	for code != 0 {
		field := bits.TrailingZeros32(code) / 8
		power := byte(code >> (8 * field))
		code &^= uint32(255) << (8 * field)
		x := amount{small: row[field]}
		if x.zero() {
			return amount{}
		}
		for power > 0 {
			if power&1 != 0 {
				result = times(result, x)
			}
			power >>= 1
			if power != 0 {
				x = times(x, x)
			}
		}
	}
	return result
}

// Coalesce the root only for a single observable field with substantial
// duplication. The sample affects the choice of plan, never the answer.
func rootView(rows []Row, edges []Edge, terms []monomial) ([]Row, []int64) {
	if len(rows) < 64 || len(terms) < 2 {
		return rows, nil
	}
	var used uint32
	for _, term := range terms {
		used |= term.fields[0]
	}
	for _, e := range edges {
		if e.Parent == 0 && e.Op != "*" {
			used |= uint32(1) << (8 * e.Left)
		}
	}
	if used == 0 {
		return rows, nil
	}
	field := bits.TrailingZeros32(used) / 8
	if used&^(uint32(255)<<(8*field)) != 0 {
		return rows, nil
	}
	index := make(map[int64]int)
	for j := 0; j < 32; j++ {
		index[rows[j*len(rows)/32][field]] = 0
	}
	if len(index) > 16 {
		return rows, nil
	}
	var reps []Row
	var counts []int64
	for _, row := range rows {
		key := row[field]
		// Zero includes keys seen only during sampling.
		id := index[key]
		if id == 0 {
			reps = append(reps, row)
			counts = append(counts, 1)
			index[key] = len(reps)
		} else {
			counts[id-1]++
		}
	}
	if 2*len(reps) > len(rows) {
		return rows, nil
	}
	return reps, counts
}

type orderedKeys []int64

func (k orderedKeys) Len() int           { return len(k) }
func (k orderedKeys) Less(i, j int) bool { return k[i] < k[j] }
func (k orderedKeys) Swap(i, j int)      { k[i], k[j] = k[j], k[i] }

type relation uint8

const (
	independent relation = iota
	same
	different
	prefix
	suffix
)

type stage struct {
	rows      []Row
	copies    []int64
	children  []*stage
	mode      relation
	bins      []uint16
	probes    []uint16
	sums      []amount
	ancestors uint16
	zero      bool
}

// Positive bucket IDs start at one. Zero describes a missing equality
// key or the cut immediately before the smallest ordered key.
func (s *stage) prepare(parents []Row, edge Edge) bool {
	ids := make(map[int64]uint16, len(s.rows))
	bins := make([]uint16, len(s.rows))
	probes := make([]uint16, len(parents))
	mode := same
	if edge.Op == "==" || edge.Op == "!=" {
		if edge.Op == "!=" {
			mode = different
		}
		for i, r := range s.rows {
			key := r[edge.Right]
			id := ids[key]
			if id == 0 {
				id = uint16(len(ids) + 1)
				ids[key] = id
			}
			bins[i] = id
		}
		for i, r := range parents {
			probes[i] = ids[r[edge.Left]]
		}
	} else {
		mode = prefix
		if edge.Op == "<" || edge.Op == "<=" {
			mode = suffix
		}
		var keys orderedKeys
		for _, r := range s.rows {
			key := r[edge.Right]
			if ids[key] == 0 {
				ids[key] = 1
				keys = append(keys, key)
			}
		}
		sort.Sort(keys)
		for i, key := range keys {
			ids[key] = uint16(i + 1)
		}
		for i, r := range s.rows {
			bins[i] = ids[r[edge.Right]]
		}
		upper := edge.Op == ">=" || edge.Op == "<"
		for i, r := range parents {
			v := r[edge.Left]
			lo, hi := 0, len(keys)
			for lo < hi {
				mid := (lo + hi) / 2
				if keys[mid] < v || (upper && keys[mid] == v) {
					lo = mid + 1
				} else {
					hi = mid
				}
			}
			probes[i] = uint16(lo)
		}
	}
	first := probes[0]
	for _, id := range probes[1:] {
		if id != first {
			s.mode, s.bins, s.probes = mode, bins, probes
			s.sums = make([]amount, len(ids)+1)
			return true
		}
	}

	// All parents select exactly the same child rows. Keep that subset
	// before planning any descendants and detach it as an independent tree.
	last := uint16(len(ids))
	switch mode {
	case same:
		if first == 0 || last == 1 {
			return first != 0
		}
	case different:
		if first == 0 || last == 1 {
			return first == 0
		}
	case prefix:
		if first == 0 || first == last {
			return first == last
		}
	case suffix:
		if first == 0 || first == last {
			return first == 0
		}
	}
	var subset []Row
	for i, id := range bins {
		keep := (mode == same && id == first) || (mode == different && id != first) ||
			(mode == prefix && id <= first) || (mode == suffix && id > first)
		if keep {
			subset = append(subset, s.rows[i])
		}
	}
	if len(subset) == 0 {
		return false
	}
	if len(subset) < len(s.rows) {
		s.rows = subset
	}
	return true
}

// A leaf of degree at most two sums at most 16384 products bounded
// by 10^12 in magnitude, including all physical copies at the root.
func (s *stage) smallLeaf(code uint32) bool {
	degree := int(byte(code)) + int(byte(code>>8)) + int(byte(code>>16)) + int(byte(code>>24))
	if degree > 2 {
		return false
	}
	first := bits.TrailingZeros32(code) / 8
	second := 0
	if degree == 2 {
		second = bits.TrailingZeros32(code-(uint32(1)<<(8*first))) / 8
	}
	for i := range s.rows {
		v := int64(1)
		if degree != 0 {
			v = s.rows[i][first]
			if degree == 2 {
				v *= s.rows[i][second]
			}
		}
		if s.copies != nil {
			v *= s.copies[i]
		}
		var bin uint16
		if s.mode != independent {
			bin = s.bins[i]
		}
		s.sums[bin].small += v
	}
	return true
}

// Incoming child columns already include every choice below that child.
func (s *stage) combine(code uint32) {
	linear := code != 0 && code&(code-1) == 0 && bits.TrailingZeros32(code)%8 == 0
	field := bits.TrailingZeros32(code) / 8
rows:
	for i := range s.rows {
		weight := amount{small: 1}
		for _, child := range s.children {
			value := child.sums[child.probes[i]]
			if value.zero() {
				continue rows
			}
			weight = times(weight, value)
		}
		if linear {
			weight = times(weight, amount{small: s.rows[i][field]})
		} else if code != 0 {
			weight = times(weight, rowFactor(&s.rows[i], code))
		}
		if s.copies != nil {
			weight = times(weight, amount{small: s.copies[i]})
		}
		var bin uint16
		if s.mode != independent {
			bin = s.bins[i]
		}
		s.sums[bin] = plus(s.sums[bin], weight)
	}
}

// build computes a weighted sum for each outgoing key of a single term.
func (s *stage) build(code uint32) {
	if s.mode == independent && len(s.children) == 0 && s.copies == nil && code == 0 {
		s.sums[0] = amount{small: int64(len(s.rows))}
		s.zero = false
		return
	}
	for i := range s.sums {
		s.sums[i] = amount{}
	}
	if len(s.children) != 0 || !s.smallLeaf(code) {
		s.combine(code)
	}
	s.zero = true
	for _, sum := range s.sums {
		if !sum.zero() {
			s.zero = false
			break
		}
	}
	if s.zero {
		return
	}
	switch s.mode {
	case different:
		var total amount
		for _, part := range s.sums[1:] {
			total = plus(total, part)
		}
		for i, part := range s.sums {
			s.sums[i] = minus(total, part)
		}
	case prefix:
		for i := 2; i < len(s.sums); i++ {
			s.sums[i] = plus(s.sums[i-1], s.sums[i])
		}
	case suffix:
		// Cut j selects strictly higher bucket IDs. Slot zero gets all.
		var running amount
		for i := len(s.sums) - 1; i >= 0; i-- {
			part := s.sums[i]
			s.sums[i] = running
			running = plus(running, part)
		}
	}
}

// Solve sums the expression over every valid physical row selection.
func Solve(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	for _, rows := range tables {
		if len(rows) == 0 {
			return new(big.Int)
		}
	}
	terms := collect(distribute(expr))
	if len(terms) == 0 {
		return new(big.Int)
	}

	var nodes [8]stage
	var dirty uint16
	for i, rows := range tables {
		s := &nodes[i]
		s.ancestors = uint16(1) << i
		dirty |= s.ancestors
		if i == 0 {
			s.rows, s.copies = rootView(rows, edges, terms)
		} else {
			s.rows = rows
			edge := edges[i-1]
			parent := &nodes[edge.Parent]
			if edge.Op != "*" && !s.prepare(parent.rows, edge) {
				return new(big.Int)
			}
			if s.mode != independent {
				parent.children = append(parent.children, s)
				s.ancestors |= parent.ancestors
			}
		}
		if s.mode == independent {
			s.sums = make([]amount, 1)
		}
	}

	// An exponent change invalidates only its own result and its ancestors.
	// Leave skipped stages dirty if a zero factor ends a term early.
	var previous powers
	var total amount
	for _, term := range terms {
		for i := range tables {
			if previous[i] != term.fields[i] {
				dirty |= nodes[i].ancestors
			}
		}
		previous = term.fields
		value := term.coeff
		for i := len(tables) - 1; i >= 0; i-- {
			s := &nodes[i]
			bit := uint16(1) << i
			if dirty&bit != 0 {
				s.build(term.fields[i])
				dirty &^= bit
			}
			if s.zero {
				value = amount{}
				break
			}
			if s.mode == independent {
				value = times(value, s.sums[0])
			}
		}
		total = plus(total, value)
	}
	if total.large != nil {
		return new(big.Int).Set(total.large)
	}
	return big.NewInt(total.small)
}
