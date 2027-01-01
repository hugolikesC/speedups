package main

const maxTokensAN = 320

// An opening parenthesis points to its mate. A separator points to the
// closing parenthesis of its enclosing group. Equal owners at a split
// keep both arithmetic operands balanced without scanning them again.
type endsAN [maxTokensAN]uint16

func (end *endsAN) stripAN(t []string, lo, hi, owner int) (int, int, int) {
	for lo < hi && t[lo] == "(" && int(end[lo]) == hi-1 {
		lo++
		hi--
		owner = hi
	}
	return lo, hi, owner
}

func clauseAN(t []string, name, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == name && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

func splitAN(t []string) (Parts, bool) {
	n := len(t)
	if n < 11 || n > maxTokensAN {
		return Parts{}, false
	}
	var end endsAN
	var marks [maxTokensAN]uint16
	first := len(marks)                  // Fill from the end to keep source order.
	outer, loop, test, alt := n, n, n, n // n denotes a missing token.
	headers := 0

	// Walk backwards. The closing parentheses themselves form the stack.
	// Every token forbidden in arithmetic is either rejected or accounted
	// for here. Arithmetic syntax is left to the next stage.
	for i := n - 1; i >= 0; i-- {
		switch t[i] {
		case ")":
			end[i] = uint16(outer)
			outer = i
			continue
		case "(":
			if outer == n {
				return Parts{}, false
			}
			end[i] = uint16(outer)
			outer = int(end[outer])
			continue
		case "or", "not", "/", "!", "=":
			return Parts{}, false
		case "sum", "range", "in":
			headers++
			continue
		case "for":
			headers++
			loop = i
		case "if":
			if test != n {
				return Parts{}, false
			}
			test = i
		case "else":
			if alt != n {
				return Parts{}, false
			}
			alt = i
		case "and", "<", "<=", "==", "!=", ">=", ">":
			first--
			marks[first] = uint16(i)
		default:
			continue
		}
		end[i] = uint16(outer)
	}
	if outer != n {
		return Parts{}, false
	}

	cuts := marks[first:]
	start, stop, _ := end.stripAN(t, 0, n, n)
	last := stop - 1
	if stop-start < 11 || t[start] != "sum" || t[start+1] != "(" ||
		int(end[start+1]) != last || loop <= start+2 || loop >= last ||
		int(end[loop]) != last || !clauseAN(t[loop:last], "x", "n") {
		return Parts{}, false
	}
	pos := loop + 7
	grid := pos < last && t[pos] == "for"
	if grid {
		if !clauseAN(t[pos:last], "y", "h") {
			return Parts{}, false
		}
		pos += 7
		headers -= 3
	}
	// Exactly one sum plus for, in and range per verified clause.
	if headers != 4 {
		return Parts{}, false
	}

	lo, hi, owner := end.stripAN(t, start+2, loop, last)
	if lo >= hi {
		return Parts{}, false
	}
	out := Parts{Grid: grid, Then: t[lo:hi]}
	switch {
	case alt != n:
		if grid || pos != last || test <= lo || test >= alt || alt+1 >= hi ||
			int(end[test]) != owner || int(end[alt]) != owner {
			return Parts{}, false
		}
		out.Then, out.Else = t[lo:test], t[alt+1:hi]
		lo, hi = test+1, alt
	case test != n:
		if test != pos || int(end[test]) != last {
			return Parts{}, false
		}
		lo, hi, owner = test+1, last, last
	default:
		if pos != last || len(cuts) != 0 {
			return Parts{}, false
		}
		return out, true
	}

	// Operators alternate with "and" in source order. Only the entire
	// condition and individual comparisons may introduce new owners.
	if len(cuts)%2 == 0 || (!grid && len(cuts) != 1) {
		return Parts{}, false
	}
	lo, hi, owner = end.stripAN(t, lo, hi, owner)
	// Even the shortest condition needs an operand between each pair
	// of markers and one on either end. Bound the allocation up front.
	if hi-lo < 2*len(cuts)+1 || int(cuts[0]) <= lo || int(cuts[len(cuts)-1])+1 >= hi {
		return Parts{}, false
	}
	out.Checks = make([]Check, len(cuts)/2+1)
	for i := range out.Checks {
		op, limit := int(cuts[2*i]), hi
		if 2*i+1 < len(cuts) {
			limit = int(cuts[2*i+1])
			if t[limit] != "and" || int(end[limit]) != owner {
				return Parts{}, false
			}
		}
		left, right, parent := end.stripAN(t, lo, limit, owner)
		if op <= left || op+1 >= right || int(end[op]) != parent ||
			t[op] == "and" || (grid && t[op] == "!=") {
			return Parts{}, false
		}
		out.Checks[i] = Check{L: t[left:op], R: t[op+1 : right], Op: t[op]}
		lo = limit + 1
	}
	return out, true
}
