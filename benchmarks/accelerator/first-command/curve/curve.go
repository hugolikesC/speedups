// Package curve computes exact sums over piecewise integer polynomials.
// Its general decoder and wide-coefficient fallback follow Curve 1.0.0.
package curve

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"math/big"
	"sort"
)

// MaxBytes is the largest input accepted by Sum.
const MaxBytes = 65536
const maxLength = 1000000000000000

var one = big.NewInt(1)
var maxCoefficient = new(big.Int).Exp(big.NewInt(10), big.NewInt(30), nil)

type node struct {
	op          string
	test        string
	deg         int
	left, right *node
	a, b, c     *big.Int
}

type problem struct {
	length int64
	count  int
	cuts   []int64
}

func number(raw any, limit *big.Int) (*big.Int, bool) {
	v, ok := raw.(json.Number)
	if !ok || len(v) > 32 {
		return nil, false
	}
	n, ok := new(big.Int).SetString(string(v), 10)
	return n, ok && n.CmpAbs(limit) <= 0
}

func (p *problem) cut(x *big.Int) {
	if x.IsInt64() {
		v := x.Int64()
		if v > 0 && v < p.length {
			p.cuts = append(p.cuts, v)
		}
	}
}

// Locate the changes of sign by finding both P<=0 and P<0.
// Flipping all signs preserves their union, even for equality.
func (p *problem) boundaries(a, b, c *big.Int) {
	if a.Sign() < 0 || (a.Sign() == 0 && b.Sign() < 0) {
		a, b, c = new(big.Int).Neg(a), new(big.Int).Neg(b), new(big.Int).Neg(c)
	}
	if a.Sign() == 0 && b.Sign() == 0 {
		return
	}
	for k := int64(0); k < 2; k++ {
		shifted := new(big.Int).Add(c, big.NewInt(k))
		if a.Sign() == 0 {
			hi := new(big.Int).Neg(shifted)
			hi.Div(hi, b)
			p.cut(hi.Add(hi, one))
			continue
		}
		// (2*a*x+b)^2 <= b^2 - 4*a*(c+k).
		ac := new(big.Int).Mul(a, shifted)
		d := new(big.Int).Mul(b, b)
		d.Sub(d, ac.Lsh(ac, 2))
		if d.Sign() < 0 {
			continue
		}
		r := d.Sqrt(d)
		twice := new(big.Int).Lsh(a, 1)
		first := new(big.Int).Add(r, b)
		first.Div(first, twice)
		p.cut(first.Neg(first))
		hi := new(big.Int).Sub(r, b)
		hi.Div(hi, twice)
		p.cut(hi.Add(hi, one))
	}
}

func (p *problem) parse(raw any, depth int) (*node, error) {
	p.count++
	if depth > 24 || p.count > 95 {
		return nil, errors.New("tree exceeds depth 24 or 95 nodes")
	}
	if x, ok := number(raw, big.NewInt(1000000)); ok {
		return &node{op: "int", c: x}, nil
	}
	if label, ok := raw.(string); ok && label == "x" {
		return &node{op: "x", deg: 1}, nil
	}
	list, ok := raw.([]any)
	if !ok || len(list) == 0 {
		return nil, errors.New("expected a bounded integer, x or an expression")
	}
	op, _ := list[0].(string)
	v := &node{op: op}
	switch op {
	case "if":
		if len(list) != 7 {
			return nil, errors.New("expected six conditional operands")
		}
		v.test, _ = list[1].(string)
		switch v.test {
		case "<", "<=", "==", "!=", ">=", ">":
		default:
			return nil, errors.New("unknown comparison")
		}
		for i, field := range []**big.Int{&v.a, &v.b, &v.c} {
			value, valid := number(list[i+2], maxCoefficient)
			if !valid {
				return nil, errors.New("invalid coefficient")
			}
			*field = value
		}
		p.boundaries(v.a, v.b, v.c)
	case "+", "-", "*":
		if len(list) != 3 {
			return nil, errors.New("expected two operands")
		}
	default:
		return nil, errors.New("unknown operation")
	}
	var err error
	v.left, err = p.parse(list[len(list)-2], depth+1)
	if err != nil {
		return nil, err
	}
	v.right, err = p.parse(list[len(list)-1], depth+1)
	if err != nil {
		return nil, err
	}
	v.deg = max(v.left.deg, v.right.deg)
	if op == "*" {
		v.deg = v.left.deg + v.right.deg
	}
	if v.deg > 8 {
		return nil, errors.New("degree exceeds eight")
	}
	return v, nil
}

