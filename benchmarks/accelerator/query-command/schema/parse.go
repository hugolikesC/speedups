package schema

import (
	"fmt"
	"strconv"
	"strings"
)

func alpha(b byte) bool { return 'a' <= b && b <= 'z' || 'A' <= b && b <= 'Z' }
func digit(b byte) bool { return '0' <= b && b <= '9' }

func identifier(s string) bool {
	if len(s) == 0 || !alpha(s[0]) {
		return false
	}
	switch s {
	case "sum", "False", "None", "True", "and", "as", "assert", "async", "await", "break", "class",
		"continue", "def", "del", "elif", "else", "except", "finally", "for", "from", "global", "if", "import",
		"in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise", "return", "try", "while", "with", "yield":
		return false
	}
	return true // the lexer already checked all subsequent bytes
}

func lex(src string) ([]string, error) {
	if len(src) == 0 || len(src) > 1024 {
		return nil, fmt.Errorf("expected 1 to 1024 ASCII bytes")
	}
	out := make([]string, 0, 48)
	for i := 0; i < len(src); {
		b := src[i]
		start := i
		i++
		switch {
		case b == ' ':
			continue
		case alpha(b):
			for i < len(src) && (alpha(src[i]) || digit(src[i]) || src[i] == '_') {
				i++
			}
		case digit(b):
			for i < len(src) && digit(src[i]) {
				i++
			}
			if b == '0' && i > start+1 || i < len(src) && alpha(src[i]) {
				return nil, fmt.Errorf("invalid literal at byte %d", start)
			}
		case b == '!' || b == '=' || b == '<' || b == '>':
			if i < len(src) && src[i] == '=' {
				i++
			} else if b == '!' || b == '=' {
				return nil, fmt.Errorf("invalid comparison at byte %d", start)
			}
		case strings.IndexByte("()[]+-*", b) >= 0:
		default:
			return nil, fmt.Errorf("unsupported character at byte %d", start)
		}
		out = append(out, src[start:i])
	}
	return out, nil
}

type parser struct {
	tokens []string
	rows   map[string]int
	pos    int
	nodes  int
}

func (p *parser) peek() string {
	if p.pos >= len(p.tokens) {
		return ""
	}
	return p.tokens[p.pos]
}
func (p *parser) eat(token string) bool {
	if p.peek() != token {
		return false
	}
	p.pos++
	return true
}
func (p *parser) get() string {
	x := p.peek()
	if x != "" {
		p.pos++
	}
	return x
}

func (p *parser) field() (int, int, error) {
	row, ok := p.rows[p.get()]
	if !ok || !p.eat("[") {
		return 0, 0, fmt.Errorf("expected field of a declared row")
	}
	k := p.get()
	if len(k) != 1 || k[0] < '0' || k[0] > '3' || !p.eat("]") {
		return 0, 0, fmt.Errorf("expected a field number from 0 to 3")
	}
	return row, int(k[0] - '0'), nil
}

func reverse(op string) string {
	switch op {
	case "==", "!=":
		return op
	case "<":
		return ">"
	case ">":
		return "<"
	case "<=":
		return ">="
	case ">=":
		return "<="
	}
	return ""
}

func (p *parser) comparison(i int) (Edge, error) {
	a, x, err := p.field()
	if err != nil {
		return Edge{}, err
	}
	op := p.get()
	flip := reverse(op)
	if flip == "" {
		return Edge{}, fmt.Errorf("expected a comparison operator")
	}
	b, y, err := p.field()
	if err != nil {
		return Edge{}, err
	}
	if a == i {
		a, b, x, y, op = b, a, y, x, flip
	}
	if b != i || a >= i {
		return Edge{}, fmt.Errorf("a condition must join the new row to an earlier one")
	}
	return Edge{a, x, op, y}, nil
}

// Track the actual tree size and distributed term count, including repeated terms.
type term struct {
	expr   *Expr
	height int
	count  int
}

