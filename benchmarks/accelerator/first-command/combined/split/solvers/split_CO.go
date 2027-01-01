package main

func wordCO(p []byte) uint64 {
	_ = p[7]
	return uint64(p[0]) | uint64(p[1])<<8 | uint64(p[2])<<16 | uint64(p[3])<<24 |
		uint64(p[4])<<32 | uint64(p[5])<<40 | uint64(p[6])<<48 | uint64(p[7])<<56
}

// spanCO skips ASCII below DEL. In an expression it also stops at the
// closing quote, any control byte or a backslash that needs decoding.
func spanCO(b []byte, expression bool) int {
	const ones = 0x0101010101010101
	const high = 0x8080808080808080
	i := 0
	// Non-ASCII already sets a high bit. Otherwise adding one in each
	// byte marks DEL without any carry. Check long payloads four words
	// at a time without interpreting their delimiters or numbers.
	if !expression {
		for len(b)-i >= 32 {
			p := b[i : i+32]
			w, x, y, z := wordCO(p), wordCO(p[8:]), wordCO(p[16:]), wordCO(p[24:])
			flags := w | x | y | z | (w + ones) | (x + ones) | (y + ones) | (z + ones)
			if flags&high != 0 {
				break
			}
			i += 32
		}
	}
	for len(b)-i >= 8 {
		w := wordCO(b[i : i+8])
		flags := w | (w + ones)
		if expression {
			// XOR maps the delimiter to zero. Subtraction marks a high
			// bit in the first lane below the corresponding threshold.
			quote, slash := w^('"'*ones), w^('\\'*ones)
			flags |= (w - ' '*ones) | (quote - ones) | (slash - ones)
		}
		if flags&high != 0 {
			break
		}
		i += 8
	}
	for i < len(b) {
		c := b[i]
		if c >= 127 || expression && (c < ' ' || c == '"' || c == '\\') {
			break
		}
		i++
	}
	return i
}

func splitCO(line []byte) (string, string, []byte, bool) {
	n := len(line)
	// Both ["sum","x",[]] and ["walk","",[]] need fourteen bytes.
	if n < 14 || line[0] != '[' || line[1] != '"' || line[n-1] != ']' {
		return "", "", nil, false
	}
	var cmd string
	switch {
	case string(line[2:7]) == "sum\",":
		cmd = "sum"
	case string(line[2:8]) == "walk\",":
		cmd = "walk"
	case string(line[2:8]) == "step\",":
		cmd = "step"
	case string(line[2:9]) == "curve\",":
		cmd = "curve"
	case string(line[2:10]) == "ranges\",":
		cmd = "ranges"
	case string(line[2:11]) == "rounded\",":
		cmd = "rounded"
	default:
		return "", "", nil, false
	}
	i := 4 + len(cmd)
	if line[i] == ' ' {
		i++
	}
	// Reserve two quotes, a comma, a minimum two-byte value and the close.
	if i > n-6 || line[i] != '"' {
		return "", "", nil, false
	}
	start := i + 1
	end := start
	if cmd == "sum" || cmd == "ranges" {
		end += spanCO(line[start:n-5], true)
		if end == start {
			return "", "", nil, false
		}
	}
	if line[end] != '"' || line[end+1] != ',' {
		return "", "", nil, false
	}
	i = end + 2
	if line[i] == ' ' {
		i++
	}
	// The downstream reader must consume exactly one complete value.
	// Give it all remaining bytes except the outer closing bracket.
	data := line[i : n-1 : n-1]
	first, last := data[0], data[len(data)-1]
	if !(first == '[' && last == ']' || first == '{' && last == '}') || spanCO(data, false) != len(data) {
		return "", "", nil, false
	}
	return cmd, string(line[start:end]), data, true
}
