package main

// loopBQ checks the seven fixed tokens at the beginning of one clause.
func loopBQ(t []string, index, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == index && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

// unwrapBQ strips the common enclosing pairs in one pass. After peeling
// candidate pairs from the edges, the lowest interior depth tells how
// many really span the slice. In (x) < (y), for example, it reaches zero.
// Every arithmetic fragment is checked separately for balance.
func unwrapBQ(t []string) []string {
	k := 0
	for k < len(t)/2 && t[k] == "(" && t[len(t)-1-k] == ")" {
		k++
	}
	if k == 0 {
		return t
	}
	depth := k
	for _, s := range t[k : len(t)-k] {
		switch s {
		case "(":
			depth++
		case ")":
			depth--
			if depth == 0 {
				return t
			}
			if depth < k {
				k = depth
			}
		}
	}
	return t[k : len(t)-k]
}

// endBQ finds the end of a nonempty arithmetic fragment. An if or a
// comparison may terminate it at depth zero. The caller checks which
// delimiter is legal there. All other tokens are already lexed.
func endBQ(t []string) int {
	depth := 0
	for i, s := range t {
		switch s {
		case "(":
			depth++
		case ")":
			depth--
			if depth < 0 {
				return -1
			}
		case "if", "<", "<=", "==", "!=", ">", ">=":
			if depth != 0 || i == 0 {
				return -1
			}
			return i
		case "", "/", "=", "!", "sum", "range", "for", "else", "in", "and", "or", "not":
			return -1
		}
	}
	if depth != 0 || len(t) == 0 {
		return -1
	}
	return len(t)
}

func checksBQ(t []string, grid bool) ([]Check, bool) {
	t = unwrapBQ(t)
	// At least three tokens per comparison plus one per separator.
	// A nested and would leave unbalanced operands on the two sides.
	var ends [80]uint16
	n := 0
	if grid {
		for i, s := range t {
			if s == "and" {
				if n == len(ends)-1 {
					return nil, false
				}
				ends[n] = uint16(i)
				n++
			}
		}
	}
	ends[n] = uint16(len(t))
	var out []Check
	start := 0
	for i, stop := range ends[:n+1] {
		cmp := t[start:stop]
		start = int(stop) + 1
		if n != 0 {
			cmp = unwrapBQ(cmp)
		}
		j := endBQ(cmp)
		if j < 0 || j == len(cmp) || cmp[j] == "if" || (grid && cmp[j] == "!=") {
			return nil, false
		}
		right := cmp[j+1:]
		if endBQ(right) != len(right) {
			return nil, false
		}
		if i == 0 {
			out = make([]Check, n+1)
		}
		out[i] = Check{L: cmp[:j], Op: cmp[j], R: right}
	}
	return out, true
}

func splitBQ(t []string) (Parts, bool) {
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}

	// Without a filter, the last loop is at a fixed offset from the end.
	// Otherwise the first for must be the x clause, even for a conditional pay.
	body := t[2 : len(t)-1]
	k := len(body) - 7
	if body[k] != "for" {
		k = 0
		for k < len(body) && body[k] != "for" {
			k++
		}
	} else if body[k+1] == "y" {
		k -= 7
	}
	if k < 1 || !loopBQ(body[k:], "x", "n") {
		return Parts{}, false
	}
	pay, tail := unwrapBQ(body[:k]), body[k+7:]
	grid := len(tail) > 0 && tail[0] == "for"
	if grid {
		if !loopBQ(tail, "y", "h") {
			return Parts{}, false
		}
		tail = tail[7:]
	}

	j := endBQ(pay)
	if j < 0 {
		return Parts{}, false
	}
	p := Parts{Then: pay[:j], Grid: grid}
	var cond []string
	switch {
	case j < len(pay):
		if pay[j] != "if" || grid || len(tail) != 0 {
			return Parts{}, false
		}
		e := len(pay) - 1
		for e > j && pay[e] != "else" {
			e--
		}
		if e <= j+1 {
			return Parts{}, false
		}
		cond, p.Else = pay[j+1:e], pay[e+1:]
		if endBQ(p.Else) != len(p.Else) {
			return Parts{}, false
		}
	case len(tail) == 0:
		return p, true
	case tail[0] == "if":
		cond = tail[1:]
	default:
		return Parts{}, false
	}
	var ok bool
	p.Checks, ok = checksBQ(cond, grid)
	if !ok {
		return Parts{}, false
	}
	return p, true
}
