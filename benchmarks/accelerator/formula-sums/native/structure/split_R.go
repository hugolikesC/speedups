package main

// Recognize the common one-dimensional suffix before scanning the payment.
// Any earlier "for" would be invalid in the arithmetic or its condition.
func splitR(t []string) (Parts, bool) {
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	body := t[2 : len(t)-1]
	cut := len(body) - 7
	if !loopR(body[cut:], "x", "n") {
		cut = indexR(body, "for")
		if !loopR(body[cut:], "x", "n") {
			return Parts{}, false
		}
	}
	rest := body[cut+7:]
	grid := len(rest) > 0 && rest[0] == "for"
	if grid {
		if !loopR(rest, "y", "h") {
			return Parts{}, false
		}
		rest = rest[7:]
	}

	pay := unwrapR(body[:cut])
	i := arithR(pay)
	if i < 0 {
		return Parts{}, false
	}
	p := Parts{Then: pay[:i], Grid: grid}
	var cond []string
	if i < len(pay) {
		if pay[i] != "if" || grid || len(rest) != 0 {
			return Parts{}, false
		}
		arms := pay[i+1:]
		j := indexR(arms, "else")
		if j == len(arms) {
			return Parts{}, false
		}
		cond, p.Else = arms[:j], arms[j+1:]
		if arithR(p.Else) != len(p.Else) {
			return Parts{}, false
		}
	} else if len(rest) == 0 {
		return p, true
	} else if rest[0] == "if" {
		cond = rest[1:]
	} else {
		return Parts{}, false
	}

	// Split at every "and". An "and" inside a subgroup leaves an
	// unbalanced side in at least one comparison, which arithR rejects.
	cond = unwrapR(cond)
	count := 1
	if grid {
		for _, word := range cond {
			if word == "and" {
				count++
			}
		}
	}
	if len(cond) < 4*count-1 {
		return Parts{}, false
	}
	for k := 0; k < count; k++ {
		end := len(cond)
		if k+1 < count {
			end = indexR(cond, "and")
		}
		cmp := cond[:end]
		if count > 1 {
			cmp = unwrapR(cmp)
		}
		op := arithR(cmp)
		if op < 0 || op == len(cmp) || cmp[op] == "if" || (grid && cmp[op] == "!=") {
			return Parts{}, false
		}
		right := cmp[op+1:]
		if arithR(right) != len(right) {
			return Parts{}, false
		}
		if k == 0 {
			p.Checks = make([]Check, count)
		}
		p.Checks[k] = Check{L: cmp[:op], Op: cmp[op], R: right}
		if end < len(cond) {
			cond = cond[end+1:]
		}
	}
	return p, true
}

func loopR(t []string, variable, size string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == variable && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == size && t[6] == ")"
}

func indexR(t []string, want string) int {
	for i, w := range t {
		if w == want {
			return i
		}
	}
	return len(t)
}

// Count candidate pairs at both ends. The minimum intervening depth
// tells how many stay open over the whole expression. In (a) + (b),
// the depth returns to zero before the plus. Final balance is checked
// on each arithmetic slice, so this pass need only find the wrappers.
func unwrapR(t []string) []string {
	pairs := 0
	for pairs < len(t)/2 && t[pairs] == "(" && t[len(t)-1-pairs] == ")" {
		pairs++
	}
	if pairs == 0 {
		return t
	}
	depth := pairs
	for _, w := range t[pairs : len(t)-pairs] {
		switch w {
		case "(":
			depth++
		case ")":
			depth--
			if depth < pairs {
				pairs = depth
				if pairs == 0 {
					return t
				}
			}
		}
	}
	return t[pairs : len(t)-pairs]
}

// A nonempty arithmetic prefix may end only at "if", a comparison
// operator, or the slice boundary. Token kinds are guaranteed upstream.
func arithR(t []string) int {
	depth := 0
	for i, w := range t {
		switch w {
		case "(":
			depth++
		case ")":
			depth--
			if depth < 0 {
				return -1
			}
		case "if", "<", "<=", ">", ">=", "==", "!=":
			if i == 0 || depth != 0 {
				return -1
			}
			return i
		case "sum", "range", "for", "else", "in", "and", "or", "not", "/", "=", "!":
			return -1
		}
	}
	if depth != 0 || len(t) == 0 {
		return -1
	}
	return len(t)
}