func (p *parser) atom(level int) (term, error) {
	if level > 64 {
		return term{}, fmt.Errorf("too much nesting")
	}
	if p.eat("(") {
		t, err := p.arith(1, level+1)
		if err != nil {
			return term{}, err
		}
		if !p.eat(")") {
			return term{}, fmt.Errorf("expected closing parenthesis")
		}
		return t, nil
	}
	p.nodes++
	if p.nodes > 95 {
		return term{}, fmt.Errorf("formula exceeds 95 nodes")
	}
	negative := p.eat("-")
	tok := p.peek()
	if len(tok) > 0 && digit(tok[0]) {
		v, err := strconv.ParseInt(p.get(), 10, 64)
		if err != nil || v > 1000000 {
			return term{}, fmt.Errorf("integer literal out of range")
		}
		if negative {
			v = -v
		}
		return term{&Expr{Op: "int", Value: v}, 1, 1}, nil
	}
	if negative {
		return term{}, fmt.Errorf("only integer literals can have a unary minus")
	}
	i, k, err := p.field()
	if err != nil {
		return term{}, err
	}
	return term{&Expr{Op: "col", Table: i, Field: k}, 1, 1}, nil
}

func (p *parser) arith(minPrec, level int) (term, error) {
	left, err := p.atom(level)
	if err != nil {
		return term{}, err
	}
	for {
		op := p.peek()
		prec := 0
		switch op {
		case "+", "-":
			prec = 1
		case "*":
			prec = 2
		}
		if prec < minPrec {
			return left, nil
		}
		p.pos++
		right, err := p.arith(prec+1, level+1)
		if err != nil {
			return term{}, err
		}
		count := left.count + right.count
		if op == "*" {
			count = left.count * right.count
		}
		height := 1 + max(left.height, right.height)
		p.nodes++
		if height > 32 || p.nodes > 95 || count > 64 {
			return term{}, fmt.Errorf("formula exceeds depth, node or term budget")
		}
		left = term{&Expr{Op: op, L: left.expr, R: right.expr}, height, count}
	}
}

// Parse reads a restricted comprehension as data. It never executes source.
func Parse(src string) (Query, error) {
	tokens, err := lex(src)
	if err != nil {
		return Query{}, err
	}
	if len(tokens) < 8 || tokens[0] != "sum" || tokens[1] != "(" || tokens[len(tokens)-1] != ")" {
		return Query{}, fmt.Errorf("expected sum of a generator")
	}
	cut := 2
	for cut < len(tokens)-1 && tokens[cut] != "for" {
		cut++
	}
	if cut == len(tokens)-1 {
		return Query{}, fmt.Errorf("expected a for clause")
	}
	// Read the declarations before resolving variables in the leading formula.
	p := parser{tokens: tokens[cut : len(tokens)-1], rows: make(map[string]int)}
	used := make(map[string]bool)
	var query Query
	for p.eat("for") {
		i := len(query.Names)
		if i >= 8 {
			return Query{}, fmt.Errorf("expected at most eight tables")
		}
		row := p.get()
		if !identifier(row) || !p.eat("in") {
			return Query{}, fmt.Errorf("expected a simple loop name and in")
		}
		name := p.get()
		if !identifier(name) || used[row] || used[name] || name == row {
			return Query{}, fmt.Errorf("table and row names must be distinct identifiers")
		}
		used[name], used[row] = true, true
		p.rows[row] = i
		query.Names = append(query.Names, name)
		if i == 0 {
			continue
		}
		edge := Edge{Op: "*"}
		if p.eat("if") {
			edge, err = p.comparison(i)
			if err != nil {
				return Query{}, err
			}
		}
		query.Edges = append(query.Edges, edge)
	}
	if p.peek() != "" {
		return Query{}, fmt.Errorf("unexpected token in generator")
	}
	p.tokens, p.pos = tokens[2:cut], 0
	result, err := p.arith(1, 0)
	if err != nil {
		return Query{}, err
	}
	if p.peek() != "" {
		return Query{}, fmt.Errorf("unexpected token in formula")
	}
	query.Formula = result.expr
	return query, nil
}
