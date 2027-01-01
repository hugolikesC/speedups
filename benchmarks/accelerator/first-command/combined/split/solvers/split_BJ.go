package main

// Reject DEL and high bytes even inside a raw data string. A word of
// bytes below 127 cannot carry between lanes when each byte gains one.
func asciiBJ(b []byte) bool {
	for len(b) >= 8 {
		w := uint64(b[0]) | uint64(b[1])<<8 | uint64(b[2])<<16 | uint64(b[3])<<24 |
			uint64(b[4])<<32 | uint64(b[5])<<40 | uint64(b[6])<<48 | uint64(b[7])<<56
		if (w|(w+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		b = b[8:]
	}
	for _, v := range b {
		if v >= 127 {
			return false
		}
	}
	return true
}

// Only compact envelopes take this path. The caller must validate the
// returned slice as one complete array or object, checking for extra tokens.
func splitBJ(line []byte) (string, string, []byte, bool) {
	end := len(line) - 1
	if len(line) < 14 || line[end] != ']' {
		return "", "", nil, false
	}

	// Match the whole prefix and return a literal without copying the name.
	var cmd string
	var needsText bool
	switch {
	case string(line[:7]) == `["sum",`:
		cmd, needsText = "sum", true
	case string(line[:10]) == `["ranges",`:
		cmd, needsText = "ranges", true
	case string(line[:8]) == `["step",`:
		cmd = "step"
	case string(line[:8]) == `["walk",`:
		cmd = "walk"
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
	start := i + 1
	stop := start
	if needsText {
		for stop < end && line[stop] != '"' {
			c := line[stop]
			if c < ' ' || c >= 127 || c == '\\' {
				return "", "", nil, false
			}
			stop++
		}
		if stop == start {
			return "", "", nil, false
		}
	}
	// Reserve a closing quote, comma and at least two data delimiters.
	if end-stop < 4 || line[stop] != '"' || line[stop+1] != ',' {
		return "", "", nil, false
	}
	i = stop + 2
	if line[i] == ' ' {
		i++
	}
	if end-i < 2 {
		return "", "", nil, false
	}
	data := line[i:end:end]
	first, last := data[0], data[len(data)-1]
	if !(first == '[' && last == ']' || first == '{' && last == '}') || !asciiBJ(data) {
		return "", "", nil, false
	}
	return cmd, string(line[start:stop]), data, true
}
