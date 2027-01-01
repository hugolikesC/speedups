package main

// Check eight bytes per word. Adding one sets the high bit on 127.
// Bytes above 127 already have that bit set. An all-valid word cannot carry.
func asciiD(p []byte) bool {
	for len(p) >= 8 {
		v := uint64(p[0]) | uint64(p[1])<<8 | uint64(p[2])<<16 | uint64(p[3])<<24 |
			uint64(p[4])<<32 | uint64(p[5])<<40 | uint64(p[6])<<48 | uint64(p[7])<<56
		if (v|(v+0x0101010101010101))&0x8080808080808080 != 0 {
			return false
		}
		p = p[8:]
	}
	for _, c := range p {
		if c >= 127 {
			return false
		}
	}
	return true
}

// splitD recognizes compact requests. The caller must validate the entire
// returned slice as exactly one JSON value before using the request.
func splitD(line []byte) (string, string, []byte, bool) {
	end := len(line) - 1
	if len(line) < 14 || line[end] != ']' {
		return "", "", nil, false
	}
	// Compare complete prefixes so the returned command can be a literal.
	var command string
	var text bool
	switch {
	case string(line[:7]) == `["sum",`:
		command, text = "sum", true
	case string(line[:10]) == `["ranges",`:
		command, text = "ranges", true
	case string(line[:8]) == `["walk",`:
		command = "walk"
	case string(line[:8]) == `["step",`:
		command = "step"
	case string(line[:9]) == `["curve",`:
		command = "curve"
	case string(line[:11]) == `["rounded",`:
		command = "rounded"
	default:
		return "", "", nil, false
	}

	i := len(command) + 4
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
			c := line[i]
			if c < ' ' || c >= 127 || c == '\\' {
				return "", "", nil, false
			}
			i++
		}
		if i == start {
			return "", "", nil, false
		}
	}
	// Leave room for the closing quote, comma and a pair of delimiters.
	if i > end-4 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	j := i + 2
	if line[j] == ' ' {
		j++
	}
	first, last := line[j], line[end-1]
	if !(first == '[' && last == ']' || first == '{' && last == '}') {
		return "", "", nil, false
	}

	// The delimiters are already ASCII. Leave nested syntax to the solver.
	data := line[j:end:end]
	if !asciiD(data[1 : len(data)-1]) {
		return "", "", nil, false
	}
	return command, string(line[start:i]), data, true
}
