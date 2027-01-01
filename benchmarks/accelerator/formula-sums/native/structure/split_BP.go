package main

// The caller has already matched "for".
func clauseBP(t []string, variable, bound string) bool {
	return len(t) >= 7 && t[1] == variable && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

// Peel only pairs enclosing the entire slice. The returned parent is the
// opening token immediately outside the slice, or -1 at the top level.
func peelBP(t []string, link *[320]int16, lo, hi int, parent int16) (int, int, int16) {
	for lo < hi && t[lo] == "(" && int(link[lo]) == hi-1 {
		parent = int16(lo)
		lo++
		hi--
	}
	return lo, hi, parent
}

func splitBP(t []string) (Parts, bool) {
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

	// Openers form a linked stack with a -1 sentinel. On closing a pair,
	// replace its stack link with its partner. Each separator remembers
	// the exact opener containing it, so equal depths alone cannot fool us.
	var link, marks [320]int16
	var top int16 = -1
	var out Parts
	count, payEnd := 0, -1
	for i := 0; i < len(t); i++ {
		switch t[i] {
		case "(":
			link[i] = top
			top = int16(i)
		case ")":
			if top < 0 {
				return Parts{}, false
			}
			opener := top
			top = link[opener]
			link[opener] = int16(i)
		case "for":
			if top >= 0 || payEnd >= 0 || !clauseBP(t[i:], "x", "n") {
				return Parts{}, false
			}
			payEnd = i
			i += 7
			if i < len(t) && t[i] == "for" {
				if !clauseBP(t[i:], "y", "h") {
					return Parts{}, false
				}
				out.Grid = true
				i += 7
			}
			// A filter requires a plain payment. Visit its if next.
			if i < len(t) && (count != 0 || t[i] != "if") {
				return Parts{}, false
			}
			i--
		case "sum", "range", "in", "or", "not", "!", "=", "/":
			return Parts{}, false
		case "if", "else", "and", "<", "<=", ">", ">=", "==", "!=":
			link[i] = top
			marks[count] = int16(i)
			count++
		}
	}
	if top >= 0 || payEnd < 0 {
		return Parts{}, false
	}

	lo, hi, parent := peelBP(t, &link, 0, payEnd, -1)
	if lo == hi {
		return Parts{}, false
	}
	out.Then = t[lo:hi]
	if count == 0 {
		return out, true
	}

	at := int(marks[0])
	if count < 2 || t[at] != "if" {
		return Parts{}, false
	}
	left, right := at+1, len(t)
	if at < payEnd {
		// Ternary punctuation must be exactly if, comparison, else.
		if out.Grid || count != 3 {
			return Parts{}, false
		}
		right = int(marks[2])
		if t[right] != "else" || link[at] != parent || link[right] != parent ||
			at <= lo || right+1 >= hi {
			return Parts{}, false
		}
		out.Then, out.Else = t[lo:at], t[right+1:hi]
		count--
	} else {
		parent = -1
	}

	// The remaining markers must alternate: if, op, and, op, ...
	if count%2 != 0 || (!out.Grid && count != 2) {
		return Parts{}, false
	}
	left, right, parent = peelBP(t, &link, left, right, parent)
	out.Checks = make([]Check, count/2)
	for k := range out.Checks {
		op := int(marks[2*k+1])
		switch t[op] {
		case "if", "else", "and":
			return Parts{}, false
		case "!=":
			if out.Grid {
				return Parts{}, false
			}
		}
		stop := right
		if k+1 < len(out.Checks) {
			stop = int(marks[2*k+2])
			if t[stop] != "and" || link[stop] != parent {
				return Parts{}, false
			}
		}
		a, b, outer := peelBP(t, &link, left, stop, parent)
		if link[op] != outer || op <= a || op+1 >= b {
			return Parts{}, false
		}
		out.Checks[k] = Check{L: t[a:op], R: t[op+1 : b], Op: t[op]}
		left = stop + 1
	}
	return out, true
}
