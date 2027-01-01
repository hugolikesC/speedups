package main

func clauseAY(t []string, axis, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == axis && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

// At an opening parenthesis, link records its matching close. At a
// delimiter, link records the innermost opening parenthesis around it.
type linksAY [320]int16

func stripAY(t []string, link *linksAY, lo, hi int) (int, int) {
	for lo < hi && t[lo] == "(" && int(link[lo]) == hi-1 {
		lo++
		hi--
	}
	return lo, hi
}

func splitAY(t []string) (Parts, bool) {
	if len(t) > 320 {
		return Parts{}, false
	}
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	t = t[2 : len(t)-1]

	var result Parts
	var link linksAY
	var cuts [320]int16
	top, count := -1, 0
	payEnd, filter, test, other := -1, -1, -1, -1

	// Validate the fixed clauses as we reach them. Elsewhere record
	// only structural tokens. Ordinary arithmetic stays in the input.
	for i := 0; i < len(t); i++ {
		switch t[i] {
		case "(":
			// Until closed, the opening itself holds the stack link.
			link[i], top = int16(top), i
		case ")":
			if top < 0 {
				return Parts{}, false
			}
			link[top], top = int16(i), int(link[top])
		case "for":
			if top >= 0 || payEnd >= 0 || !clauseAY(t[i:], "x", "n") {
				return Parts{}, false
			}
			payEnd = i
			i += 7
			if i < len(t) && t[i] == "for" {
				if !clauseAY(t[i:], "y", "h") {
					return Parts{}, false
				}
				result.Grid = true
				i += 7
			}
			if i < len(t) {
				if t[i] != "if" {
					return Parts{}, false
				}
				filter = i + 1
			}
		case "if":
			if payEnd >= 0 || test >= 0 {
				return Parts{}, false
			}
			test, link[i] = i, int16(top)
		case "else":
			if payEnd >= 0 || test < 0 || other >= 0 {
				return Parts{}, false
			}
			other, link[i] = i, int16(top)
		case "and", "<", "<=", ">", ">=", "==", "!=":
			link[i] = int16(top)
			cuts[count] = int16(i)
			count++
		case "sum", "range", "in", "or", "not", "/", "=", "!":
			return Parts{}, false
		}
	}
	if top >= 0 || payEnd <= 0 {
		return Parts{}, false
	}
	lo, hi := stripAY(t, &link, 0, payEnd)
	if lo >= hi {
		return Parts{}, false
	}
	if test >= 0 {
		// After peeling the entire payment, neither separator may be
		// inside either arm. Preserve the arms' own parentheses.
		if result.Grid || filter >= 0 || test <= lo || other <= test+1 || other+1 >= hi ||
			int(link[test]) >= lo || int(link[other]) >= lo {
			return Parts{}, false
		}
		result.Then, result.Else = t[lo:test], t[other+1:hi]
		lo, hi = test+1, other
	} else {
		result.Then = t[lo:hi]
		if filter < 0 {
			if count != 0 {
				return Parts{}, false
			}
			return result, true
		}
		lo, hi = filter, len(t)
	}

	// Comparisons and conjunctions must alternate inside the condition.
	// Requiring each delimiter's parent to precede the stripped fragment
	// rules out cuts through an operand and nested groups of conjunctions.
	if count%2 == 0 || (!result.Grid && count > 1) {
		return Parts{}, false
	}
	lo, hi = stripAY(t, &link, lo, hi)
	// Each of the count+1 arithmetic fragments needs at least one token.
	if hi-lo < 2*count+1 {
		return Parts{}, false
	}
	result.Checks = make([]Check, (count+1)/2)
	for k := range result.Checks {
		end := hi
		if 2*k+1 < count {
			end = int(cuts[2*k+1])
			if end <= lo || end >= hi || t[end] != "and" || int(link[end]) >= lo {
				return Parts{}, false
			}
		}
		left, right := stripAY(t, &link, lo, end)
		op := int(cuts[2*k])
		if op <= left || op+1 >= right || int(link[op]) >= left ||
			t[op] == "and" || (result.Grid && t[op] == "!=") {
			return Parts{}, false
		}
		result.Checks[k] = Check{L: t[left:op], R: t[op+1 : right], Op: t[op]}
		lo = end + 1
	}
	return result, true
}
