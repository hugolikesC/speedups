package main

type markBT struct {
	pos, depth int16
}

func loopBT(t []string, name, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == name && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

// Only an opener has a positive closing index. A pair around just one
// operand must survive, even when both ends of the slice are parentheses.
func trimBT(close *[320]int16, lo, hi int) (int, int) {
	for hi-lo >= 2 && int(close[lo]) == hi-1 {
		lo++
		hi--
	}
	return lo, hi
}

func splitBT(t []string) (Parts, bool) {
	wrap := 0
	for wrap < len(t) && t[wrap] == "(" {
		wrap++
	}
	if len(t) > 320 || len(t) < 2*wrap+11 || t[wrap] != "sum" || t[wrap+1] != "(" {
		return Parts{}, false
	}
	end := len(t) - wrap - 1
	for _, token := range t[end:] {
		if token != ")" {
			return Parts{}, false
		}
	}
	t = t[wrap+2 : end]

	// Scan once. Only potential delimiters need bookkeeping. The opening
	// indices form a stack in close until their matching ')' replaces the link.
	var close [320]int16
	// Adjacent markers always have at least one arithmetic token between them.
	var marks [160]markBT
	var depth int16
	top := int16(-1)
	count, pay, filter := 0, -1, -1
	grid := false
	for i := 0; i < len(t); i++ {
		s := t[i]
		// No reserved word is a single letter or longer than "range".
		if len(s) > 5 || len(s) == 1 && s[0] >= 'A' {
			continue
		}
		switch s {
		case "(":
			close[i], top = top, int16(i)
			depth++
		case ")":
			if top < 0 {
				return Parts{}, false
			}
			top, close[top] = close[top], int16(i)
			depth--
		case "for":
			// No arithmetic position admits "for", even inside parentheses.
			if pay != -1 || depth != 0 || !loopBT(t[i:], "x", "n") {
				return Parts{}, false
			}
			pay = i
			i += 7
			if i < len(t) && t[i] == "for" {
				if !loopBT(t[i:], "y", "h") {
					return Parts{}, false
				}
				grid = true
				i += 7
			}
			if i < len(t) {
				if t[i] != "if" {
					return Parts{}, false
				}
				filter = i + 1
			}
		case "sum", "range", "in", "or", "not", "/", "=", "!":
			return Parts{}, false
		case "if", "else", "and", "<", "<=", ">", ">=", "==", "!=":
			if count == len(marks) {
				return Parts{}, false
			}
			marks[count] = markBT{int16(i), depth}
			count++
		}
	}
	if pay < 1 || depth != 0 {
		return Parts{}, false
	}
	a, b := trimBT(&close, 0, pay)
	if a == b {
		return Parts{}, false
	}
	p := Parts{Then: t[a:b], Grid: grid}
	m := marks[:count]
	base := 0
	end = len(t)
	if filter < 0 {
		if count == 0 {
			return p, true
		}
		// A conditional payment has exactly three special tokens. The arms
		// stay as written, including any parentheses confined to one arm.
		if grid || count != 3 {
			return Parts{}, false
		}
		at, alt := int(m[0].pos), int(m[2].pos)
		if t[at] != "if" || t[alt] != "else" || int(m[0].depth) != a || int(m[2].depth) != a ||
			at <= a || alt+1 >= b {
			return Parts{}, false
		}
		p.Then, p.Else = t[a:at], t[alt+1:b]
		filter, end, base = at+1, alt, a
		m = m[1:2]
	} else if count == 0 || int(m[0].pos) < filter {
		return Parts{}, false
	}

	// The remaining markers must alternate comparison and conjunction.
	// They split balanced slices only at the depth exposed by trimming.
	if len(m)%2 == 0 || !grid && len(m) > 1 {
		return Parts{}, false
	}
	lo, hi := trimBT(&close, filter, end)
	base += lo - filter
	for j := 0; j < len(m); j += 2 {
		stop := hi
		if j+1 < len(m) {
			stop = int(m[j+1].pos)
			if t[stop] != "and" || int(m[j+1].depth) != base {
				return Parts{}, false
			}
		}
		left, right := trimBT(&close, lo, stop)
		op := int(m[j].pos)
		if op <= left || op+1 >= right || int(m[j].depth) != base+left-lo {
			return Parts{}, false
		}
		switch t[op] {
		case "<", "<=", "==", ">=", ">":
		case "!=":
			if grid {
				return Parts{}, false
			}
		default:
			return Parts{}, false
		}
		if j == 0 {
			p.Checks = make([]Check, (len(m)+1)/2)
		}
		p.Checks[j/2] = Check{L: t[left:op], R: t[op+1 : right], Op: t[op]}
		lo = stop + 1
	}
	return p, true
}
