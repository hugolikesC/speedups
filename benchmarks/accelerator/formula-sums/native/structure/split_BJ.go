package main

// A loop clause has exactly seven tokens, including the range parentheses.
func loopBJ(t []string, name, stop string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == name && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == stop && t[6] == ")"
}

// An opening token links to its matching close. A separator links to its
// innermost open, or -1. In a balanced slice starting at lo, a separator
// is at the top level exactly when its link is less than lo.
type linksBJ [320]int16

func (links *linksBJ) stripBJ(t []string, lo, hi int) (int, int) {
	for lo < hi && t[lo] == "(" && int(links[lo]) == hi-1 {
		lo++
		hi--
	}
	return lo, hi
}

func splitBJ(t []string) (Parts, bool) {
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

	var out Parts
	var links linksBJ
	var positions [320]uint16
	seps := positions[:0]
	open, payEnd, filter := -1, -1, -1
	for i := 0; i < len(t); i++ {
		switch t[i] {
		case "(":
			// Borrow the open token's slot for the stack until it closes.
			links[i] = int16(open)
			open = i
		case ")":
			if open < 0 {
				return Parts{}, false
			}
			prev := int(links[open])
			links[open] = int16(i)
			open = prev
		case "for":
			if open >= 0 || payEnd >= 0 || !loopBJ(t[i:], "x", "n") {
				return Parts{}, false
			}
			payEnd = i
			i += 7
			if i < len(t) && t[i] == "for" {
				if !loopBJ(t[i:], "y", "h") {
					return Parts{}, false
				}
				out.Grid = true
				i += 7
			}
			if i < len(t) {
				// A filter requires a plain payment.
				if t[i] != "if" || len(seps) != 0 {
					return Parts{}, false
				}
				filter = i + 1
			}
		case "if", "else", "and", "<", "<=", ">", ">=", "==", "!=":
			links[i] = int16(open)
			seps = append(seps, uint16(i))
		case "sum", "range", "in", "or", "not", "/", "=", "!":
			return Parts{}, false
		}
	}
	if open >= 0 || payEnd < 0 {
		return Parts{}, false
	}

	lo, hi := links.stripBJ(t, 0, payEnd)
	if lo == hi {
		return Parts{}, false
	}
	out.Then = t[lo:hi]
	if filter >= 0 {
		lo, hi = filter, len(t)
	} else if len(seps) == 0 {
		return out, true
	} else {
		// A conditional payment has exactly if, a comparison and else.
		if out.Grid || len(seps) != 3 {
			return Parts{}, false
		}
		a, b := int(seps[0]), int(seps[2])
		if t[a] != "if" || t[b] != "else" || a <= lo || b+1 >= hi ||
			int(links[a]) >= lo || int(links[b]) >= lo {
			return Parts{}, false
		}
		out.Then, out.Else = t[lo:a], t[b+1:hi]
		lo, hi = a+1, b
		seps = seps[1:2]
	}

	// Only comparisons alternating with top-level "and" may remain.
	if len(seps)%2 == 0 || (!out.Grid && len(seps) != 1) {
		return Parts{}, false
	}
	lo, hi = links.stripBJ(t, lo, hi)
	out.Checks = make([]Check, (len(seps)+1)/2)
	start := lo
	for k := range out.Checks {
		end := hi
		if 2*k+1 < len(seps) {
			end = int(seps[2*k+1])
			if t[end] != "and" || int(links[end]) >= lo {
				return Parts{}, false
			}
		}
		left, right := links.stripBJ(t, start, end)
		op := int(seps[2*k])
		if op <= left || op+1 >= right || int(links[op]) >= left {
			return Parts{}, false
		}
		switch t[op] {
		case "<", "<=", ">", ">=", "==":
		case "!=":
			if out.Grid {
				return Parts{}, false
			}
		default:
			return Parts{}, false
		}
		out.Checks[k] = Check{L: t[left:op], R: t[op+1 : right], Op: t[op]}
		start = end + 1
	}
	return out, true
}
