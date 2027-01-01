package main

// splitBU recognizes compact requests. The caller must still validate data
// as one complete JSON value, including the absence of trailing tokens.
func splitBU(line []byte) (string, string, []byte, bool) {
	end := len(line) - 1
	if end < 13 || line[end] != ']' {
		return "", "", nil, false
	}

	// Match the punctuation too, returning a constant command string.
	var cmd string
	switch {
	case string(line[:7]) == `["sum",`:
		cmd = "sum"
	case string(line[:10]) == `["ranges",`:
		cmd = "ranges"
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
	if cmd == "sum" || cmd == "ranges" {
		for i < end && line[i] != '"' {
			c := line[i]
			if c < ' ' || c > '~' || c == '\\' {
				return "", "", nil, false
			}
			i++
		}
		if i == start {
			return "", "", nil, false
		}
	}
	// Need a closing quote, comma and at least two data delimiters.
	if end-i < 4 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	expr := line[start:i]
	i += 2
	if line[i] == ' ' {
		i++
	}
	if end-i < 2 || !(line[i] == '[' && line[end-1] == ']' ||
		line[i] == '{' && line[end-1] == '}') {
		return "", "", nil, false
	}
	if !asciiBU(line[i+1 : end-1]) {
		return "", "", nil, false
	}
	return cmd, string(expr), line[i:end:end], true
}

// Check even nested strings for literal DEL or non-ASCII without decoding
// the payload. With high bits clear, adding one per byte cannot carry
// between bytes and sets a high bit precisely for DEL.
func asciiBU(b []byte) bool {
	for len(b) >= 8 {
		w := uint64(b[0]) | uint64(b[1])<<8 | uint64(b[2])<<16 | uint64(b[3])<<24 |
			uint64(b[4])<<32 | uint64(b[5])<<40 | uint64(b[6])<<48 | uint64(b[7])<<56
		if (w|(w+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		b = b[8:]
	}
	for _, c := range b {
		if c >= 127 {
			return false
		}
	}
	return true
}
