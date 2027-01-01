package main

func spaceAA(b byte) bool {
	return b == ' ' || b == '\t' || b == '\r' || b == '\n'
}

// Reject DEL and non-ASCII even inside opaque data strings. Adding one
// sets the high bit of a DEL byte. If any byte can carry into its
// neighbor, its original high bit already disqualifies the whole word.
func asciiAA(p []byte) bool {
	for len(p) >= 8 {
		w := uint64(p[0]) | uint64(p[1])<<8 | uint64(p[2])<<16 | uint64(p[3])<<24 |
			uint64(p[4])<<32 | uint64(p[5])<<40 | uint64(p[6])<<48 | uint64(p[7])<<56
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

func splitAA(line []byte) (string, string, []byte, bool) {
	for len(line) > 0 && spaceAA(line[len(line)-1]) {
		line = line[:len(line)-1]
	}
	// Both the shortest expression request and the shortest request
	// with an empty expression occupy 14 bytes including the outer array.
	if len(line) < 14 || line[len(line)-1] != ']' {
		return "", "", nil, false
	}

	// Literal prefixes check the command, both quotes and the comma.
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
		for i < len(line) && line[i] != '"' {
			b := line[i]
			if b < 32 || b >= 127 || b == '\\' {
				return "", "", nil, false
			}
			i++
		}
		if i == start {
			return "", "", nil, false
		}
	}
	if len(line)-i < 5 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	expr := line[start:i]
	i += 2
	end := len(line) - 1
	for i < end && spaceAA(line[i]) {
		i++
	}
	for end > i && spaceAA(line[end-1]) {
		end--
	}
	// Preserve everything between the comma and outer close except JSON
	// whitespace. The solver must consume exactly one complete value.
	data := line[i:end:end]
	if len(data) < 2 || !(data[0] == '[' && data[len(data)-1] == ']' ||
		data[0] == '{' && data[len(data)-1] == '}') || !asciiAA(data) {
		return "", "", nil, false
	}
	return cmd, string(expr), data, true
}
