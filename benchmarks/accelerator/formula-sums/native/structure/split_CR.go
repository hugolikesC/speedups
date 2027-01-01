package main

// Peel all enclosing pairs in one pass. The minimum depth between
// the opening and closing runs tells how many pairs enclose the whole
// expression. For example, (x) + (y) reaches depth zero in the middle.
func peelCR(t []string) []string {
	n, pairs := len(t), 0
	for pairs < n/2 && t[pairs] == "(" && t[n-1-pairs] == ")" {
		pairs++
	}
	if pairs == 0 {
		return t
	}
	depth, outer := pairs, pairs
	for _, tok := range t[pairs : n-pairs] {
		switch tok {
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

// Return the length of the arithmetic prefix, or -1 on a parenthesis
// error. The tokenizer guarantees the alphabet. Operand syntax belongs
// to the arithmetic reader, so even an empty pair counts as two tokens.
func arithCR(t []string) int {
	depth := 0
	for i, tok := range t {
		switch tok {
		case "(":
			depth++
		case ")":
			if depth == 0 {
				return -1
			}
			depth--
		case "sum", "range", "for", "if", "else", "in", "and", "or", "not",
			"<", "<=", ">", ">=", "==", "!=", "/", "=", "!", "":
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

// Locate the only operator and check both arithmetic sides in place.
func comparisonCR(part []string, grid bool) int {
	op := arithCR(part)
	if op <= 0 || op+1 >= len(part) {
		return -1
	}
	switch part[op] {
	case "<", "<=", ">", ">=", "==":
	case "!=":
		if grid {
			return -1
		}
	default:
		return -1
	}
	if arithCR(part[op+1:]) != len(part)-op-1 {
		return -1
	}
	return op
}

func checksCR(raw []string, grid bool) ([]Check, bool) {
	t := peelCR(raw)
	stop := len(t)
	if grid {
		stop = findCR(t, "and")
	}
	if stop == len(t) {
		op := comparisonCR(t, grid)
		if op < 0 {
			return nil, false
		}
		return []Check{{L: t[:op], Op: t[op], R: t[op+1:]}}, true
	}

	// Split on every "and". A nested group leaves an unmatched
	// parenthesis in a piece and fails the arithmetic checks.
	// Three tokens per comparison plus separators give at most 80.
	// Hold only offsets locally until the whole filter is valid.
	type spanCR struct{ left, op, end uint16 }
	var spans [80]spanCR
	start, count := 0, 0
	for {
		part := peelCR(t[start:stop])
		op := comparisonCR(part, true)
		if op < 0 {
			return nil, false
		}
		left := start + (stop-start-len(part))/2
		spans[count] = spanCR{uint16(left), uint16(left + op), uint16(left + len(part))}
		count++
		if stop == len(t) {
			break
		}
		start = stop + 1
		stop = start + findCR(t[start:], "and")
	}
	checks := make([]Check, count)
	for i, s := range spans[:count] {
		checks[i] = Check{L: t[s.left:s.op], Op: t[s.op], R: t[s.op+1 : s.end]}
	}
	return checks, true
}

func findCR(t []string, token string) int {
	for i, s := range t {
		if s == token {
			return i
		}
	}
	return len(t)
}

func loopCR(t []string, name, limit string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == name && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == limit && t[6] == ")"
}

func splitCR(t []string) (Parts, bool) {
	if len(t) > 320 {
		return Parts{}, false
	}
	// Before sum, every opening token must pair with a final close.
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	body := t[2 : len(t)-1]
	at := findCR(body, "for")
	if !loopCR(body[at:], "x", "n") {
		return Parts{}, false
	}
	tail := body[at+7:]
	grid := len(tail) > 0 && tail[0] == "for"
	if grid {
		if !loopCR(tail, "y", "h") {
			return Parts{}, false
		}
		tail = tail[7:]
	}
	var condition []string
	if len(tail) > 0 {
		if len(tail) < 4 || tail[0] != "if" {
			return Parts{}, false
		}
		condition = tail[1:]
	}

	pay := peelCR(body[:at])
	i := arithCR(pay)
	if i <= 0 {
		return Parts{}, false
	}
	result := Parts{Then: pay[:i], Grid: grid}
	if i < len(pay) {
		if grid || len(condition) != 0 || pay[i] != "if" {
			return Parts{}, false
		}
		rest := pay[i+1:]
		j := findCR(rest, "else")
		if j < 3 || j+1 >= len(rest) {
			return Parts{}, false
		}
		condition, result.Else = rest[:j], rest[j+1:]
		if arithCR(result.Else) != len(result.Else) {
			return Parts{}, false
		}
	}
	if len(condition) != 0 {
		checks, ok := checksCR(condition, grid)
		if !ok {
			return Parts{}, false
		}
		result.Checks = checks
	}
	return result, true
}
