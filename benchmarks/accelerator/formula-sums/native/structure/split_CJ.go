package main

// Strip only pairs enclosing the whole slice. A dip in depth between
// the two runs of parentheses means some pairs close before the end.
// The arithmetic scans below also check balance on every accepted path.
func stripCJ(t []string) []string {
	k := 0
	for k < len(t)/2 && t[k] == "(" && t[len(t)-1-k] == ")" {
		k++
	}
	if k == 0 {
		return t
	}
	depth := k
	for _, s := range t[k : len(t)-k] {
		switch s {
		case "(":
			depth++
		case ")":
			depth--
			if depth < k {
				k = depth
				if k == 0 {
					return t
				}
			}
		}
	}
	return t[k : len(t)-k]
}

// Return the length of an arithmetic prefix ending at an optional
// conditional or comparison operator. Operand syntax belongs to the
// arithmetic reader. The lexer already guarantees valid token spelling.
func arithCJ(t []string) int {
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
		case "if", "<", "<=", ">", ">=", "==", "!=":
			if depth != 0 {
				return -1
			}
			return i
		case "sum", "range", "for", "else", "in", "and", "or", "not", "/", "=", "!":
			return -1
		}
	}
	if depth != 0 {
		return -1
	}
	return len(t)
}

func clauseCJ(t []string, index, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == index && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

func checksCJ(t []string, grid bool) ([]Check, bool) {
	t = stripCJ(t)
	if len(t) < 3 {
		return nil, false
	}

	// A comparison needs at least three tokens plus a separator between
	// neighbors. Store cut positions on the stack and allocate results once.
	var cuts [320 / 4]uint16
	n := 0
	if grid {
		for i, s := range t {
			if s == "and" {
				if n == len(cuts)-1 {
					return nil, false
				}
				cuts[n] = uint16(i)
				n++
			}
		}
	}
	cuts[n] = uint16(len(t))
	out := make([]Check, n+1)
	start := 0
	for j, cut := range cuts[:n+1] {
		c := t[start:int(cut)]
		start = int(cut) + 1
		// Splitting every "and" is safe because each side must balance
		// independently. This rejects nested conjunctions.
		if n != 0 {
			c = stripCJ(c)
		}
		i := arithCJ(c)
		if i <= 0 || i+1 >= len(c) || c[i] == "if" || grid && c[i] == "!=" {
			return nil, false
		}
		r := c[i+1:]
		if arithCJ(r) != len(r) {
			return nil, false
		}
		out[j] = Check{L: c[:i], Op: c[i], R: r}
	}
	return out, true
}

func splitCJ(t []string) (Parts, bool) {
	t = stripCJ(t)
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	t = t[2 : len(t)-1]

	// Neither arithmetic nor a comparison can contain a "for" token.
	f := 0
	for f < len(t) && t[f] != "for" {
		f++
	}
	if !clauseCJ(t[f:], "x", "n") {
		return Parts{}, false
	}
	rest := t[f+7:]
	grid := len(rest) != 0 && rest[0] == "for"
	if grid {
		if !clauseCJ(rest, "y", "h") {
			return Parts{}, false
		}
		rest = rest[7:]
	}

	pay := stripCJ(t[:f])
	i := arithCJ(pay)
	if i <= 0 {
		return Parts{}, false
	}
	result := Parts{Then: pay[:i], Grid: grid}
	var cond []string
	if i < len(pay) {
		if pay[i] != "if" || grid || len(rest) != 0 {
			return Parts{}, false
		}
		e := i + 1
		for e < len(pay) && pay[e] != "else" {
			e++
		}
		if e+1 >= len(pay) {
			return Parts{}, false
		}
		cond = pay[i+1 : e]
		result.Else = pay[e+1:]
		if arithCJ(result.Else) != len(result.Else) {
			return Parts{}, false
		}
	} else if len(rest) != 0 {
		if rest[0] != "if" {
			return Parts{}, false
		}
		cond = rest[1:]
	} else {
		return result, true
	}
	checks, ok := checksCJ(cond, grid)
	if !ok {
		return Parts{}, false
	}
	result.Checks = checks
	return result, true
}
