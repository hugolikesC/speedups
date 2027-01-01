package main

func spaceAY(c byte) bool {
	return c == ' ' || c == '\t' || c == '\n' || c == '\r'
}

func trimAY(b []byte) []byte {
	for len(b) > 0 && spaceAY(b[0]) {
		b = b[1:]
	}
	for len(b) > 0 && spaceAY(b[len(b)-1]) {
		b = b[:len(b)-1]
	}
	return b
}

func wordAY(b []byte) uint64 {
	return uint64(b[0]) | uint64(b[1])<<8 | uint64(b[2])<<16 | uint64(b[3])<<24 |
		uint64(b[4])<<32 | uint64(b[5])<<40 | uint64(b[6])<<48 | uint64(b[7])<<56
}

// A high bit rejects the word immediately. With no high bits, adding one
// per byte cannot carry between lanes and exposes every literal DEL.
func asciiAY(b []byte) bool {
	for len(b) >= 8 {
		w := wordAY(b)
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

func splitAY(line []byte) (string, string, []byte, bool) {
	line = trimAY(line)
	if len(line) < 14 || line[len(line)-1] != ']' {
		return "", "", nil, false
	}
	// The third command letter is distinct. Verify the whole prefix,
	// including the first comma, before accepting that choice.
	prefix, formula := "", false
	switch line[4] {
	case 'm':
		prefix, formula = `["sum",`, true
	case 'n':
		prefix, formula = `["ranges",`, true
	case 'e':
		prefix = `["step",`
	case 'l':
		prefix = `["walk",`
	case 'r':
		prefix = `["curve",`
	case 'u':
		prefix = `["rounded",`
	default:
		return "", "", nil, false
	}
	k := len(prefix)
	if string(line[:k]) != prefix {
		return "", "", nil, false
	}
	i := k
	if line[i] == ' ' {
		i++
	}
	if line[i] != '"' {
		return "", "", nil, false
	}
	start := i + 1
	j := start
	if formula {
		// Skip eight ordinary characters. Subtraction flags controls
		// and zero lanes after XOR. Resolve the first hit in byte order.
		const ones = 0x0101010101010101
		for len(line)-j >= 8 {
			w := wordAY(line[j:])
			markers := ((w ^ ('"' * ones)) - ones) | ((w ^ ('\\' * ones)) - ones)
			if (w|(w+ones)|(w-32*ones)|markers)&(128*ones) != 0 {
				break
			}
			j += 8
		}
		for j < len(line) && line[j] != '"' {
			c := line[j]
			if c < 32 || c >= 127 || c == '\\' {
				return "", "", nil, false
			}
			j++
		}
		if j == start {
			return "", "", nil, false
		}
	}
	// The shortest remaining suffix has a quote, comma and three brackets.
	if j > len(line)-5 || line[j] != '"' || line[j+1] != ',' {
		return "", "", nil, false
	}
	body := trimAY(line[j+2 : len(line)-1])
	if len(body) < 2 {
		return "", "", nil, false
	}
	first, last := body[0], body[len(body)-1]
	if !(first == '[' && last == ']' || first == '{' && last == '}') || !asciiAY(body) {
		return "", "", nil, false
	}
	// The downstream reader validates exactly one complete JSON value.
	return prefix[2 : k-2], string(line[start:j]), body[:len(body):len(body)], true
}
