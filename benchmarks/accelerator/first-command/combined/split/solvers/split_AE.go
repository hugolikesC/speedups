package main

// Check the opaque body for DEL or non-ASCII without decoding its strings.
// Adding one sets the high bit of each DEL byte. If every byte was below
// DEL there can be no carry between bytes. Existing high bits also fail.
func asciiAE(p []byte) bool {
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

func splitAE(line []byte) (string, string, []byte, bool) {
	// The shortest supported request is ["sum","x",[]].
	if len(line) < 14 || line[0] != '[' || line[1] != '"' || line[len(line)-1] != ']' {
		return "", "", nil, false
	}
	var cmd string
	switch string(line[2:4]) {
	case "su":
		cmd = "sum"
	case "ra":
		cmd = "ranges"
	case "wa":
		cmd = "walk"
	case "st":
		cmd = "step"
	case "cu":
		cmd = "curve"
	case "ro":
		cmd = "rounded"
	default:
		return "", "", nil, false
	}
	i := 2 + len(cmd)
	if string(line[4:i]) != cmd[2:] || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	i += 2
	if line[i] == ' ' {
		i++
	}
	if line[i] != '"' {
		return "", "", nil, false
	}
	start := i + 1
	i = start
	end := len(line) - 1
	if cmd == "sum" || cmd == "ranges" {
		for i < end && line[i] != '"' {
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
	// Require a closing quote, comma and at least two body delimiters.
	if i > end-4 || line[i] != '"' || line[i+1] != ',' {
		return "", "", nil, false
	}
	first := i + 2
	if line[first] == ' ' {
		first++
	}
	if first > end-2 {
		return "", "", nil, false
	}
	open, close := line[first], line[end-1]
	if !(open == '[' && close == ']' || open == '{' && close == '}') {
		return "", "", nil, false
	}
	// The caller must validate this exact span as one complete JSON
	// value. Embedded quotes, commas and brackets do not affect its ends.
	if !asciiAE(line[first+1 : end-1]) {
		return "", "", nil, false
	}
	return cmd, string(line[start:i]), line[first:end:end], true
}
