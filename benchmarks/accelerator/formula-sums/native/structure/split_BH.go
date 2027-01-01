package main

// A separator belongs to its innermost opening parenthesis (index + 1).
// Zero denotes the top level. This distinguishes an enclosing pair from
// separate pairs at the two ends of a comparison.
type cutBH struct {
	at, owner uint16
}

type parserBH struct {
	end  [320]uint16
	cuts [160]cutBH
}

// Scan one payment or filter. A top-level "for" ends the payment. The
// caller requires a filter to consume all its tokens. An opening stores
// the preceding open until its matching close supplies the exclusive end.
func (p *parserBH) scanBH(t []string) (int, []cutBH) {
	var owner uint16
	count := 0
	for i, s := range t {
		switch s {
		case "(":
			p.end[i] = owner
			owner = uint16(i + 1)
		case ")":
			if owner == 0 {
				return -1, nil
			}
			open := owner - 1
			owner, p.end[open] = p.end[open], uint16(i+1)
		case "for":
			if owner != 0 {
				return -1, nil
			}
			return i, p.cuts[:count]
		case "if", "else", "and", "<", "<=", ">", ">=", "==", "!=":
			// Even a chain of one-token operands needs more operands
			// than separators, so 320 tokens cannot need 160 cuts.
			if count == len(p.cuts) {
				return -1, nil
			}
			p.cuts[count] = cutBH{uint16(i), owner}
			count++
		case "sum", "range", "in", "or", "not", "/", "=", "!":
			return -1, nil
		}
	}
	if owner != 0 {
		return -1, nil
	}
	return len(t), p.cuts[:count]
}

func (p *parserBH) stripBH(t []string, lo, hi int, owner uint16) (int, int, uint16) {
	for lo < hi && t[lo] == "(" && int(p.end[lo]) == hi {
		lo++
		hi--
		owner = uint16(lo)
	}
	return lo, hi, owner
}

func clauseBH(t []string, axis, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == axis && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

// Each separator must belong to the interval that contains it. Because
// the whole interval balances, both adjacent arithmetic slices then do too.
func (p *parserBH) checksBH(t []string, lo, hi int, owner uint16, cuts []cutBH, grid bool) ([]Check, bool) {
	if len(cuts)%2 == 0 || (!grid && len(cuts) != 1) {
		return nil, false
	}
	if len(cuts) > 1 {
		lo, hi, owner = p.stripBH(t, lo, hi, owner)
	}
	checks := make([]Check, len(cuts)/2+1)
	for i := range checks {
		stop := hi
		if 2*i+1 < len(cuts) {
			join := cuts[2*i+1]
			stop = int(join.at)
			if join.owner != owner || t[stop] != "and" {
				return nil, false
			}
		}
		left, right, inner := p.stripBH(t, lo, stop, owner)
		cmp := cuts[2*i]
		at := int(cmp.at)
		if cmp.owner != inner || at <= left || at+1 >= right {
			return nil, false
		}
		op := t[at]
		switch op {
		case "<", "<=", ">", ">=", "==":
		case "!=":
			if grid {
				return nil, false
			}
		default:
			return nil, false
		}
		checks[i] = Check{L: t[left:at], Op: op, R: t[at+1 : right]}
		lo = stop + 1
	}
	return checks, true
}

func splitBH(t []string) (Parts, bool) {
	// Any leading opening must enclose the entire sum. The interior
	// still has to match a complete sum with no trailing tokens.
	for len(t) >= 2 && t[0] == "(" && t[len(t)-1] == ")" {
		t = t[1 : len(t)-1]
	}
	if len(t) < 11 || len(t) > 320 || t[0] != "sum" || t[1] != "(" || t[len(t)-1] != ")" {
		return Parts{}, false
	}
	body := t[2 : len(t)-1]
	var p parserBH
	end, cuts := p.scanBH(body)
	if end <= 0 || !clauseBH(body[end:], "x", "n") {
		return Parts{}, false
	}
	rest := body[end+7:]
	grid := clauseBH(rest, "y", "h")
	if grid {
		rest = rest[7:]
	}
	lo, hi, owner := p.stripBH(body, 0, end, 0)
	if lo >= hi {
		return Parts{}, false
	}
	if len(cuts) != 0 {
		// The three separators are if, the comparison operator and else.
		// Keep any parentheses belonging to the two arithmetic arms.
		if grid || len(rest) != 0 || len(cuts) != 3 {
			return Parts{}, false
		}
		a, b := int(cuts[0].at), int(cuts[2].at)
		if cuts[0].owner != owner || cuts[2].owner != owner ||
			body[a] != "if" || body[b] != "else" || a <= lo || b+1 >= hi {
			return Parts{}, false
		}
		checks, ok := p.checksBH(body, a+1, b, owner, cuts[1:2], false)
		if !ok {
			return Parts{}, false
		}
		return Parts{Then: body[lo:a], Else: body[b+1 : hi], Checks: checks}, true
	}
	result := Parts{Then: body[lo:hi], Grid: grid}
	if len(rest) == 0 {
		return result, true
	}
	if rest[0] != "if" {
		return Parts{}, false
	}
	filter := rest[1:]
	n, marks := p.scanBH(filter)
	if n != len(filter) {
		return Parts{}, false
	}
	checks, ok := p.checksBH(filter, 0, n, 0, marks, grid)
	if !ok {
		return Parts{}, false
	}
	result.Checks = checks
	return result, true
}
