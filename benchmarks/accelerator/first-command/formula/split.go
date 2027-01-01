// First-pass selection from formula-sums/native/structure/split_BD.go.
package formula

// stripBD counts matching wrappers in linear time. Of the opening and
// closing runs, only pairs still open throughout the middle can enclose it.
func stripBD(t []string) []string {
	n := len(t)
	pairs := 0
	for pairs < n/2 && t[pairs] == "(" && t[n-1-pairs] == ")" {
		pairs++
	}
	if pairs == 0 {
		return t
	}
	depth := pairs
	for _, s := range t[pairs : n-pairs] {
		switch s {
		case "(":
			depth++
		case ")":
			depth--
			if depth == 0 {
				return t
			}
			if depth < pairs {
				pairs = depth
			}
		}
	}
	return t[pairs : n-pairs]
}

// arithBD finds the first non-arithmetic token, or returns -1 if the
// preceding parentheses do not balance. Operand syntax belongs to the
// arithmetic stage. The tokenizer guarantees the remaining alphabet.
func arithBD(t []string) int {
	depth := 0
	for i, s := range t {
		switch s {
		case "(":
			depth++
		case ")":
			if depth == 0 {
				return -1
			}
			depth--
		case "sum", "range", "for", "if", "else", "in", "and", "or", "not",
			"<", "<=", ">", ">=", "==", "!=", "=", "!", "/", "":
			if depth != 0 {
				return -1
			}
			return i
		}
	}
	if depth != 0 {
		return -1
	}
	return len(t)
}

func clauseBD(t []string, variable, limit string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == variable && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == limit && t[6] == ")"
}

func checksBD(t []string, grid bool) ([]Check, bool) {
	// Each comparison needs at least three tokens and a separator before
	// the next. At most 80 fit in the token budget. Save cut positions so
	// that the returned slice needs only one allocation.
	var ends [80]uint16
	last := 0
	if grid {
		t = stripBD(t)
		// Every "and" must separate complete comparisons. A nested subgroup
		// would leave an unbalanced fragment and fail the arithmetic scans.
		for i, s := range t {
			if s == "and" {
				if last+1 == len(ends) {
					return nil, false
				}
				ends[last] = uint16(i)
				last++
			}
		}
	}
	if len(t) < 4*last+3 {
		return nil, false
	}
	ends[last] = uint16(len(t))
	checks := make([]Check, last+1)
	start := 0
	for k := range checks {
		end := int(ends[k])
		part := stripBD(t[start:end])
		i := arithBD(part)
		if i < 1 || i+1 >= len(part) {
			return nil, false
		}
		switch part[i] {
		case "<", "<=", ">", ">=", "==":
		case "!=":
			if grid {
				return nil, false
			}
		default:
			return nil, false
		}
		right := part[i+1:]
		if arithBD(right) != len(right) {
			return nil, false
		}
		checks[k] = Check{L: part[:i], R: right, Op: part[i]}
		start = end + 1
	}
	return checks, true
}

func parseSum(t []string) (Parts, bool) {
	// The entire interior must independently match the sum grammar.
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	t = t[2 : len(t)-1]
	var p Parts
	var cond []string
	i := arithBD(t)
	if i > 0 && i < len(t) && t[i] == "for" {
		// Common path. The scan already validated the entire payment.
		if !clauseBD(t[i:], "x", "n") {
			return Parts{}, false
		}
		p.Then = stripBD(t[:i])
		if len(p.Then) == 0 {
			return Parts{}, false
		}
		t = t[i+7:]
		if clauseBD(t, "y", "h") {
			p.Grid = true
			t = t[7:]
		}
		if len(t) == 0 {
			return p, true
		}
		if t[0] != "if" {
			return Parts{}, false
		}
		cond = t[1:]
	} else {
		// Only a one-dimensional conditional payment can remain. Its
		// fixed final clause gives the payment end even with wrappers.
		end := len(t) - 7
		if !clauseBD(t[end:], "x", "n") {
			return Parts{}, false
		}
		pay := t[:end]
		if i < 0 {
			pay = stripBD(pay)
			i = arithBD(pay)
		}
		if i < 1 || i >= len(pay) || pay[i] != "if" {
			return Parts{}, false
		}
		j := i + 1
		for j < len(pay) && pay[j] != "else" {
			j++
		}
		if j+1 >= len(pay) {
			return Parts{}, false
		}
		p.Then, cond, p.Else = pay[:i], pay[i+1:j], pay[j+1:]
		if arithBD(p.Else) != len(p.Else) {
			return Parts{}, false
		}
	}
	var ok bool
	p.Checks, ok = checksBD(cond, p.Grid)
	if !ok {
		return Parts{}, false
	}
	return p, true
}