func (v *node) value(x *big.Int) *big.Int {
	switch v.op {
	case "int":
		return v.c
	case "x":
		return x
	case "if":
		t := new(big.Int).Mul(v.a, x)
		t.Add(t, v.b).Mul(t, x).Add(t, v.c)
		s := t.Sign()
		pass := false
		switch v.test {
		case "<":
			pass = s < 0
		case "<=":
			pass = s <= 0
		case "==":
			pass = s == 0
		case "!=":
			pass = s != 0
		case ">=":
			pass = s >= 0
		case ">":
			pass = s > 0
		}
		if pass {
			return v.left.value(x)
		}
		return v.right.value(x)
	}
	a, b := v.left.value(x), v.right.value(x)
	switch v.op {
	case "+":
		return new(big.Int).Add(a, b)
	case "-":
		return new(big.Int).Sub(a, b)
	default:
		return new(big.Int).Mul(a, b)
	}
}

func (p *problem) sum(tree *node) *big.Int {
	sort.Slice(p.cuts, func(i, j int) bool { return p.cuts[i] < p.cuts[j] })
	total := new(big.Int)
	lo := int64(0)
	for _, hi := range p.cuts {
		if hi == lo {
			continue
		}
		width := hi - lo
		m := int(min(width, int64(tree.deg+1)))
		var row [9]big.Int
		for i := 0; i < m; i++ {
			row[i].Set(tree.value(big.NewInt(lo + int64(i))))
		}
		// The sum of binomial(j,k) for 0<=j<width is binomial(width,k+1).
		for k := 0; k < m; k++ {
			w := new(big.Int).Binomial(width, int64(k+1))
			total.Add(total, w.Mul(w, &row[0]))
			for i := 0; i+1 < m-k; i++ {
				row[i].Sub(&row[i+1], &row[i])
			}
		}
		lo = hi
	}
	return total
}

// The general JSON decoder also handles escapes such as "\u0078".
func decodeGeneral(buf []byte) (problem, *node, error) {
	dec := json.NewDecoder(bytes.NewReader(buf))
	dec.UseNumber()
	var pair []any
	if dec.Decode(&pair) != nil || len(pair) != 2 || dec.Decode(new(any)) != io.EOF {
		return problem{}, nil, errors.New("expected one JSON pair")
	}
	n, ok := number(pair[0], big.NewInt(maxLength))
	if !ok || n.Sign() < 0 {
		return problem{}, nil, errors.New("length outside supported range")
	}
	p := problem{length: n.Int64(), cuts: []int64{n.Int64()}}
	tree, err := p.parse(pair[1], 1)
	if err != nil {
		return problem{}, nil, err
	}
	return p, tree, nil
}

// Sum accepts one JSON pair [length, expression]. It validates the entire
// formula, returns an independently owned exact result and retains no input.
func Sum(buf []byte) (*big.Int, error) {
	if len(buf) == 0 || len(buf) > MaxBytes {
		return nil, errors.New("expected 1 through 65536 bytes")
	}
	p, tree, ok := decodeSimple(buf)
	if !ok {
		var err error
		p, tree, err = decodeGeneral(buf)
		if err != nil {
			return nil, err
		}
	}
	return integrate(&p, tree), nil
}
