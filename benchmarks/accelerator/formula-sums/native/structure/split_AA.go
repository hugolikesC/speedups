package main

const maxTokensAA = 320

func clauseAA(t []string, variable, size string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == variable && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == size && t[6] == ")"
}

// At a separator, link holds its innermost opening parenthesis, or -1.
// At an opening parenthesis it holds the end just past its matching close.
type linksAA [maxTokensAA]int16

func peelAA(t []string, link *linksAA, lo, hi int, parent int16) (int, int, int16) {
	for lo < hi && t[lo] == "(" && int(link[lo]) == hi {
		parent = int16(lo)
		lo++
		hi--
	}
	return lo, hi, parent
}

func splitAA(t []string) (Parts, bool) {
	if len(t) > maxTokensAA {
		return Parts{}, false
	}
	// Interior balance below also verifies that these outer pairs match.
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	t = t[2 : len(t)-1]

	var link linksAA
	var marks [maxTokensAA]int16
	var result Parts
	parent := int16(-1)
	forPos, afterRange, ifPos, elsePos := -1, -1, -1, -1
	count := 0
	for i := 0; i < len(t); i++ {
		switch t[i] {
		case "(":
			// Reuse the opening slots as a stack until their pairs close.
			link[i], parent = parent, int16(i)
		case ")":
			if parent < 0 {
				return Parts{}, false
			}
			prev := link[parent]
			link[parent] = int16(i + 1)
			parent = prev
		case "for":
			if forPos >= 0 || parent != -1 || !clauseAA(t[i:], "x", "n") {
				return Parts{}, false
			}
			forPos, afterRange = i, i+7
			if clauseAA(t[afterRange:], "y", "h") {
				result.Grid = true
				afterRange += 7
			}
			i = afterRange - 1
		case "if":
			if ifPos >= 0 {
				return Parts{}, false
			}
			ifPos, link[i] = i, parent
		case "else":
			if elsePos >= 0 {
				return Parts{}, false
			}
			elsePos, link[i] = i, parent
		case "<", "<=", ">", ">=", "==", "!=", "and":
			marks[count], link[i] = int16(i), parent
			count++
		case "sum", "range", "in", "or", "not", "/", "=", "!", "":
			return Parts{}, false
		}
	}
	if forPos < 1 || parent != -1 {
		return Parts{}, false
	}

	lo, hi, owner := peelAA(t, &link, 0, forPos, -1)
	if lo == hi {
		return Parts{}, false
	}
	result.Then = t[lo:hi]
	switch {
	case ifPos < 0:
		if elsePos >= 0 || count != 0 || afterRange != len(t) {
			return Parts{}, false
		}
		return result, true
	case ifPos == afterRange:
		if elsePos >= 0 {
			return Parts{}, false
		}
		lo, hi, owner = ifPos+1, len(t), -1
	default:
		// Only a conditional payment can have an else. Both arms keep
		// their own parentheses, even if they enclose an empty group.
		if result.Grid || afterRange != len(t) || ifPos <= lo || elsePos <= ifPos ||
			elsePos+1 >= hi || link[ifPos] != owner || link[elsePos] != owner {
			return Parts{}, false
		}
		result.Then, result.Else = t[lo:ifPos], t[elsePos+1:hi]
		lo, hi = ifPos+1, elsePos
	}

	// Comparisons alternate with top-level "and" separators. Each gap
	// between marks and both outer ends need at least one operand token,
	// so count marks require at least 2*count+1 tokens before allocation.
	lo, hi, owner = peelAA(t, &link, lo, hi, owner)
	if count%2 == 0 || (!result.Grid && count != 1) || hi-lo < 2*count+1 ||
		int(marks[0]) < lo || int(marks[count-1]) >= hi {
		return Parts{}, false
	}
	result.Checks = make([]Check, (count+1)/2)
	for k := 0; k < count; k += 2 {
		stop := hi
		if k+1 < count {
			stop = int(marks[k+1])
			if t[stop] != "and" || link[stop] != owner {
				return Parts{}, false
			}
		}
		op := int(marks[k])
		l, r, scope := peelAA(t, &link, lo, stop, owner)
		if op <= l || op+1 >= r || link[op] != scope || t[op] == "and" ||
			(result.Grid && t[op] == "!=") {
			return Parts{}, false
		}
		result.Checks[k/2] = Check{L: t[l:op], Op: t[op], R: t[op+1 : r]}
		lo = stop + 1
	}
	return result, true
}
