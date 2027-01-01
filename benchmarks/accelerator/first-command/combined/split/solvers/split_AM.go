package main

// Check eight bytes at once without decoding the payload. A high bit
// already set flags non-ASCII. Otherwise adding one to each byte cannot
// carry between bytes and raises a high bit exactly for DEL.
func asciiAM(p []byte) bool {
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

func splitAM(line []byte) (string, string, []byte, bool) {
	n := len(line)
	// Even the shortest supported request needs fourteen bytes.
	if n < 14 || line[n-1] != ']' {
		return "", "", nil, false
	}
	// Matching the punctuation too rules out aliases and escaped names.
	var cmd string
	switch {
	case string(line[:7]) == `["sum",`:
		cmd = "sum"
	case string(line[:8]) == `["walk",`:
		cmd = "walk"
	case string(line[:8]) == `["step",`:
		cmd = "step"
	case string(line[:9]) == `["curve",`:
		cmd = "curve"
	case string(line[:10]) == `["ranges",`:
		cmd = "ranges"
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
	end := start
	if cmd == "sum" || cmd == "ranges" {
		for end <= n-5 && line[end] != '"' {
			ch := line[end]
			if ch < ' ' || ch >= 127 || ch == '\\' {
				return "", "", nil, false
			}
			end++
		}
		if end == start {
			return "", "", nil, false
		}
	}
	// Reserve space for the closing quote, comma, container and outer bracket.
	if end > n-5 || line[end] != '"' || line[end+1] != ',' {
		return "", "", nil, false
	}
	i = end + 2
	if line[i] == ' ' {
		i++
	}
	if i > n-3 {
		return "", "", nil, false
	}
	data := line[i : n-1 : n-1]
	last := data[len(data)-1]
	if !(data[0] == '[' && last == ']' || data[0] == '{' && last == '}') || !asciiAM(data) {
		return "", "", nil, false
	}
	// The data decoder checks exactly one complete value, including its end.
	return cmd, string(line[start:end]), data, true
}
