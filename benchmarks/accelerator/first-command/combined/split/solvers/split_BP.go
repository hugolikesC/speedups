package main

// Check only the byte range, leaving all JSON parsing to the data reader.
// Adding one raises the high bit of 127. Larger bytes already have it set.
// If all bytes are ASCII the additions cannot carry across byte boundaries.
func asciiBP(b []byte) bool {
	for len(b) >= 8 {
		w := uint64(b[0]) | uint64(b[1])<<8 | uint64(b[2])<<16 | uint64(b[3])<<24 |
			uint64(b[4])<<32 | uint64(b[5])<<40 | uint64(b[6])<<48 | uint64(b[7])<<56
		if (w|(w+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		b = b[8:]
	}
	for _, ch := range b {
		if ch >= 127 {
			return false
		}
	}
	return true
}

// The caller must validate the returned payload as exactly one JSON value.
func splitBP(line []byte) (command, expression string, data []byte, ok bool) {
	n := len(line)
	// The shortest supported envelopes have fourteen bytes. This also
	// covers the longest command and a space up to its next opening quote.
	if n < 14 || line[0] != '[' || line[1] != '"' || line[n-1] != ']' {
		return
	}

	var op string
	var text bool
	switch string(line[2:4]) {
	case "su":
		op, text = "sum", true
	case "ra":
		op, text = "ranges", true
	case "st":
		op = "step"
	case "wa":
		op = "walk"
	case "cu":
		op = "curve"
	case "ro":
		op = "rounded"
	default:
		return
	}
	i := 2 + len(op)
	if string(line[2:i]) != op || line[i] != '"' || line[i+1] != ',' {
		return
	}
	i += 2
	if line[i] == ' ' {
		i++
	}
	if line[i] != '"' {
		return
	}
	i++
	start := i
	if text {
		// No escapes on the fast path. Commas inside the expression are text.
		for i <= n-5 && line[i] != '"' {
			ch := line[i]
			if ch < ' ' || ch >= 127 || ch == '\\' {
				return
			}
			i++
		}
		if i == start {
			return
		}
	}
	if i > n-5 || line[i] != '"' || line[i+1] != ',' {
		return
	}
	end := i
	i += 2
	if line[i] == ' ' {
		i++
	}
	if i > n-3 {
		return
	}
	if !(line[i] == '[' && line[n-2] == ']' || line[i] == '{' && line[n-2] == '}') {
		return
	}
	// Exclude just the outer closing bracket. Any extra tokens within
	// the payload remain visible to the complete data reader.
	payload := line[i : n-1 : n-1]
	if !asciiBP(payload) {
		return
	}
	return op, string(line[start:end]), payload, true
}
