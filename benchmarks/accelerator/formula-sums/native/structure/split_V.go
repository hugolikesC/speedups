package main

// Keywords cannot be arithmetic names, even inside parentheses. Splitting
// at their first occurrence is safe because each piece must balance alone.
func findV(t []string, keyword string) int {
	for i, s := range t {
		if s == keyword {
			return i
		}
	}
	return len(t)
}

func loopV(t []string, name, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == name && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

// Peel only parentheses that surround the entire expression. Start with
// the most possible pairs at the two ends. The minimum depth in between
// tells how many actually span the middle, even for ( ( x ) + ( y ) ).
func peelV(t []string) []string {
	n, pairs := len(t), 0
	for pairs < n/2 && t[pairs] == "(" && t[n-1-pairs] == ")" {
		pairs++
	}
	if pairs == 0 {
		return t
	}
	depth, outer := pairs, pairs
	for _, s := range t[pairs : n-pairs] {
		switch s {
		case "(":
			depth++
		case ")":
			depth--
			if depth < 0 {
				return nil
			}
			outer = min(outer, depth)
		}
	}
	if depth != pairs {
		return nil
	}
	return t[outer : n-outer]
}

// Return the length of the arithmetic prefix, or -1 if it is empty
// or unbalanced. The lexer already limits the token alphabet.
// Operator placement and the contents of numeric tokens belong downstream.
func endV(t []string) int {
	i, depth := 0, 0
scan:
	for ; i < len(t); i++ {
		switch t[i] {
		case "(":
			depth++
		case ")":
			if depth == 0 {
				return -1
			}
			depth--
		case "sum", "range", "for", "if", "else", "in", "and", "or", "not",
			"<", "<=", ">", ">=", "==", "!=", "/", "=", "!":
			break scan
		}
	}
	if i == 0 || depth != 0 {
		return -1
	}
	return i
}

// The comparison itself is unwrapped. Keep parentheses on both operands.
func comparisonV(t []string, grid bool) (Check, bool) {
	j := endV(t)
	if j < 0 || j == len(t) {
		return Check{}, false
	}
	switch t[j] {
	case "<", "<=", ">", ">=", "==":
	case "!=":
		if grid {
			return Check{}, false
		}
	default:
		return Check{}, false
	}
	r := t[j+1:]
	if endV(r) != len(r) {
		return Check{}, false
	}
	return Check{L: t[:j], Op: t[j], R: r}, true
}

func checksV(t []string, grid bool) ([]Check, bool) {
	t = peelV(t)
	count := 1
	if grid {
		for _, s := range t {
			if s == "and" {
				count++
			}
		}
	}
	if count == 1 {
		c, ok := comparisonV(t, grid)
		if !ok {
			return nil, false
		}
		return []Check{c}, true
	}

	// Only a grid can get here. Count first to allocate just the output.
	// Each comparison needs two sides and an operator, plus separators.
	if 4*count-1 > len(t) {
		return nil, false
	}
	result := make([]Check, count)
	for i := range result {
		part := t
		if i+1 < count {
			j := findV(t, "and")
			part, t = t[:j], t[j+1:]
		}
		// Splitting a nested group at its first "and" leaves an
		// unmatched parenthesis, which the arithmetic check rejects.
		c, ok := comparisonV(peelV(part), true)
		if !ok {
			return nil, false
		}
		result[i] = c
	}
	return result, true
}

func splitV(t []string) (Parts, bool) {
	// Only a sum can start here, so the complete inner parse certifies
	// matching outer pairs without rescanning the body.
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	body := t[2 : len(t)-1]
	k := findV(body, "for")
	tail := body[k:]
	if !loopV(tail, "x", "n") {
		return Parts{}, false
	}
	tail = tail[7:]
	pay := peelV(body[:k])
	j := endV(pay)
	if j < 0 {
		return Parts{}, false
	}
	p := Parts{Then: pay[:j]}
	var condition []string
	if j < len(pay) {
		if pay[j] != "if" || len(tail) != 0 {
			return Parts{}, false
		}
		rest := pay[j+1:]
		at := findV(rest, "else")
		if at == len(rest) {
			return Parts{}, false
		}
		condition, p.Else = rest[:at], rest[at+1:]
		if endV(p.Else) != len(p.Else) {
			return Parts{}, false
		}
	} else {
		if len(tail) > 0 && tail[0] == "for" {
			if !loopV(tail, "y", "h") {
				return Parts{}, false
			}
			p.Grid = true
			tail = tail[7:]
		}
		if len(tail) == 0 {
			return p, true
		}
		if tail[0] != "if" {
			return Parts{}, false
		}
		condition = tail[1:]
	}
	checks, ok := checksV(condition, p.Grid)
	if !ok {
		return Parts{}, false
	}
	p.Checks = checks
	return p, true
}
