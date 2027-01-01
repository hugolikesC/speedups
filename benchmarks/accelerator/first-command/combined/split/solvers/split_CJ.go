package main

// Screen eight bytes at once without decoding the payload. Any byte above
// 127 already has its high bit set. Otherwise adding one per byte cannot
// carry between bytes and sets a high bit exactly where a byte was 127.
func asciiCJ(b []byte) bool {
	for len(b) >= 8 {
		word := uint64(b[0]) | uint64(b[1])<<8 | uint64(b[2])<<16 | uint64(b[3])<<24 |
			uint64(b[4])<<32 | uint64(b[5])<<40 | uint64(b[6])<<48 | uint64(b[7])<<56
		if (word|(word+0x0101010101010101))&0x8080808080808080 != 0 {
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

func splitCJ(line []byte) (string, string, []byte, bool) {
	// Even the shortest supported request needs 14 bytes. Match the
	// command together with its closing quote and comma to avoid aliases.
	n := len(line)
	if n < 14 || line[0] != '[' || line[1] != '"' || line[n-1] != ']' {
		return "", "", nil, false
	}
	var cmd string
	text := false
	switch {
	case string(line[2:7]) == `sum",`:
		cmd, text = "sum", true
	case string(line[2:10]) == `ranges",`:
		cmd, text = "ranges", true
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
	start := i + 1
	end := start
	if text {
		// Reserve the closing quote, comma, two data delimiters and final
		// bracket. Escapes need the ordinary JSON decoder.
		for end <= n-5 && line[end] != '"' {
			c := line[end]
			if c < ' ' || c > '~' || c == '\\' {
				return "", "", nil, false
			}
			end++
		}
		if end == start {
			return "", "", nil, false
		}
	}
	if end > n-5 || line[end] != '"' || line[end+1] != ',' {
		return "", "", nil, false
	}
	i = end + 2
	if line[i] == ' ' {
		i++
	}
	data := line[i : n-1 : n-1]
	// The solver must consume exactly one complete JSON value. It alone
	// handles nesting, embedded delimiters and escapes inside the data.
	if len(data) < 2 || !((data[0] == '[' && data[len(data)-1] == ']') ||
		(data[0] == '{' && data[len(data)-1] == '}')) {
		return "", "", nil, false
	}
	if !asciiCJ(data[1 : len(data)-1]) {
		return "", "", nil, false
	}
	return cmd, string(line[start:end]), data, true
}
