package curve

import (
	"bytes"
	"math"
	"math/big"
)

// The simple reader accepts only the unescaped tokens of the expression
// grammar. Anything else returns to the original decoder and validator.
type reader struct {
	data   []byte
	pos    int
	nodes  []node
	values []big.Int
	job    problem
}

func decodeSimple(data []byte) (problem, *node, bool) {
	// One array for the request and one for each binary or conditional
	// node. A binary tree with k internal nodes has k+1 leaves. Each
	// conditional stores at most three further integers.
	count := bytes.Count(data, []byte{'['})
	if count < 1 || count > 48 {
		return problem{}, nil, false
	}
	r := reader{data: data, nodes: make([]node, 2*count-1), values: make([]big.Int, 4*count-3)}
	if !r.take('[') {
		return problem{}, nil, false
	}
	var n big.Int
	if !r.integer(&n, maxLength) || n.Sign() < 0 || !r.take(',') {
		return problem{}, nil, false
	}
	r.job.length = n.Int64()
	r.job.cuts = make([]int64, 1, 2*count+1)
	r.job.cuts[0] = r.job.length
	v := r.expr(1)
	if v == nil || !r.take(']') || r.skip() != len(data) || r.job.count != len(r.nodes) {
		return problem{}, nil, false
	}
	return r.job, v, true
}

func (r *reader) skip() int {
	for r.pos < len(r.data) {
		switch r.data[r.pos] {
		case ' ', '\n', '\t', '\r':
			r.pos++
		default:
			return r.pos
		}
	}
	return r.pos
}

func (r *reader) take(c byte) bool {
	if r.skip() == len(r.data) || r.data[r.pos] != c {
		return false
	}
	r.pos++
	return true
}

func (r *reader) symbol() string {
	if !r.take('"') {
		return ""
	}
	first := r.pos
	for i := first; i < len(r.data) && i <= first+2; i++ {
		if r.data[i] == '"' {
			r.pos = i + 1
			return string(r.data[first:i])
		}
	}
	return ""
}

func (r *reader) integer(dst *big.Int, limit int64) bool {
	start := r.skip()
	if start == len(r.data) {
		return false
	}
	neg := r.data[start] == '-'
	if neg {
		r.pos++
	}
	first := r.pos
	var v int64
	for r.pos < len(r.data) {
		digit := r.data[r.pos] - '0'
		if digit > 9 {
			break
		}
		if r.pos-first >= 31 {
			return false
		}
		if r.pos-first < 18 {
			v = v*10 + int64(digit)
		}
		r.pos++
	}
	length := r.pos - first
	if length == 0 || (length > 1 && r.data[first] == '0') {
		return false
	}
	if length > 18 {
		if limit != 0 {
			return false
		}
		_, ok := dst.SetString(string(r.data[start:r.pos]), 10)
		return ok && dst.CmpAbs(maxCoefficient) <= 0
	}
	if limit != 0 && v > limit {
		return false
	}
	if neg {
		v = -v
	}
	dst.SetInt64(v)
	return true
}

func (r *reader) constant(limit int64) *big.Int {
	if len(r.values) == 0 {
		return nil
	}
	v := &r.values[0]
	r.values = r.values[1:]
	if !r.integer(v, limit) {
		return nil
	}
	return v
}

func (r *reader) expr(depth int) *node {
	if depth > 24 || r.job.count >= len(r.nodes) || r.skip() == len(r.data) {
		return nil
	}
	v := &r.nodes[r.job.count]
	r.job.count++
	switch r.data[r.pos] {
	case '"':
		if r.symbol() != "x" {
			return nil
		}
		v.op, v.deg = "x", 1
		return v
	case '[':
		r.pos++
	default:
		v.op = "int"
		v.c = r.constant(1000000)
		if v.c == nil {
			return nil
		}
		return v
	}
	v.op = r.symbol()
	switch v.op {
	case "+", "-", "*":
	case "if":
		if !r.take(',') {
			return nil
		}
		v.test = r.symbol()
		switch v.test {
		case "<", "<=", "==", "!=", ">=", ">":
		default:
			return nil
		}
		if !r.take(',') {
			return nil
		}
		v.a = r.constant(0)
		if v.a == nil || !r.take(',') {
			return nil
		}
		v.b = r.constant(0)
		if v.b == nil || !r.take(',') {
			return nil
		}
		v.c = r.constant(0)
		if v.c == nil {
			return nil
		}
		r.job.changes(v)
	default:
		return nil
	}
	if !r.take(',') {
		return nil
	}
	v.left = r.expr(depth + 1)
	if v.left == nil || !r.take(',') {
		return nil
	}
	v.right = r.expr(depth + 1)
	if v.right == nil || !r.take(']') {
		return nil
	}
	v.deg = max(v.left.deg, v.right.deg)
	if v.op == "*" {
		v.deg = v.left.deg + v.right.deg
	}
	if v.deg > 8 {
		return nil
	}
	return v
}

func (p *problem) inside(x int64) {
	if x > 0 && x < p.length {
		p.cuts = append(p.cuts, x)
	}
}

func floorPos(a, b int64) int64 {
	q := a / b
	if a%b < 0 {
		q--
	}
	return q
}

func (p *problem) changes(v *node) {
	// When these bounds hold, b*b < 2^60 and even after adding one
	// to c, |4*a*c| <= 2^62. The discriminant fits a signed word.
	if v.a.BitLen()+v.c.BitLen() > 59 || v.b.BitLen() > 30 ||
		v.test == "==" || v.test == "!=" {
		p.boundaries(v.a, v.b, v.c)
		return
	}
	a, b, c := v.a.Int64(), v.b.Int64(), v.c.Int64()
	// An inequality and its complement have the same cut positions.
	// For integers the strict negative set is the nonpositive set of
	// the polynomial plus one. Reversing the sign exchanges the sets.
	strict := v.test == "<" || v.test == ">="
	if a < 0 || (a == 0 && b < 0) {
		a, b, c = -a, -b, -c
		strict = !strict
	}
	if strict {
		c++
	}
	if a == 0 {
		if b > 0 {
			p.inside(floorPos(-c, b) + 1)
		}
		return
	}
	disc := b*b - 4*a*c
	if disc < 0 {
		return
	}
	// This is only an initial estimate. Exact products on both sides
	// settle a rounding tie, including immediately below a square.
	r := int64(math.Sqrt(float64(disc)))
	for r*r > disc {
		r--
	}
	for (r+1)*(r+1) <= disc {
		r++
	}
	p.inside(-floorPos(r+b, 2*a))
	p.inside(floorPos(r-b, 2*a) + 1)
}
