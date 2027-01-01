package main

// An open parenthesis initially links to the previous open one. On closing
// it, replace its link with the matching endpoint. Separators remember which
// opener encloses them, so disjoint groups at the same depth stay distinct.
type linksCI [320]int16

func (links *linksCI) peelCI(t []string, lo, hi int, parent int16) (int, int, int16) {
	for lo < hi && t[lo] == "(" && int(links[lo]) == hi-1 {
		parent = int16(lo)
		lo++
		hi--
	}
	return lo, hi, parent
}

func clauseCI(t []string, variable, bound string) bool {
	// The caller has already matched "for".
	return len(t) >= 7 && t[1] == variable && t[2] == "in" && t[3] == "range" &&
		t[4] == "(" && t[5] == bound && t[6] == ")"
}

func splitCI(t []string) (Parts, bool) {
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || len(t) > 320 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	t = t[2 : len(t)-1]
	var links linksCI
	// Comparisons alternate with "and". Each intervening operand needs at least one token.
	var cuts [160]int16
	open := int16(-1)
	payEnd, branch, alt, count := -1, -1, -1, 0
	grid := false

	// Match the fixed clauses in place. Record only structural tokens
	// elsewhere, leaving arithmetic (including its parentheses) untouched.
	for i := 0; i < len(t); i++ {
		w := t[i]
		switch w {
		case "(":
			links[i] = open
			open = int16(i)
		case ")":
			if open < 0 {
				return Parts{}, false
			}
			prev := links[open]
			links[open] = int16(i)
			open = prev
		case "for":
			if open >= 0 || payEnd >= 0 || !clauseCI(t[i:], "x", "n") {
				return Parts{}, false
			}
			payEnd = i
			i += 7
			if i < len(t) && t[i] == "for" {
				if branch >= 0 || !clauseCI(t[i:], "y", "h") {
					return Parts{}, false
				}
				grid = true
				i += 7
			}
			if i < len(t) && t[i] != "if" {
				return Parts{}, false
			}
			i-- // resume at the optional filter
		case "if":
			if branch >= 0 {
				return Parts{}, false
			}
			branch, links[i] = i, open
		case "else":
			if branch < 0 || alt >= 0 || payEnd >= 0 {
				return Parts{}, false
			}
			alt, links[i] = i, open
		case "and", "<", "<=", ">", ">=", "==", "!=":
			if count == len(cuts) || branch < 0 || alt >= 0 || (w == "and") != (count%2 == 1) {
				return Parts{}, false
			}
			if grid && w == "!=" || !grid && w == "and" {
				return Parts{}, false
			}
			cuts[count], links[i] = int16(i), open
			count++
		case "sum", "range", "in", "or", "not", "/", "!", "=":
			return Parts{}, false
		}
	}

	if open >= 0 || payEnd < 0 {
		return Parts{}, false
	}
	lo, hi, parent := links.peelCI(t, 0, payEnd, -1)
	if lo >= hi {
		return Parts{}, false
	}
	result := Parts{Then: t[lo:hi], Grid: grid}
	if branch < 0 {
		return result, true
	}
	if count%2 == 0 {
		return Parts{}, false
	}
	if branch < payEnd {
		if alt < 0 || branch <= lo || alt+1 >= hi || links[branch] != parent || links[alt] != parent {
			return Parts{}, false
		}
		result.Then, result.Else = t[lo:branch], t[alt+1:hi]
		hi = alt
	} else {
		hi, parent = len(t), -1
	}

	lo, hi, parent = links.peelCI(t, branch+1, hi, parent)
	result.Checks = make([]Check, count/2+1)
	for j := 0; j < count; j += 2 {
		stop := hi
		if j+1 < count {
			stop = int(cuts[j+1])
			if links[stop] != parent {
				return Parts{}, false // nested conjunction
			}
		}
		left, right, enclosing := links.peelCI(t, lo, stop, parent)
		op := int(cuts[j])
		if op <= left || op+1 >= right || links[op] != enclosing {
			return Parts{}, false
		}
		result.Checks[j/2] = Check{L: t[left:op], R: t[op+1 : right], Op: t[op]}
		lo = stop + 1
	}
	return result, true
}
