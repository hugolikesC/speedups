package main

// The solver checks the JSON value itself. Reject DEL and high bytes
// even in nested strings without walking the structure or unescaping it.
func asciiCR(p []byte) bool {
	for len(p) >= 8 {
		w := uint64(p[0]) | uint64(p[1])<<8 | uint64(p[2])<<16 | uint64(p[3])<<24 |
			uint64(p[4])<<32 | uint64(p[5])<<40 | uint64(p[6])<<48 | uint64(p[7])<<56
		// With all high bits clear, adding one in each byte cannot
		// carry into a neighbor and exposes exactly the bytes equal to 127.
		if (w|(w+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		p = p[8:]
	}
	for _, b := range p {
		if b >= 127 {
			return false
		}
	}
	return true
}

// splitCR recognizes compact requests with an optional space after each
// comma. The caller must consume the entire returned slice as one JSON
// value so extra fields cannot be mistaken for part of the payload.
func splitCR(line []byte) (string, string, []byte, bool) {
	// The shortest supported request is ["walk","",[]]. All fixed
	// prefix comparisons and the opening expression quote fit here.
	end := len(line) - 1
	if len(line) < 14 || line[end] != ']' {
		return "", "", nil, false
	}
	var cmd string
	var text bool
	switch {
	case string(line[:7]) == `["sum",`:
		cmd, text = "sum", true
	case string(line[:10]) == `["ranges",`:
		cmd, text = "ranges", true
	case string(line[:8]) == `["walk",`:
		cmd = "walk"
	case string(line[:8]) == `["step",`:
		cmd = "step"
	case string(line[:9]) == `["curve",`:
		cmd = "curve"
	case string(line[:11]) == `["rounded",`:
		cmd = "rounded"
	default:
		return "", "", nil, false
	}

	i := len(cmd) + 4
	if line[i] == ' ' {
		i++
	}
	if line[i] != '"' {
		return "", "", nil, false
	}
	i++
	start := i
	if text {
		for i < end && line[i] != '"' {
			b := line[i]
			if b < ' ' || b >= 127 || b == '\\' {
				return "", "", nil, false
			}
			i++
		}
		if i == start {
			return "", "", nil, false
		}
	}

	// A closing quote, comma and at least two bytes of data must remain.
	if end-i < 4 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	pos := i + 2
	if line[pos] == ' ' {
		pos++
	}
	if end-pos < 2 {
		return "", "", nil, false
	}
	data := line[pos:end:end]
	first, last := data[0], data[len(data)-1]
	if !(first == '[' && last == ']' || first == '{' && last == '}') || !asciiCR(data) {
		return "", "", nil, false
	}
	// Only copy the expression after the entire envelope has matched.
	return cmd, string(line[start:i]), data, true
}
