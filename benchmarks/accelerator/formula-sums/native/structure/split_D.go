package main

// termD scans one arithmetic slice. Any opens left over at a separator
// must come from the initial run. Likewise, unmatched closes are allowed
// only as a suffix. The caller pairs these across the structural tokens.
func termD(t []string, pay bool) (expr, rest []string, opens, closes int) {
	for opens < len(t) && t[opens] == "(" {
		opens++
	}
	i, depth, tail := opens, 0, 0
scan:
	for ; i < len(t); i++ {
		switch t[i] {
		case "(":
			depth++
		case ")":
			if depth == 0 {
				if opens == 0 {
					break scan
				}
				opens--
				tail++
				continue
			}
			depth--
		case "sum", "range", "for", "if", "else", "in", "and", "or", "not",
			"<", "<=", ">", ">=", "==", "!=", "=", "!", "/":
			// The caller accepts only the separator expected here.
			break scan
		}
		tail = 0
	}
	if depth != 0 {
		return nil, nil, 0, 0
	}

	// Only a simple PAY loses its own enclosing pairs. tail counts
	// consecutive final closes that matched initial opens.
	if pay && opens == 0 && i < len(t) && t[i] == "for" {
		return t[tail : i-tail], t[i:], 0, 0
	}
	expr = t[opens:i]
	for i < len(t) && t[i] == ")" {
		closes++
		i++
	}
	return expr, t[i:], opens, closes
}

func conditionD(t []string, grid bool) ([]Check, []string) {
	var checks []Check
	outer := 0
	for {
		left, op, opens, extra := termD(t, false)
		if len(left) == 0 || extra != 0 || len(op) == 0 {
			return nil, nil
		}
		switch op[0] {
		case "<", "<=", ">", ">=", "==":
		case "!=":
			if grid {
				return nil, nil
			}
		default:
			return nil, nil
		}
		right, rest, extra, closes := termD(op[1:], false)
		if len(right) == 0 || extra != 0 {
			return nil, nil
		}

		// The first "and" fixes the number of pairs enclosing the
		// entire condition. Every later "and" must have that depth.
		check := Check{L: left, Op: op[0], R: right}
		if len(rest) == 0 || rest[0] != "and" {
			if closes != outer+opens {
				return nil, nil
			}
			if len(checks) == 0 {
				return []Check{check}, rest
			}
			return append(checks, check), rest
		}
		if !grid {
			return nil, nil
		}
		if len(checks) == 0 {
			outer = opens - closes
			if outer < 0 {
				return nil, nil
			}
			checks = make([]Check, 0, 3)
		} else if opens != closes {
			return nil, nil
		}
		checks = append(checks, check)
		t = rest[1:]
	}
}

func loopD(t []string, name, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == name && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

func splitD(t []string) (Parts, bool) {
	// The fixed sum and both loops own their delimiters. Every other
	// pair in the remaining body must balance within a payment or guard.
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}

	first, rest, opens, closes := termD(t[2:len(t)-1], true)
	if len(first) == 0 || closes != 0 || len(rest) == 0 {
		return Parts{}, false
	}
	p := Parts{Then: first}
	if rest[0] == "if" {
		p.Checks, rest = conditionD(rest[1:], false)
		if len(rest) == 0 || rest[0] != "else" {
			return Parts{}, false
		}
		var extra int
		p.Else, rest, extra, closes = termD(rest[1:], false)
		if len(p.Else) == 0 || extra != 0 || closes != opens {
			return Parts{}, false
		}
	} else if opens != 0 {
		return Parts{}, false
	}

	if !loopD(rest, "x", "n") {
		return Parts{}, false
	}
	rest = rest[7:]
	if len(rest) == 0 {
		return p, true
	}
	if len(p.Else) != 0 {
		return Parts{}, false
	}
	if loopD(rest, "y", "h") {
		p.Grid = true
		rest = rest[7:]
	}
	if len(rest) != 0 {
		if rest[0] != "if" {
			return Parts{}, false
		}
		p.Checks, rest = conditionD(rest[1:], p.Grid)
		if len(p.Checks) == 0 || len(rest) != 0 {
			return Parts{}, false
		}
	}
	return p, true
}
