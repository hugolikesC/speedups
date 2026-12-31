package schema

import (
	"errors"
	"strconv"
)

var syntax = errors.New("unsupported range sum")

func lex(s string) ([]string, error) {
	if len(s) == 0 || len(s) > 1024 {
		return nil, syntax
	}
	var tokens []string
	for i := 0; i < len(s); {
		j := i
		i++
		switch c := s[j]; {
		case c == ' ':
			continue
		case alpha(c):
			for i < len(s) && (alpha(s[i]) || digit(s[i]) || s[i] == '_') {
				i++
			}
		case digit(c):
			for i < len(s) && digit(s[i]) {
				i++
			}
			if c == '0' && i > j+1 || i < len(s) && alpha(s[i]) {
				return nil, syntax
			}
		case c == '(' || c == ')' || c == '+' || c == '-' || c == '*':
		default:
			return nil, syntax
		}
		tokens = append(tokens, s[j:i])
	}
	return tokens, nil
}

type reader struct {
	tokens []string
	next   int
	vars   map[string]int
	params map[string]int64
	used   map[string]bool
	limit  int
	nodes  int
	bound  bool
}

func (p *reader) peek() string {
	if p.next >= len(p.tokens) {
		return ""
	}
	return p.tokens[p.next]
}
func (p *reader) take(s string) bool {
	if p.peek() != s {
		return false
	}
	p.next++
	return true
}
func (p *reader) atom(level int) (*Expr, error) {
	if level > 64 {
		return nil, syntax
	}
	if p.take("(") {
		x, e := p.formula(level+1, 1)
		if e != nil || !p.take(")") {
			return nil, syntax
		}
		return x, nil
	}
	negative := !p.bound && p.take("-")
	t := p.peek()
	if t == "" {
		return nil, syntax
	}
	p.next++
	p.nodes++
	var x int64
	if digit(t[0]) {
		v, e := strconv.ParseInt(t, 10, 64)
		if e != nil {
			return nil, syntax
		}
		x = v
		if negative {
			x = -v
		}
	} else if negative {
		return nil, syntax
	} else if pos, found := p.vars[t]; found {
		if pos >= p.limit {
			return nil, syntax
		}
		return &Expr{Op: "var", Index: pos}, nil
	} else {
		v, ok := p.params[t]
		if !ok {
			return nil, syntax
		}
		p.used[t] = true
		x = v
	}
	if p.bound {
		if x < 0 || x > maxStop {
			return nil, syntax
		}
	} else if x < -1000000 || x > 1000000 {
		return nil, syntax
	}
	return &Expr{Op: "int", Value: x}, nil
}
func (p *reader) formula(level, priority int) (*Expr, error) {
	left, e := p.atom(level)
	if e != nil {
		return nil, e
	}
	for {
		op := p.peek()
		rank := 0
		if op == "*" {
			rank = 2
		} else if op == "+" || op == "-" && !p.bound {
			rank = 1
		}
		if rank < priority {
			break
		}
		p.next++
		right, e := p.formula(level+1, rank+1)
		if e != nil {
			return nil, e
		}
		p.nodes++
		left = &Expr{Op: op, L: left, R: right}
	}
	return left, nil
}
func degree(x *Expr, depth int) (int, error) {
	if depth > 24 {
		return 0, syntax
	}
	switch x.Op {
	case "int":
		return 0, nil
	case "var":
		return 1, nil
	}
	a, e := degree(x.L, depth+1)
	if e != nil {
		return 0, e
	}
	b, e := degree(x.R, depth+1)
	if e != nil {
		return 0, e
	}
	if x.Op == "*" {
		return a + b, nil
	}
	return max(a, b), nil
}

// All intermediate offsets and index coefficients are checked before
// accumulating them into the surrounding stop. Multipliers are at most eight.
func affine(x *Expr, depth int, row []int64) error {
	if depth > 24 {
		return syntax
	}
	switch x.Op {
	case "int":
		row[0] += x.Value
	case "var":
		row[1+x.Index]++
	case "+":
		if e := affine(x.L, depth+1, row); e != nil {
			return e
		}
		return affine(x.R, depth+1, row)
	case "*":
		if x.L.Op != "int" || x.L.Value > 8 {
			return syntax
		}
		tmp := make([]int64, len(row))
		if e := affine(x.R, depth+1, tmp); e != nil {
			return e
		}
		for i, y := range tmp {
			row[i] += x.L.Value * y
		}
	default:
		return syntax
	}
	if row[0] > maxStop {
		return syntax
	}
	for _, v := range row[1:] {
		if v > 8 {
			return syntax
		}
	}
	return nil
}

// Parse restricts the domain before the arithmetic engine sees a job.
func Parse(s string, params map[string]int64) ([][]int64, *Expr, error) {
	tokens, e := lex(s)
	if e != nil {
		return nil, nil, e
	}
	p := reader{tokens: tokens, params: params, vars: map[string]int{}, used: map[string]bool{}}
	if len(params) > 64 {
		return nil, nil, syntax
	}
	for k, v := range params {
		if !name(k) || len(k) > 1024 || v < -1000000 || v > maxStop {
			return nil, nil, syntax
		}
	}
	var order []string
	for i, t := range tokens {
		if t != "for" {
			continue
		}
		if i+1 == len(tokens) || len(order) == 5 {
			return nil, nil, syntax
		}
		key := tokens[i+1]
		if !name(key) {
			return nil, nil, syntax
		}
		if _, found := params[key]; found {
			return nil, nil, syntax
		}
		if _, found := p.vars[key]; found {
			return nil, nil, syntax
		}
		p.vars[key] = len(order)
		order = append(order, key)
	}
	if len(order) == 0 || !p.take("sum") || !p.take("(") {
		return nil, nil, syntax
	}
	p.limit = len(order)
	total, e := p.formula(0, 1)
	if e != nil || p.nodes > 63 {
		return nil, nil, syntax
	}
	d, e := degree(total, 1)
	if e != nil || d+len(order) > 10 {
		return nil, nil, syntax
	}
	p.bound = true
	var bounds [][]int64
	for pos, key := range order {
		if !p.take("for") || !p.take(key) || !p.take("in") || !p.take("range") || !p.take("(") {
			return nil, nil, syntax
		}
		p.limit = pos
		x, e := p.formula(0, 1)
		if e != nil || !p.take(")") {
			return nil, nil, syntax
		}
		row := make([]int64, pos+1)
		if affine(x, 1, row) != nil {
			return nil, nil, syntax
		}
		bounds = append(bounds, row)
	}
	if !p.take(")") || p.peek() != "" || len(p.used) != len(params) {
		return nil, nil, syntax
	}
	return bounds, total, nil
}
