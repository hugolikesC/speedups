// Package formula reads four kinds of bounded integer sum without executing code.
package formula

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"math/big"
	"speedups.local/first/region"
	"speedups.local/first/rounded"
)

const capValue int64 = 1_000_000_000_000_000

var errSum = errors.New("expected a supported integer sum and its exact set of parameters")

type Poly struct {
	C       [10]int64
	A, B, D int64
}
type Check struct {
	L, R []string
	Op   string
}
type Parts struct {
	Then, Else []string
	Grid       bool
	Checks     []Check
}

func letter(c byte) bool { return 'a' <= c && c <= 'z' || 'A' <= c && c <= 'Z' }
func digit(c byte) bool  { return '0' <= c && c <= '9' }

func keyword(word string) bool {
	switch word {
	case "False", "None", "True", "as", "assert", "async", "await", "break", "class", "continue",
		"def", "del", "elif", "except", "finally", "from", "global", "import", "is", "lambda",
		"nonlocal", "not", "or", "pass", "raise", "return", "try", "while", "with", "yield":
		return true
	}
	return false
}

func tokenize(s string, p map[string]int64) ([]string, bool) {
	if len(s) == 0 || len(s) > 1024 || len(p) == 0 || len(p) > 64 {
		return nil, false
	}
	used := make(map[string]bool, len(p))
	result := make([]string, 0, 48)
	for i := 0; i < len(s); {
		from := i
		c := s[i]
		i++
		switch {
		case c == ' ':
			continue
		case letter(c):
			for i < len(s) && (letter(s[i]) || digit(s[i]) || s[i] == '_') {
				i++
			}
			word := s[from:i]
			switch word {
			case "x", "y", "sum", "range", "for", "in", "if", "else", "and":
			default:
				value, ok := p[word]
				if !ok || len(word) > 64 || keyword(word) || value < -capValue || value > capValue {
					return nil, false
				}
				used[word] = true
			}
		case digit(c):
			for i < len(s) && digit(s[i]) {
				i++
			}
			if i-from > 16 || (i-from > 1 && c == '0') || (i < len(s) && letter(s[i])) {
				return nil, false
			}
		case c == '+' || c == '-' || c == '(' || c == ')':
		case c == '*' || c == '/':
			if i < len(s) && s[i] == c {
				i++
			} else if c == '/' {
				return nil, false
			}
		case c == '<' || c == '>' || c == '!' || c == '=':
			if i < len(s) && s[i] == '=' {
				i++
			} else if c == '!' || c == '=' {
				return nil, false
			}
		default:
			return nil, false
		}
		if len(result) == 320 {
			return nil, false
		}
		result = append(result, s[from:i])
	}
	return result, len(used) == len(p)
}

func inBudget(coeff [10]int64) bool {
	for _, v := range coeff {
		if v < -1_000_000 || v > 1_000_000 {
			return false
		}
	}
	return true
}

func line(z Poly) region.Line { return region.Line{A: z.A, B: z.B, D: z.D} }

func comparison(c Check, p map[string]int64, grid bool) (Poly, Poly, bool) {
	l, ok := parseArithmetic(c.L, p, grid)
	if !ok {
		return Poly{}, Poly{}, false
	}
	r, ok := parseArithmetic(c.R, p, grid)
	return l, r, ok
}

// After arithmetic validation, a direct rounded comparison has one floor
// at the outermost level, possibly inside redundant parentheses.
func directLine(t []string, z Poly) bool {
	if z.D == 0 || z.C != [10]int64{2: 1} {
		return false
	}
	for t[0] == "(" && t[len(t)-1] == ")" {
		depth := 0
		closed := false
		for i, w := range t {
			if w == "(" {
				depth++
			} else if w == ")" {
				depth--
			}
			if depth == 0 {
				closed = i == len(t)-1
				break
			}
		}
		if !closed {
			break
		}
		t = t[1 : len(t)-1]
	}
	depth := 0
	div, operand := false, false
	for _, w := range t {
		switch w {
		case "(":
			depth++
		case ")":
			depth--
			operand = true
		case "//":
			if depth == 0 {
				div = true
			}
			operand = false
		case "+", "-":
			// A sign after an operand joins two sums. A sign at the
			// beginning or after a product belongs to the numerator.
			if depth == 0 && (operand || div) {
				return false
			}
			operand = false
		case "*", "**":
			if depth == 0 && div {
				return false
			}
			operand = false
		default:
			operand = true
		}
	}
	return div
}

