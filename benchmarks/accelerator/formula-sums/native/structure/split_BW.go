package main

// At each token boundary, close names the innermost enclosing ')' and
// next names the next keyword or comparison. len(t) is the sentinel.
// Equal close indices at the two ends imply a balanced span, even when
// several sibling groups occur at the same depth.
type layoutBW struct {
	t           []string
	close, next [321]uint16
	comparisons int
}

func (p *layoutBW) stripBW(a, b int) (int, int) {
	for a+1 < b && p.t[a] == "(" && int(p.close[a+1]) == b-1 {
		a++
		b--
	}
	return a, b
}

func (p *layoutBW) arithmeticBW(a, b int) bool {
	return a < b && p.close[a] == p.close[b] && int(p.next[a]) >= b
}

func clauseBW(t []string, index, bound string) bool {
	return len(t) >= 7 && t[0] == "for" && t[1] == index && t[2] == "in" &&
		t[3] == "range" && t[4] == "(" && t[5] == bound && t[6] == ")"
}

func (p *layoutBW) checksBW(a, b int, grid bool) ([]Check, bool) {
	if p.comparisons == 0 || !grid && p.comparisons != 1 {
		return nil, false
	}
	a, b = p.stripBW(a, b)
	var checks []Check
	for {
		op := int(p.next[a])
		if op >= b {
			return nil, false
		}
		switch p.t[op] {
		case "<", "<=", ">", ">=", "==":
		case "!=":
			if grid {
				return nil, false
			}
		default:
			return nil, false
		}

		// A nested 'and' would split an open group. Check the identity
		// of the enclosing pair before stripping this comparison alone.
		end := min(b, int(p.next[op+1]))
		if end < b && (!grid || p.t[end] != "and" || p.close[end] != p.close[a]) {
			return nil, false
		}
		l, r := p.stripBW(a, end)
		if !p.arithmeticBW(l, op) || !p.arithmeticBW(op+1, r) {
			return nil, false
		}
		if checks == nil {
			checks = make([]Check, 0, p.comparisons)
		}
		checks = append(checks, Check{L: p.t[l:op], Op: p.t[op], R: p.t[op+1 : r]})
		if end == b {
			return checks, true
		}
		a = end + 1
	}
}

func splitBW(t []string) (Parts, bool) {
	n := len(t)
	if n < 11 || n > 320 {
		return Parts{}, false
	}
	p := layoutBW{t: t}
	loop, other := n, n
	close, next := uint16(n), uint16(n)
	p.close[n], p.next[n] = close, next
	// Walk backwards so the close table doubles as the parenthesis
	// stack. The marker table lets us check arithmetic spans in O(1).
	for i := n - 1; i >= 0; i-- {
		switch t[i] {
		case ")":
			close = uint16(i)
		case "(":
			if int(close) == n {
				return Parts{}, false
			}
			close = p.close[close+1]
		case "for":
			loop, next = i, uint16(i)
		case "else":
			other, next = i, uint16(i)
		case "<", "<=", ">", ">=", "==", "!=":
			p.comparisons++
			next = uint16(i)
		case "if", "and", "in", "sum", "range":
			next = uint16(i)
		case "not", "or", "!", "=", "/":
			return Parts{}, false
		}
		p.close[i], p.next[i] = close, next
	}
	if int(close) != n {
		return Parts{}, false
	}

	a, b := p.stripBW(0, n)
	if b-a < 11 || t[a] != "sum" || t[a+1] != "(" || int(p.close[a+2]) != b-1 {
		return Parts{}, false
	}
	a, b = a+2, b-1
	if loop <= a || loop >= b || p.close[loop] != p.close[a] || !clauseBW(t[loop:b], "x", "n") {
		return Parts{}, false
	}
	var out Parts
	pos := loop + 7
	if pos < b && t[pos] == "for" {
		if !clauseBW(t[pos:b], "y", "h") {
			return Parts{}, false
		}
		out.Grid = true
		pos += 7
	}

	l, r := p.stripBW(a, loop)
	mark := int(p.next[l])
	if mark < r {
		// Only a conditional payment can contain a marker. Keep both
		// arithmetic arms intact and reuse the filter reader below.
		if t[mark] != "if" || out.Grid || pos != b || other <= mark || other >= r ||
			!p.arithmeticBW(l, mark) || !p.arithmeticBW(other+1, r) {
			return Parts{}, false
		}
		out.Then, out.Else = t[l:mark], t[other+1:r]
		pos, b = mark, other
	} else {
		if !p.arithmeticBW(l, r) {
			return Parts{}, false
		}
		out.Then = t[l:r]
	}
	if pos < b {
		if t[pos] != "if" {
			return Parts{}, false
		}
		var ok bool
		out.Checks, ok = p.checksBW(pos+1, b, out.Grid)
		if !ok {
			return Parts{}, false
		}
	}
	return out, true
}
