package main

func clauseG(t []string, variable, size string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == variable && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == size && t[6] == ")"
}

// Peel only pairs enclosing the whole interval. The returned parent is the
// opening token that must directly contain its top-level separators.
func peelG(t []string, links *[320]int16, lo, hi, parent int) (int, int, int) {
	for lo < hi && t[lo] == "(" && int(links[lo]) == hi-1 {
		parent = lo
		lo++
		hi--
	}
	return lo, hi, parent
}

func splitG(t []string) (Parts, bool) {
	var bad Parts
	if len(t) > 320 {
		return bad, false
	}
	// Whole-sum wrappers are valid exactly when their contents are valid.
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return bad, false
	}
	t = t[2 : len(t)-1]

	// Open parentheses link to the previous stack top until closed, then
	// to their mate. Separators remember the stack top at their position.
	var links, marks [320]int16
	parent, count := -1, 0
	endPay, payIf, payElse, filter := -1, -1, -1, -1
	grid := false
	for i := 0; i < len(t); i++ {
		s := t[i]
		switch s {
		case "(":
			links[i] = int16(parent)
			parent = i
		case ")":
			if parent < 0 {
				return bad, false
			}
			open := parent
			parent = int(links[open])
			links[open] = int16(i)
		case "for":
			if parent != -1 || endPay != -1 || !clauseG(t[i:], "x", "n") {
				return bad, false
			}
			endPay = i
			i += 7
			if i < len(t) && t[i] == "for" {
				if payIf != -1 || !clauseG(t[i:], "y", "h") {
					return bad, false
				}
				grid = true
				i += 7
			}
			// Consume the optional filter keyword here. Any subsequent
			// occurrence of "if" is outside the grammar.
			if i < len(t) {
				if t[i] != "if" || payIf != -1 {
					return bad, false
				}
				filter = i
			}
		case "if":
			if endPay != -1 || payIf != -1 {
				return bad, false
			}
			payIf = i
			links[i] = int16(parent)
		case "else":
			if endPay != -1 || payIf == -1 || payElse != -1 {
				return bad, false
			}
			payElse = i
			links[i] = int16(parent)
		case "<", "<=", ">", ">=", "==", "!=", "and":
			// Comparison signs and conjunctions must alternate.
			if s == "and" {
				if !grid || count%2 == 0 {
					return bad, false
				}
			} else if count%2 != 0 || (grid && s == "!=") {
				return bad, false
			}
			links[i] = int16(parent)
			marks[count] = int16(i)
			count++
		case "sum", "range", "in", "or", "not", "!", "=", "/", "":
			return bad, false
		}
	}
	if parent != -1 || endPay == -1 {
		return bad, false
	}

	lo, hi, owner := peelG(t, &links, 0, endPay, -1)
	if lo >= hi {
		return bad, false
	}
	result := Parts{Grid: grid}
	if payIf >= 0 {
		if payIf <= lo || payElse <= payIf || payElse+1 >= hi ||
			int(links[payIf]) != owner || int(links[payElse]) != owner {
			return bad, false
		}
		result.Then, result.Else = t[lo:payIf], t[payElse+1:hi]
		lo, hi = payIf+1, payElse
	} else {
		result.Then = t[lo:hi]
		if filter < 0 {
			if count != 0 {
				return bad, false
			}
			return result, true
		}
		lo, hi, owner = filter+1, len(t), -1
	}

	// All comparisons must belong to the one condition, never an arm.
	if count%2 == 0 || int(marks[0]) < lo || int(marks[count-1]) >= hi {
		return bad, false
	}
	lo, hi, owner = peelG(t, &links, lo, hi, owner)
	result.Checks = make([]Check, (count+1)/2)
	for j := 0; j < count; j += 2 {
		stop := hi
		if j+1 < count {
			stop = int(marks[j+1])
			if int(links[stop]) != owner {
				return bad, false
			}
		}
		left, right, scope := peelG(t, &links, lo, stop, owner)
		op := int(marks[j])
		if op <= left || op+1 >= right || int(links[op]) != scope {
			return bad, false
		}
		result.Checks[j/2] = Check{L: t[left:op], R: t[op+1 : right], Op: t[op]}
		lo = stop + 1
	}
	return result, true
}