func rectangle(n, h int64, c [10]int64, tests []Check, p map[string]int64) (*big.Int, error) {
	rules := make([]region.Rule, 0, len(tests))
	for _, test := range tests {
		l, r, ok := comparison(test, p, true)
		if !ok {
			return nil, errSum
		}
		for i := 3; i < len(l.C); i++ {
			if l.C[i] != r.C[i] {
				return nil, errSum
			}
		}
		u, v, w := l.C[1]-r.C[1], l.C[2]-r.C[2], r.C[0]-l.C[0]
		switch test.Op {
		case "<":
			w--
		case ">":
			w++
		case "<=", ">=", "==":
		default:
			return nil, errSum
		}
		if test.Op == "<" || test.Op == "<=" || test.Op == "==" {
			rules = append(rules, region.Rule{U: u, V: v, W: big.NewInt(w)})
		}
		if test.Op == ">" || test.Op == ">=" || test.Op == "==" {
			rules = append(rules, region.Rule{U: -u, V: -v, W: big.NewInt(-w)})
		}
		if len(rules) > 48 {
			return nil, errSum
		}
	}
	return region.Grid(n, h, rules, c)
}

// Sum reads an expression plus the exact integer parameters used by its text.
// All intermediate coefficients are bounded, including in an unselected branch.
func Sum(source string, p map[string]int64) (*big.Int, error) {
	t, ok := tokenize(source, p)
	if !ok {
		return nil, errSum
	}
	s, ok := parseSum(t)
	n, hasN := p["n"]
	if !ok || !hasN || n < 0 {
		return nil, errSum
	}
	yes, ok := parseArithmetic(s.Then, p, s.Grid)
	if !ok || !inBudget(yes.C) {
		return nil, errSum
	}
	if s.Grid {
		h, found := p["h"]
		if !found || h < 0 || len(s.Else) > 0 {
			return nil, errSum
		}
		return rectangle(n, h, yes.C, s.Checks, p)
	}
	if len(s.Checks) == 0 {
		if yes.D == 0 {
			yes.D = 1
		}
		return rounded.Calculate(n, yes.A, yes.B, yes.D, yes.C)
	}
	if len(s.Checks) != 1 {
		return nil, errSum
	}
	var no Poly
	if len(s.Else) > 0 {
		no, ok = parseArithmetic(s.Else, p, false)
		if !ok || !inBudget(no.C) {
			return nil, errSum
		}
	}
	check := s.Checks[0]
	l, r, ok := comparison(check, p, false)
	if !ok {
		return nil, errSum
	}
	if l.D != 0 || r.D != 0 {
		if !directLine(check.L, l) || !directLine(check.R, r) ||
			(yes.D != 0 && line(yes) != line(l)) || (no.D != 0 && line(no) != line(l)) {
			return nil, errSum
		}
		return region.Paired(n, line(l), check.Op, line(r), yes.C, no.C)
	}
	if yes.D != 0 || no.D != 0 || l.C[6] != r.C[6] {
		return nil, errSum
	}
	guard := [3]int64{l.C[0] - r.C[0], l.C[1] - r.C[1], l.C[3] - r.C[3]}
	cubic := func(z Poly) [4]int64 { return [4]int64{z.C[0], z.C[1], z.C[3], z.C[6]} }
	return prices(n, guard, check.Op, cubic(yes), cubic(no)), nil
}

// SumJSON accepts a single flat object and rejects duplicate names, nulls,
// fractions and exponents. No parameter is converted through floating point.
func SumJSON(source string, raw []byte) (*big.Int, error) {
	if len(raw) == 0 || len(raw) > 65536 {
		return nil, errSum
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	first, err := d.Token()
	if err != nil || first != json.Delim('{') {
		return nil, errSum
	}
	p := make(map[string]int64)
	for d.More() {
		key, err := d.Token()
		name, ok := key.(string)
		if err != nil || !ok || len(p) >= 64 {
			return nil, errSum
		}
		if _, exists := p[name]; exists {
			return nil, errSum
		}
		tok, err := d.Token()
		num, ok := tok.(json.Number)
		if err != nil || !ok {
			return nil, errSum
		}
		v, err := num.Int64()
		if err != nil {
			return nil, errSum
		}
		p[name] = v
	}
	if last, err := d.Token(); err != nil || last != json.Delim('}') {
		return nil, errSum
	}
	if _, err := d.Token(); err != io.EOF {
		return nil, errSum
	}
	return Sum(source, p)
}
