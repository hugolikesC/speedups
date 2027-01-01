package main

// prefixAN counts printable ASCII bytes. In an unescaped string a
// quote or backslash also stops the scan. The payload needs only the
// byte range check, leaving all JSON parsing to its consumer.
func prefixAN(p []byte, inString bool) int {
	const ones uint64 = 0x0101010101010101
	const high uint64 = 0x8080808080808080
	i := 0
	for len(p)-i >= 8 {
		b := p[i : i+8]
		w := uint64(b[0]) | uint64(b[1])<<8 | uint64(b[2])<<16 | uint64(b[3])<<24 |
			uint64(b[4])<<32 | uint64(b[5])<<40 | uint64(b[6])<<48 | uint64(b[7])<<56
		// Valid bytes produce no carry or borrow across byte boundaries.
		// The first offending byte sets a high bit in at least one term.
		flags := w | (w + ones) | (w - 32*ones)
		if inString {
			flags |= ((w ^ ('"' * ones)) - ones) | ((w ^ ('\\' * ones)) - ones)
		}
		if flags&high != 0 {
			break
		}
		i += 8
	}
	for i < len(p) {
		c := p[i]
		if c < ' ' || c > '~' || inString && (c == '"' || c == '\\') {
			break
		}
		i++
	}
	return i
}

func splitAN(line []byte) (command, expression string, data []byte, ok bool) {
	end := len(line) - 1
	if len(line) < 14 || line[end] != ']' {
		return
	}
	// The third letter distinguishes the six commands. Verify the
	// entire prefix, including both quotes and the first comma.
	var head string
	var needsText bool
	switch line[4] {
	case 'm':
		head, needsText = `["sum",`, true
	case 'n':
		head, needsText = `["ranges",`, true
	case 'l':
		head = `["walk",`
	case 'e':
		head = `["step",`
	case 'r':
		head = `["curve",`
	case 'u':
		head = `["rounded",`
	default:
		return
	}
	i := len(head)
	if string(line[:i]) != head {
		return
	}
	if line[i] == ' ' {
		i++
	}
	if line[i] != '"' {
		return
	}
	i++
	j := i
	if needsText {
		j += prefixAN(line[i:end], true)
		if j == i {
			return
		}
	}
	if end-j < 4 || line[j] != '"' || line[j+1] != ',' {
		return
	}
	start := j + 2
	if line[start] == ' ' {
		start++
	}
	// Limit the slice capacity to keep the outer bracket out of data.
	raw := line[start:end:end]
	if len(raw) < 2 || !(raw[0] == '[' && raw[len(raw)-1] == ']' ||
		raw[0] == '{' && raw[len(raw)-1] == '}') {
		return
	}
	if prefixAN(raw, false) != len(raw) {
		return
	}
	return head[2 : len(head)-2], string(line[i:j]), raw, true
}
