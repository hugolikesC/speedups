package main

func findCO(t []string, word string) int {
	for i, s := range t {
		if s == word {
			return i
		}
	}
	return len(t)
}

// A run of k opening tokens and k closing tokens need not enclose the
// same expression. The minimum depth in between is the number of pairs
// that really enclose it. The arithmetic reader checks balance separately.
func stripCO(t []string) []string {
	k := 0
	for k < len(t)/2 && t[k] == "(" && t[len(t)-1-k] == ")" {
		k++
	}
	if k == 0 {
		return t
	}
	depth := k
	for _, s := range t[k : len(t)-k] {
		switch s[0] {
		case '(':
			depth++
		case ')':
			depth--
			if depth == 0 {
				return t
			}
			k = min(k, depth)
		}
	}
	return t[k : len(t)-k]
}

// Return the length of the nonempty balanced arithmetic prefix, or -1.
// The caller decides whether the next token is a legal separator. The
// tokenizer already restricts the alphabet, including identifiers.
func arithmeticCO(t []string) int {
	i, depth := 0, 0
scan:
	for ; i < len(t); i++ {
		s := t[i]
		switch s[0] {
		case '(':
			depth++
		case ')':
			depth--
			if depth < 0 {
				return -1
			}
		case '<', '>', '=', '!':
			break scan
		case '/':
			if s != "//" {
				return -1
			}
		case 'i':
			if s == "if" || s == "in" {
				break scan
			}
		case 'a', 'e', 'f', 'n', 'o', 'r', 's':
			switch s {
			case "and", "else", "for", "not", "or", "range", "sum":
				break scan
			}
		}
	}
	if i == 0 || depth != 0 {
		return -1
	}
	return i
}

func rangeCO(t []string, name, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == name && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

func checksCO(t []string, grid bool) ([]Check, bool) {
	t = stripCO(t)
	count := 1
	if grid {
		for _, s := range t {
			if s == "and" {
				count++
			}
		}
	}
	if len(t) < 4*count-1 {
		return nil, false
	}
	checks := make([]Check, count)
	for i := range checks {
		stop := len(t)
		if i+1 < count {
			// A nested conjunction would leave an unmatched parenthesis
			// in this comparison, which the balance checks reject.
			stop = findCO(t, "and")
		}
		part := t[:stop]
		if count > 1 {
			part = stripCO(part)
		}
		op := arithmeticCO(part)
		if op < 0 || op >= len(part)-1 {
			return nil, false
		}
		switch part[op] {
		case "<", "<=", ">", ">=", "==":
		case "!=":
			if grid {
				return nil, false
			}
		default:
			return nil, false
		}
		right := part[op+1:]
		if arithmeticCO(right) != len(right) {
			return nil, false
		}
		checks[i] = Check{L: part[:op], Op: part[op], R: right}
		if stop < len(t) {
			t = t[stop+1:]
		}
	}
	return checks, true
}

func splitCO(t []string) (Parts, bool) {
	// A leading parenthesis can only belong to a wrapper of the sum.
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	body := t[2 : len(t)-1]
	// Without a filter the last range has a known position. Any earlier
	// stray "for" in the payment is rejected by the arithmetic reader.
	end := len(body) - 7
	if body[end] != "for" {
		end = findCO(body, "for")
	} else if body[end+1] == "y" && end >= 7 {
		end -= 7
	}
	if !rangeCO(body[end:], "x", "n") {
		return Parts{}, false
	}
	tail := body[end+7:]
	var p Parts
	if len(tail) != 0 && tail[0] == "for" {
		if !rangeCO(tail, "y", "h") {
			return Parts{}, false
		}
		p.Grid = true
		tail = tail[7:]
	}

	pay := stripCO(body[:end])
	cut := arithmeticCO(pay)
	if cut < 0 {
		return Parts{}, false
	}
	p.Then = pay[:cut]
	var condition []string
	if cut < len(pay) {
		if pay[cut] != "if" || p.Grid || len(tail) != 0 {
			return Parts{}, false
		}
		rest := pay[cut+1:]
		at := findCO(rest, "else")
		if at == len(rest) {
			return Parts{}, false
		}
		condition, p.Else = rest[:at], rest[at+1:]
		if arithmeticCO(p.Else) != len(p.Else) {
			return Parts{}, false
		}
	} else if len(tail) != 0 {
		if tail[0] != "if" {
			return Parts{}, false
		}
		condition = tail[1:]
	} else {
		return p, true
	}
	var ok bool
	p.Checks, ok = checksCO(condition, p.Grid)
	if !ok {
		return Parts{}, false
	}
	return p, true
}
