package main

func trimBQ(p []byte) []byte {
	spaceBQ := func(c byte) bool {
		return c == ' ' || c == '\t' || c == '\n' || c == '\r'
	}
	for len(p) > 0 && spaceBQ(p[0]) {
		p = p[1:]
	}
	for len(p) > 0 && spaceBQ(p[len(p)-1]) {
		p = p[:len(p)-1]
	}
	return p
}

// Load eight bytes without assuming machine byte order or alignment.
func wordBQ(p []byte) uint64 {
	_ = p[7]
	return uint64(p[0]) | uint64(p[1])<<8 | uint64(p[2])<<16 | uint64(p[3])<<24 |
		uint64(p[4])<<32 | uint64(p[5])<<40 | uint64(p[6])<<48 | uint64(p[7])<<56
}

func splitBQ(line []byte) (string, string, []byte, bool) {
	line = trimBQ(line)
	// The shortest accepted envelopes have 14 bytes. Match a whole
	// prefix so the command result can be a constant string.
	if len(line) < 14 || line[len(line)-1] != ']' {
		return "", "", nil, false
	}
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
	const ones uint64 = 0x0101010101010101
	const high uint64 = 0x8080808080808080
	if cmd == "sum" || cmd == "ranges" {
		// Skip runs of printable text. A possible quote, escape or
		// out-of-range byte sends this word back to the scalar loop.
		for len(line)-i >= 8 {
			w := wordBQ(line[i:])
			q, slash := w^('"'*ones), w^('\\'*ones)
			if (w|(w+ones)|(w-32*ones)|((q-ones)&^q)|((slash-ones)&^slash))&high != 0 {
				break
			}
			i += 8
		}
		for i < len(line) && line[i] != '"' {
			if line[i]-32 >= 95 || line[i] == '\\' {
				return "", "", nil, false
			}
			i++
		}
		if start == i {
			return "", "", nil, false
		}
	}
	if len(line)-i < 5 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	data := trimBQ(line[i+2 : len(line)-1])
	n := len(data)
	if n < 2 || !(data[0] == '[' && data[n-1] == ']' || data[0] == '{' && data[n-1] == '}') {
		return "", "", nil, false
	}

	// The downstream decoder checks exactly one complete value. Here
	// only exclude literal DEL and non-ASCII. For seven-bit bytes adding
	// one cannot carry across lanes and sets the high bit exactly for DEL.
	j := 0
	for n-j >= 8 {
		w := wordBQ(data[j:])
		if (w|(w+ones))&high != 0 {
			return "", "", nil, false
		}
		j += 8
	}
	for ; j < n; j++ {
		if data[j] >= 127 {
			return "", "", nil, false
		}
	}
	return cmd, string(line[start:i]), data[:n:n], true
}
