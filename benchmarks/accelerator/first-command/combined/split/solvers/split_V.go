package main

// Check the raw payload for non-ASCII bytes and DEL without interpreting
// its strings or delimiters. For an ASCII word, adding one to each byte
// cannot carry between bytes and sets the high bit only for DEL.
func asciiV(p []byte) bool {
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

func splitV(line []byte) (string, string, []byte, bool) {
	n := len(line)
	// Even the shortest supported request needs fourteen bytes.
	if n < 14 || line[0] != '[' || line[1] != '"' || line[n-1] != ']' {
		return "", "", nil, false
	}
	// Match the closing quote and comma too. Return the constant command.
	var cmd string
	switch {
	case string(line[2:7]) == `sum",`:
		cmd = "sum"
	case string(line[2:10]) == `ranges",`:
		cmd = "ranges"
	case string(line[2:8]) == `walk",`:
		cmd = "walk"
	case string(line[2:8]) == `step",`:
		cmd = "step"
	case string(line[2:9]) == `curve",`:
		cmd = "curve"
	case string(line[2:11]) == `rounded",`:
		cmd = "rounded"
	default:
		return "", "", nil, false
	}
	i := 4 + len(cmd)
	if line[i] == ' ' {
		i++
	}
	if line[i] != '"' {
		return "", "", nil, false
	}
	i++
	start := i
	if cmd == "sum" || cmd == "ranges" {
		for i <= n-5 && line[i] != '"' {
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
	// Leave room for the closing quote, comma, payload and outer bracket.
	if i > n-5 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	end := i
	i += 2
	if line[i] == ' ' {
		i++
	}
	// The caller checks that these bytes form exactly one JSON value.
	data := line[i : n-1 : n-1]
	if len(data) < 2 || !((data[0] == '[' && data[len(data)-1] == ']') ||
		(data[0] == '{' && data[len(data)-1] == '}')) || !asciiV(data) {
		return "", "", nil, false
	}
	return cmd, string(line[start:end]), data, true
}
