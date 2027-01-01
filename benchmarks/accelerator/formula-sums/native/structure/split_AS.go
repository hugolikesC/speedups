package main

const maxTokensAS = 320

const (
	choiceAS uint8 = 1 << iota
	commonOpAS
	unequalAS
)

// fieldAS checks one arithmetic field. Only the indicated separators may
// end it, and only at depth zero. Operator placement is left to arithmetic.
func fieldAS(t []string, allowed uint8) int {
	depth := 0
	for i, s := range t {
		var flag uint8
		switch s {
		case "(":
			depth++
			continue
		case ")":
			if depth == 0 {
				return -1
			}
			depth--
			continue
		case "if":
			flag = choiceAS
		case "<", "<=", "==", ">", ">=":
			flag = commonOpAS
		case "!=":
			flag = unequalAS
		case "sum", "range", "for", "else", "in", "and", "or", "not", "/", "=", "!", "":
			return -1
		default:
			continue
		}
		if depth != 0 || allowed&flag == 0 {
			return -1
		}
		return i
	}
	if depth != 0 {
		return -1
	}
	return len(t)
}

// Only the leading opens that stay live until the trailing closes
// enclose the whole field. Find that minimum depth in one pass.
// fieldAS still checks the balance of every resulting arithmetic slice.
func peelAS(t []string) []string {
	n := len(t)
	k := 0
	for k < n/2 && t[k] == "(" && t[n-1-k] == ")" {
		k++
	}
	if k == 0 {
		return t
	}
	depth, pairs := k, k
	for _, s := range t[k : n-k] {
		switch s {
		case "(":
			depth++
		case ")":
			depth--
			if depth == 0 {
				return t
			}
			pairs = min(pairs, depth)
		}
	}
	return t[pairs : n-pairs]
}

// A reserved word cannot occur inside arithmetic. Splitting at it even
// when nested leaves unbalanced fields, rejected by fieldAS.
func findAS(t []string, word string) int {
	for i, s := range t {
		if s == word {
			return i
		}
	}
	return len(t)
}

func clauseAS(t []string, name, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == name && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

func checksAS(t []string, grid bool) []Check {
	t = peelAS(t)
	// Each comparison takes at least three tokens plus a separator.
	var ends [maxTokensAS / 4]uint16
	separators := 0
	allowed := commonOpAS | unequalAS
	if grid {
		allowed = commonOpAS
		for i, s := range t {
			if s == "and" {
				if separators == len(ends)-1 {
					return nil
				}
				ends[separators] = uint16(i)
				separators++
			}
		}
	}
	if len(t) < 4*separators+3 {
		return nil
	}
	ends[separators] = uint16(len(t))
	checks := make([]Check, separators+1)
	start := 0
	for i, end := range ends[:separators+1] {
		c := t[start:end]
		if separators > 0 {
			c = peelAS(c)
		}
		j := fieldAS(c, allowed)
		if j < 1 || j+1 >= len(c) || fieldAS(c[j+1:], 0) != len(c)-j-1 {
			return nil
		}
		checks[i] = Check{L: c[:j], Op: c[j], R: c[j+1:]}
		start = int(end) + 1
	}
	return checks
}

func splitAS(t []string) (Parts, bool) {
	if len(t) > maxTokensAS {
		return Parts{}, false
	}
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	t = t[2 : len(t)-1]
	k := findAS(t, "for")
	if !clauseAS(t[k:], "x", "n") {
		return Parts{}, false
	}
	pay, tail := peelAS(t[:k]), t[k+7:]
	grid := len(tail) != 0 && tail[0] == "for"
	if grid {
		if !clauseAS(tail, "y", "h") {
			return Parts{}, false
		}
		tail = tail[7:]
	}

	var allowed uint8
	if !grid && len(tail) == 0 {
		allowed = choiceAS
	}
	i := fieldAS(pay, allowed)
	if i < 1 {
		return Parts{}, false
	}
	p := Parts{Then: pay[:i], Grid: grid}
	var cond []string
	if i < len(pay) {
		body := pay[i+1:]
		j := findAS(body, "else")
		if j < 3 || j+1 >= len(body) {
			return Parts{}, false
		}
		cond, p.Else = body[:j], body[j+1:]
		if fieldAS(p.Else, 0) != len(p.Else) {
			return Parts{}, false
		}
	} else if len(tail) == 0 {
		return p, true
	} else if tail[0] == "if" {
		cond = tail[1:]
	} else {
		return Parts{}, false
	}
	p.Checks = checksAS(cond, grid)
	if p.Checks == nil {
		return Parts{}, false
	}
	return p, true
}
