package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

func checkTables(t *testing.T, input []byte, names []string, want [][][4]int64) {
	t.Helper()
	saved, original := bytes.Clone(input), slices.Clone(names)
	got, ok := Read(input, names)
	if !bytes.Equal(input, saved) || !slices.Equal(names, original) {
		t.Fatal("modified valid input")
	}
	if !ok || len(got) != len(want) {
		t.Fatalf("failed to read %d tables from %d bytes", len(want), len(input))
	}
	for i := range want {
		if got[i] == nil || !slices.Equal(got[i], want[i]) {
			t.Fatalf("wrong or nil table at output index %d", i)
		}
		if cap(got[i]) != len(got[i]) {
			t.Fatal("table capacity extends past its own rows")
		}
	}
}

func rejectTables(t *testing.T, input []byte, names []string) {
	t.Helper()
	saved, original := bytes.Clone(input), slices.Clone(names)
	got, ok := Read(input, names)
	if ok || got != nil {
		t.Fatalf("expected nil and false for %d bytes beginning %q", len(input), input[:min(len(input), 90)])
	}
	if !bytes.Equal(input, saved) || !slices.Equal(names, original) {
		t.Fatal("modified malformed input")
	}
}

func encoded(t *testing.T, names []string, tables [][][4]int64, indent bool) []byte {
	t.Helper()
	object := make(map[string][][4]int64, len(names))
	for i, name := range names {
		object[name] = tables[i]
	}
	var input []byte
	var err error
	if indent {
		input, err = json.MarshalIndent(object, "", "\t")
	} else {
		input, err = json.Marshal(object)
	}
	if err != nil {
		t.Fatal(err)
	}
	return input
}

func TestGeneratedTables(t *testing.T) {
	base := []string{"rate_2", "A", "rate", "a", "B9"}
	sequence := uint32(719)
	next := func() uint32 {
		sequence = sequence*1664525 + 1013904223
		return sequence
	}
	common := [...]int64{0, 1, 2, 3, 4, 5, 6, 7, 8, 9, -1, -1_000_000, 1_000_000}
	for trial := 0; trial < 640; trial++ {
		names := slices.Clone(base[:1+trial%len(base)])
		if trial%2 != 0 {
			slices.Reverse(names)
		}
		want := make([][][4]int64, len(names))
		for i := range want {
			rows := make([][4]int64, (next()>>16)%9)
			for j := range rows {
				for k := range rows[j] {
					u := next()
					if trial%4 == 0 {
						rows[j][k] = int64(u % 10)
					} else if u>>31 == 0 {
						rows[j][k] = common[int(u%uint32(len(common)))]
					} else {
						rows[j][k] = int64(u%2_000_001) - 1_000_000
					}
				}
			}
			want[i] = rows
		}
		checkTables(t, encoded(t, names, want, trial%3 == 0), names, want)
	}
}

func TestKeyOrderAndEscapes(t *testing.T) {
	names := []string{"Z9", "a", "a_B", "z9", "Z"}
	raw := []byte(`{"z\u0039":[],"\u005A":[[-1000000,1000000,0,-0]],"a\u005fB":[[4,3,2,1]],"\u005a9":[[-1,2,-3,4]],"\u0061":[]}`)
	want := [][][4]int64{{{-1, 2, -3, 4}}, {}, {{4, 3, 2, 1}}, {}, {{-1_000_000, 1_000_000, 0, 0}}}
	checkTables(t, raw, names, want)
	checkTables(t, []byte(" \r{\t\"a\" \n:\r[ [ -0\t, 999999, -1 ,\n -1000000 \r] \t] \n}\r"),
		[]string{"a"}, [][][4]int64{{{0, 999999, -1, -1_000_000}}})
	checkTables(t, []byte(`{"b":[],"a":[]}`), []string{"a", "b"}, [][][4]int64{{}, {}})
	longName := "code" + strings.Repeat("A", 4096)
	longKey := `{"code` + strings.Repeat(`\u0041`, 4096) + `":[]}`
	checkTables(t, []byte(longKey), []string{longName}, [][][4]int64{{}})
}

func TestTableLimits(t *testing.T) {
	names := []string{"e", "d", "c", "b", "a"}
	tables := make([][][4]int64, len(names))
	for i := range tables {
		table := make([][4]int64, 16384)
		for j := range table {
			table[j] = [4]int64{int64(i), int64(j), -int64(j), -1_000_000}
		}
		tables[i] = table
	}
	checkTables(t, encoded(t, names, tables, false), names, tables)
	table := tables[0][:16383]
	checkTables(t, encoded(t, names[:1], [][][4]int64{table}, false), names[:1], [][][4]int64{table})
	tooMany := append(tables[0], [4]int64{})
	rejectTables(t, encoded(t, names[:2], [][][4]int64{tooMany, {}}, false), names[:2])

	const limit = 8 << 20
	padded := bytes.Repeat([]byte{' '}, limit+1)
	copy(padded, `{"e":[]}`)
	checkTables(t, padded[:limit-1], names[:1], [][][4]int64{{}})
	checkTables(t, padded[:limit], names[:1], [][][4]int64{{}})
	rejectTables(t, padded, names[:1])
}

