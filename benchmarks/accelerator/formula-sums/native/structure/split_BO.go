package main

type boundsBO struct {
	after [320]uint16 // token after the matching ')' for each '('
	stop  [321]uint16 // end of maximal balanced arithmetic starting here
}

// Work backwards so that the end of an arithmetic suffix is already known.
// A parenthesized group can join that suffix only if its whole interior
// is arithmetic. An empty interior is allowed, as in x + ().
func (p *boundsBO) indexBO(t []string) (loop, alt, joins int, ok bool) {
	loop, alt = -1, -1
	p.stop[len(t)] = uint16(len(t))
	var top uint16
	for i := len(t) - 1; i >= 0; i-- {
		end := uint16(i)
		switch t[i] {
		case ")":
			// Temporarily link unmatched closing parentheses in after.
			p.after[i], top = top, uint16(i+1)
		case "(":
			if top == 0 {
				return
			}
			right := top - 1
			p.after[i] = top
			if p.stop[i+1] == right {
				end = p.stop[top]
			}
			top, p.after[right] = p.after[right], 0
		case "for":
			loop = i
		case "else":
			alt = i
		case "and":
			joins++
		case "or", "not", "/", "!", "=":
			return
		case "sum", "range", "if", "in", "<", "<=", ">", ">=", "==", "!=":
			// Structural tokens stop arithmetic even inside parentheses.
		default:
			end = p.stop[i+1]
		}
		p.stop[i] = end
	}
	ok = top == 0
	return
}

// Only call this at a boundary where enclosing pairs may be removed.
func (p *boundsBO) stripBO(lo, hi int) (int, int) {
	for lo < hi && int(p.after[lo]) == hi {
		lo++
		hi--
	}
	return lo, hi
}

func clauseBO(t []string, name, size string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == name && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == size && t[6] == ")"
}

func (p *boundsBO) checksBO(t []string, lo, hi int, grid bool, joins int) ([]Check, bool) {
	lo, hi = p.stripBO(lo, hi)
	// The shortest comparison takes three tokens, plus one per join.
	if (!grid && joins != 0) || hi-lo < 3+4*joins {
		return nil, false
	}
	checks := make([]Check, joins+1)
	for j := range checks {
		end := hi
		if j < joins {
			// Every 'and' must be visible at this level. A nested
			// conjunction leaves too few separators and fails here.
			end = lo
			for end < hi && t[end] != "and" {
				if next := int(p.after[end]); next != 0 {
					end = next
				} else {
					end++
				}
			}
			if end >= hi {
				return nil, false
			}
		}
		left, right := p.stripBO(lo, end)
		op := int(p.stop[left])
		if op <= left || op+1 >= right || int(p.stop[op+1]) != right {
			return nil, false
		}
		switch t[op] {
		case "<", "<=", ">", ">=", "==":
		case "!=":
			if grid {
				return nil, false
			}
		default:
			return nil, false
		}
		checks[j] = Check{L: t[left:op:op], Op: t[op], R: t[op+1 : right : right]}
		lo = end + 1
	}
	return checks, true
}

func splitBO(t []string) (Parts, bool) {
	if len(t) < 11 || len(t) > 320 {
		return Parts{}, false
	}
	var p boundsBO
	loop, alt, joins, ok := p.indexBO(t)
	if !ok {
		return Parts{}, false
	}
	lo, hi := p.stripBO(0, len(t))
	if hi-lo < 11 || t[lo] != "sum" || int(p.after[lo+1]) != hi {
		return Parts{}, false
	}
	hi-- // exclude the sum's closing parenthesis
	// The first 'for' cannot belong to an arithmetic operand.
	if loop <= lo+2 || loop >= hi || !clauseBO(t[loop:hi], "x", "n") {
		return Parts{}, false
	}
	next := loop + 7
	grid := next < hi && t[next] == "for"
	if grid {
		if !clauseBO(t[next:hi], "y", "h") {
			return Parts{}, false
		}
		next += 7
	}

	start, end := p.stripBO(lo+2, loop)
	cut := int(p.stop[start])
	if cut <= start || cut > end {
		return Parts{}, false
	}
	// Bound each view so an append cannot overwrite the next field.
	result := Parts{Then: t[start:cut:cut], Grid: grid}
	if cut < end {
		if grid || next != hi || t[cut] != "if" || alt <= cut+1 || alt+1 >= end ||
			int(p.stop[alt+1]) != end {
			return Parts{}, false
		}
		result.Else = t[alt+1 : end : end]
		result.Checks, ok = p.checksBO(t, cut+1, alt, false, joins)
	} else if next < hi {
		if t[next] != "if" {
			return Parts{}, false
		}
		result.Checks, ok = p.checksBO(t, next+1, hi, grid, joins)
	}
	if !ok {
		return Parts{}, false
	}
	return result, true
}
