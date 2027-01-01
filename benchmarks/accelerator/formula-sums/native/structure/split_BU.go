package main

// A split at a keyword inside parentheses would leave unbalanced pieces.
// Since every arithmetic slice must balance on its own, we can find the
// separator first and reject such a split while validating the pieces.
func findBU(t []string, keyword string) int {
	for i, s := range t {
		if s == keyword {
			return i
		}
	}
	return len(t)
}

// Of the matching runs at the two ends, only the minimum nesting depth
// across the middle encloses the entire slice. In (x)+(y) this is zero.
func unwrapBU(t []string) []string {
	n := len(t)
	run := 0
	for run < n/2 && t[run] == "(" && t[n-run-1] == ")" {
		run++
	}
	if run == 0 {
		return t
	}
	depth, trim := run, run
	for _, s := range t[run : n-run] {
		switch s {
		case "(":
			depth++
		case ")":
			depth--
			trim = min(trim, depth)
		}
	}
	if depth != run || trim < 0 {
		return nil
	}
	return t[trim : n-trim]
}

// Return the end of a nonempty, balanced arithmetic prefix, or -1.
// The tokenizer guarantees the alphabet. Operand placement belongs to
// the arithmetic reader, so only reject structural tokens here.
func arithBU(t []string) int {
	depth := 0
	for i, s := range t {
		switch s {
		case "(":
			depth++
		case ")":
			depth--
			if depth < 0 {
				return -1
			}
		case "sum", "range", "for", "if", "else", "in", "and", "or", "not",
			"<", "<=", ">", ">=", "==", "!=", "/", "=", "!":
			if depth != 0 || i == 0 {
				return -1
			}
			return i
		}
	}
	if depth != 0 || len(t) == 0 {
		return -1
	}
	return len(t)
}

func checksBU(t []string, grid bool) ([]Check, bool) {
	t = unwrapBU(t)
	count := 1
	if grid {
		for _, s := range t {
			if s == "and" {
				count++
			}
		}
	}
	// Each comparison needs two operands and an operator, plus separators.
	if len(t) < 4*count-1 {
		return nil, false
	}
	var checks []Check
	for i := range count {
		part := t
		if i+1 < count {
			j := findBU(t, "and")
			part, t = t[:j], t[j+1:]
		}
		if count > 1 {
			part = unwrapBU(part)
		}
		k := arithBU(part)
		if k < 0 || k == len(part) {
			return nil, false
		}
		switch part[k] {
		case "<", "<=", ">", ">=", "==":
		case "!=":
			if grid {
				return nil, false
			}
		default:
			return nil, false
		}
		right := part[k+1:]
		if arithBU(right) != len(right) {
			return nil, false
		}
		if i == 0 {
			checks = make([]Check, count)
		}
		checks[i] = Check{L: part[:k], Op: part[k], R: right}
	}
	return checks, true
}

func clauseBU(t []string, index, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == index && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

func splitBU(t []string) (Parts, bool) {
	// The required sum token fixes the number of enclosing parentheses.
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	body := t[2 : len(t)-1]
	j := findBU(body, "for")
	if !clauseBU(body[j:], "x", "n") {
		return Parts{}, false
	}
	pay, rest := unwrapBU(body[:j]), body[j+7:]
	k := arithBU(pay)
	if k < 0 {
		return Parts{}, false
	}
	p := Parts{Then: pay[:k]}
	var condition []string
	if k < len(pay) {
		// Only the full payment is unwrapped. Preserve both arms verbatim.
		if pay[k] != "if" || len(rest) != 0 {
			return Parts{}, false
		}
		tail := pay[k+1:]
		at := findBU(tail, "else")
		if at == len(tail) {
			return Parts{}, false
		}
		condition, p.Else = tail[:at], tail[at+1:]
		if arithBU(p.Else) != len(p.Else) {
			return Parts{}, false
		}
	} else {
		if clauseBU(rest, "y", "h") {
			p.Grid = true
			rest = rest[7:]
		}
		if len(rest) == 0 {
			return p, true
		}
		if rest[0] != "if" {
			return Parts{}, false
		}
		condition = rest[1:]
	}
	var ok bool
	p.Checks, ok = checksBU(condition, p.Grid)
	if !ok {
		return Parts{}, false
	}
	return p, true
}