func TestBadNumbers(t *testing.T) {
	names := []string{"v"}
	for _, value := range []string{
		"", " ", "00", "01", "-01", "-00", "-", "+0", "-+1", "--1", "+1", "1 2", "- 1",
		"-\r1", "-\t0", "1e0", "2E+3", "3e-2", "-0.0", ".3", "2.0", "3.", "1_000", "0x1",
		"1000001", "-1000001", "10000000", "-123456789", "9223372036854775808",
		"-18446744073709551616", "18446744073709551616", "null", "true", "false", "NaN", "inf",
		"０", "1\x00", "\v3", "\f0", "\u00a01", "\"9\"", "{}", "[0]", "/*gap*/0", "0//",
		strings.Repeat("9", 250000), "-" + strings.Repeat("0", 250000),
	} {
		for field := 0; field < 4; field++ {
			parts := []string{"0", "1", "2", "3"}
			parts[field] = value
			rejectTables(t, []byte(`{"v":[[`+strings.Join(parts, ",")+`]]}`), names)
		}
	}
}

func TestBadNames(t *testing.T) {
	for _, input := range []string{
		`{"a":[]}`, `{"a":[],"a":[]}`, `{"b":[],"b":[]}`, `{"a":[],"c":[]}`,
		`{"a":[],"\u0061":[]}`, `{"\u0062":[],"b":[]}`, `{"b":[],"A":[]}`,
		`{"a":[],"b":[],"c":[]}`, `{"a":[] "b":[]}`, `{"a":[],,"b":[]}`,
		`{"a":[],b:[]}`, `{"a":[],"b"[]}`, `{"a":[],"b":[],}`,
		`{"a":[["b":[]}`, `{"a":[],"b":null}`, `{"a":[],"b":[[0,1,2,"3"]]}`,
	} {
		rejectTables(t, []byte(input), []string{"a", "b"})
	}
	for _, raw := range []string{
		"", "A", "aa", "a ", " a", `\a`, `\t`, `\n`, `\r`, `\f`, `\b`, `\"`, `\\`, `\/`,
		`\u006`, `\u006g`, `\u0Z61`, `\U0061`, `\u00610`, `\u0161`, `\uD800`, `\uD800\uDC00`,
		"\x00", "\xff", "\ta", "á",
	} {
		rejectTables(t, []byte(`{"`+raw+`":[]}`), []string{"a"})
	}
}

func TestBadStructure(t *testing.T) {
	names := []string{"v"}
	rejectTables(t, nil, names)
	for _, raw := range []string{
		"", " ", "null", "{}", "[]", `{"v":null}`, `{"v":{}}`, `{"v":[null]}`,
		`{"v":[[]]}`, `{"v":[1,2,3,4]}`, `{"v":[[1,2,3]]}`, `{"v":[[1,2,3,4,5]]}`,
		`{"v":[[[1,2,3,4]]]}`, `{"v":[[1,2,3,4],]}`, `{"v":[[1,2,3,4,]]}`,
		`{"v":[,]}`, `{"v":[[1,2,3,4][5,6,7,8]]}`, `{"v":[[1,2,3,4],,[5,6,7,8]]}`,
		`{"v":[],"v":[]}`, `{"v":[]},`, `{"v":[]}[]`, `{"v":[]}{}`, `{"v":[]}/*x*/`,
		"\ufeff{\"v\":[]}", "{\"v\":[]}\x00", "{\"v\":[]}\v", `{"v":/*x*/[]}`,
		`{"v":[` + strings.Repeat("[", 100000) + strings.Repeat("]", 100000) + `]}`,
	} {
		rejectTables(t, []byte(raw), names)
	}
	sample := []byte(`{"v":[[1,-2,3,-0],[12,13,14,15]],"b":[]}`)
	keys := []string{"b", "v"}
	for i, c := range sample {
		rejectTables(t, sample[:i], keys)
		if strings.IndexByte(`{}[]":,`, c) >= 0 {
			changed := bytes.Clone(sample)
			changed[i] = ' '
			rejectTables(t, changed, keys)
		}
	}
}

func TestResultOwnership(t *testing.T) {
	raw := []byte(`{"b":[[1,2,3,4]],"a":[[5,6,7,8]]}`)
	names := []string{"a", "b"}
	a, ok := Read(raw, names)
	b, again := Read(raw, names)
	if !ok || !again {
		t.Fatal("valid input rejected")
	}
	clear(raw)
	a[0][0][0] = -55
	a[0] = append(a[0], [4]int64{8, 7, 6, 5})
	if a[1][0][0] != 1 || b[0][0][0] != 5 || b[1][0][0] != 1 {
		t.Fatal("output aliasing")
	}
}
