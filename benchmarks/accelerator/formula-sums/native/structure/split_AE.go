package main

const (
	blockedAE = 1
	compareAE = 2
)

type layoutAE struct {
	after [320]uint16 // For each open parenthesis, one past its closing token.
	kind  [320]byte   // Zero denotes an arithmetic token or arithmetic group.
}

// Strip only groups enclosing the complete interval [lo, hi).
func (p *layoutAE) trimAE(lo, hi int) (int, int) {
	for lo < hi && int(p.after[lo]) == hi {
		lo++
		hi--
	}
	return lo, hi
}

// Skip balanced arithmetic without interpreting the operators. A group
// containing a keyword or comparison cannot be part of an arithmetic arm.
func (p *layoutAE) stopAE(lo, hi int) int {
	for lo < hi && p.kind[lo] == 0 {
		next := int(p.after[lo])
		if next == 0 {
			lo++
		} else if next <= hi {
			lo = next
		} else {
			break
		}
	}
	return lo
}

func clauseAE(t []string, variable, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == variable && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

func splitAE(t []string) (Parts, bool) {
	var p layoutAE
	if len(t) < 11 || len(t) > len(p.kind) {
		return Parts{}, false
	}
	// These words cannot occur in arithmetic. Mark their positions now
	// and require the surrounding slices to balance independently below.
	firstFor, otherwise, ands := -1, -1, 0
	top, lastSpecial := 0, -1
	for i, token := range t {
		switch token {
		case "(":
			// While open, this slot links to the previous open group.
			p.after[i] = uint16(top)
			top = i + 1
			continue
		case ")":
			if top == 0 {
				return Parts{}, false
			}
			open := top - 1
			top = int(p.after[open])
			p.after[open] = uint16(i + 1)
			p.kind[i] = blockedAE
			if lastSpecial > open {
				p.kind[open] = blockedAE
			}
			continue
		case "not", "or", "/", "!", "=", "":
			return Parts{}, false
		case "for":
			if firstFor < 0 {
				firstFor = i
			}
		case "else":
			otherwise = i
		case "and":
			ands++
		case "<", "<=", ">", ">=", "==", "!=":
			p.kind[i] = compareAE
			lastSpecial = i
			continue
		case "if", "in", "sum", "range":
			// Reserved for the outer syntax.
		default:
			continue
		}
		p.kind[i] = blockedAE
		lastSpecial = i
	}
	if top != 0 {
		return Parts{}, false
	}
	lo, hi := p.trimAE(0, len(t))
	if hi-lo < 11 || t[lo] != "sum" || int(p.after[lo+1]) != hi {
		return Parts{}, false
	}
	end := hi - 1 // Exclude the closing parenthesis of sum.
	if firstFor <= lo+2 || firstFor >= end || !clauseAE(t[firstFor:end], "x", "n") {
		return Parts{}, false
	}
	tail := firstFor + 7
	grid := tail < end && t[tail] == "for"
	if grid {
		if !clauseAE(t[tail:end], "y", "h") {
			return Parts{}, false
		}
		tail += 7
	}

	a, b := p.trimAE(lo+2, firstFor)
	sep := p.stopAE(a, b)
	if sep == a {
		return Parts{}, false
	}
	result := Parts{Then: t[a:sep:sep], Grid: grid}
	var from, to int
	if sep < b {
		if grid || tail != end || t[sep] != "if" ||
			otherwise <= sep+1 || otherwise+1 >= b || p.stopAE(otherwise+1, b) != b {
			return Parts{}, false
		}
		result.Else = t[otherwise+1 : b : b]
		from, to = sep+1, otherwise
	} else if tail < end {
		if t[tail] != "if" {
			return Parts{}, false
		}
		from, to = tail+1, end
	} else {
		return result, true
	}

	from, to = p.trimAE(from, to)
	if (!grid && ands != 0) || to-from < 3+4*ands {
		return Parts{}, false
	}
	result.Checks = make([]Check, ands+1)
	for i := range result.Checks {
		limit := to
		if i < ands {
			// All conjunctions must appear at the same depth after trim.
			limit = from
			for limit < to && t[limit] != "and" {
				if next := int(p.after[limit]); next != 0 {
					limit = next
				} else {
					limit++
				}
			}
			if limit >= to {
				return Parts{}, false
			}
		}
		left, right := p.trimAE(from, limit)
		op := p.stopAE(left, right)
		if op == left || op+1 >= right || p.kind[op] != compareAE ||
			(grid && t[op] == "!=") || p.stopAE(op+1, right) != right {
			return Parts{}, false
		}
		result.Checks[i] = Check{L: t[left:op:op], Op: t[op], R: t[op+1 : right : right]}
		from = limit + 1
	}
	return result, true
}
