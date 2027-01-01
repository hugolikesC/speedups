package main

// peelBY removes only pairs enclosing the whole slice. Start with the
// matching runs at its ends. The lowest depth between them gives the
// number that really enclose everything, even for ((x) + (y)).
func peelBY(t []string) []string {
	n := len(t)
	k := 0
	for k < n/2 && t[k] == "(" && t[n-1-k] == ")" {
		k++
	}
	if k == 0 {
		return t
	}
	depth, outer := k, k
	for _, w := range t[k : n-k] {
		switch w {
		case "(":
			depth++
		case ")":
			depth--
			outer = min(outer, depth)
		}
	}
	if outer < 0 || depth != k {
		return nil
	}
	return t[outer : n-outer]
}

// arithmeticBY returns the length of a nonempty balanced arithmetic prefix,
// or -1 on failure. The caller decides which delimiter, if any, can follow.
func arithmeticBY(t []string) int {
	end, depth := len(t), 0
scan:
	for i, w := range t {
		switch w {
		case "(":
			depth++
		case ")":
			if depth == 0 {
				return -1
			}
			depth--
		case "sum", "range", "for", "if", "else", "in", "and", "or", "not",
			"/", "!", "=", "<", "<=", ">", ">=", "==", "!=":
			end = i
			break scan
		}
	}
	if depth != 0 || end == 0 {
		return -1
	}
	return end
}

// Keywords never occur in arithmetic. We can cut at their first occurrence
// and enforce depth zero by checking the balance of each piece separately.
func indexBY(t []string, word string) int {
	for i, w := range t {
		if w == word {
			return i
		}
	}
	return len(t)
}

func checksBY(t []string, grid bool) ([]Check, bool) {
	count := 1
	if grid {
		t = peelBY(t)
		for _, w := range t {
			if w == "and" {
				count++
			}
		}
	}
	if len(t) < 4*count-1 {
		return nil, false
	}
	// Allocate exactly once for a single comparison or a flat conjunction.
	checks := make([]Check, count)
	for i := range checks {
		part := t
		if i+1 < count {
			j := indexBY(t, "and")
			part, t = t[:j], t[j+1:]
		}
		part = peelBY(part)
		k := arithmeticBY(part)
		if k < 0 || k >= len(part)-1 {
			return nil, false
		}
		switch part[k] {
		case "<", "<=", "==", ">=", ">":
		case "!=":
			if grid {
				return nil, false
			}
		default:
			return nil, false
		}
		right := part[k+1:]
		if arithmeticBY(right) != len(right) {
			return nil, false
		}
		checks[i] = Check{L: part[:k], Op: part[k], R: right}
	}
	return checks, true
}

func loopBY(t []string, name, size string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == name && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == size && t[6] == ")"
}

func splitBY(t []string) (Parts, bool) {
	// The interior must itself parse as exactly one complete sum.
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	body := t[2 : len(t)-1]
	j := indexBY(body, "for")
	if !loopBY(body[j:], "x", "n") {
		return Parts{}, false
	}
	pay, tail := peelBY(body[:j]), body[j+7:]
	k := arithmeticBY(pay)
	if k < 0 {
		return Parts{}, false
	}
	out := Parts{Then: pay[:k]}
	var condition []string
	if k < len(pay) {
		if pay[k] != "if" || len(tail) != 0 {
			return Parts{}, false
		}
		rest := pay[k+1:]
		e := indexBY(rest, "else")
		if e == len(rest) {
			return Parts{}, false
		}
		condition, out.Else = rest[:e], rest[e+1:]
		if arithmeticBY(out.Else) != len(out.Else) {
			return Parts{}, false
		}
	} else {
		if loopBY(tail, "y", "h") {
			out.Grid = true
			tail = tail[7:]
		}
		if len(tail) == 0 {
			return out, true
		}
		if tail[0] != "if" {
			return Parts{}, false
		}
		condition = tail[1:]
	}
	var ok bool
	out.Checks, ok = checksBY(condition, out.Grid)
	if !ok {
		return Parts{}, false
	}
	return out, true
}
