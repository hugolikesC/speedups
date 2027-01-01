package main

type cursorAM struct {
	t []string
}

func (p *cursorAM) takeAM(s string) bool {
	if len(p.t) == 0 || p.t[0] != s {
		return false
	}
	p.t = p.t[1:]
	return true
}

func (p *cursorAM) clauseAM(index, bound string) bool {
	t := p.t
	if len(t) < 7 || t[0] != "for" || t[1] != index || t[2] != "in" ||
		t[3] != "range" || t[4] != "(" || t[5] != bound || t[6] != ")" {
		return false
	}
	p.t = t[7:]
	return true
}

// partAM reads arithmetic up to a keyword, comparison or illegal operator.
// Return the balanced slice, the net opening count, and the number of
// enclosing pairs still on the slice. An empty slice always signals failure.
func (p *cursorAM) partAM() ([]string, int, int) {
	t := p.t
	i := 0
	for i < len(t) && t[i] == "(" {
		i++
	}
	depth, cover := i, i
scan:
	for ; i < len(t); i++ {
		s := t[i]
		// The lexer guarantees that every other token is arithmetic.
		switch s {
		case ")":
			depth--
			continue
		case "sum", "range", "for", "if", "else", "in", "and", "or", "not",
			"<", "<=", ">", ">=", "==", "!=", "/", "=", "!":
			break scan
		}
		// A close is internal only if another non-close follows it.
		// The lowest such depth counts leading opens still enclosing
		// the whole expression, ignoring the final run of closes.
		cover = min(cover, depth)
		if s == "(" {
			depth++
		}
	}
	p.t = t[i:]

	// Unmatched opens must be a prefix, unmatched closes a suffix.
	if cover < 0 || depth > cover {
		return nil, 0, 0
	}
	start, end := max(depth, 0), i+min(depth, 0)
	return t[start:end:end], depth, cover - start
}

func (p *cursorAM) conditionAM(grid bool) ([]Check, bool) {
	var checks []Check
	outer := 0
	for {
		left, opens, _ := p.partAM()
		if len(left) == 0 || opens < 0 || len(p.t) == 0 {
			return nil, false
		}
		op := p.t[0]
		switch op {
		case "<", "<=", ">", ">=", "==":
		case "!=":
			if grid {
				return nil, false
			}
		default:
			return nil, false
		}
		p.t = p.t[1:]
		right, balance, _ := p.partAM()
		if len(right) == 0 || balance > 0 {
			return nil, false
		}

		// All conjunctions must be at the same depth. Only the first
		// comparison may open and only the last may close outer pairs.
		depth := outer + opens + balance
		check := Check{L: left, Op: op, R: right}
		if !p.takeAM("and") {
			if depth != 0 {
				return nil, false
			}
			if checks == nil {
				return []Check{check}, true
			}
			return append(checks, check), true
		}
		if !grid || depth < 0 || (checks != nil && depth != outer) {
			return nil, false
		}
		if checks == nil {
			checks = make([]Check, 0, 3)
		}
		checks = append(checks, check)
		outer = depth
	}
}

// splitAM consumes the skeleton in source order and leaves the arithmetic
// tokens for the next stage. The only result storage needed is for checks.
func splitAM(t []string) (Parts, bool) {
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	p := cursorAM{t: t[2 : len(t)-1]}
	then, opens, trim := p.partAM()
	if len(then) == 0 || opens < 0 {
		return Parts{}, false
	}

	var out Parts
	if p.takeAM("if") {
		// Only unmatched opens span both arms. Leave paired parentheses
		// on each arm intact, even when they enclose the entire arm.
		checks, ok := p.conditionAM(false)
		if !ok || !p.takeAM("else") {
			return Parts{}, false
		}
		other, balance, _ := p.partAM()
		if len(other) == 0 || opens+balance != 0 {
			return Parts{}, false
		}
		out.Then, out.Else, out.Checks = then, other, checks
	} else {
		if opens != 0 || 2*trim >= len(then) {
			return Parts{}, false
		}
		end := len(then) - trim
		out.Then = then[trim:end:end]
	}

	if !p.clauseAM("x", "n") {
		return Parts{}, false
	}
	if len(p.t) == 0 {
		return out, true
	}
	if len(out.Else) != 0 {
		return Parts{}, false
	}
	out.Grid = p.clauseAM("y", "h")
	if p.takeAM("if") {
		checks, ok := p.conditionAM(out.Grid)
		if !ok {
			return Parts{}, false
		}
		out.Checks = checks
	}
	if len(p.t) != 0 {
		return Parts{}, false
	}
	return out, true
}
