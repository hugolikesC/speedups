package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strconv"
	"strings"
	"testing"
)

func wantTables(t *testing.T, data []byte, names []string, want [][][4]int64) {
	t.Helper()
	before, order := bytes.Clone(data), slices.Clone(names)
	got, ok := Read(data[:len(data):len(data)], names)
	if !bytes.Equal(data, before) || !slices.Equal(order, names) {
		t.Fatal("successful read modified its arguments")
	}
	if !ok || len(got) != len(want) || len(got) != len(names) {
		t.Fatalf("expected %d tables for input starting %q", len(want), data[:min(len(data), 96)])
	}
	for i, table := range got {
		if table == nil || !slices.Equal(table, want[i]) {
			t.Fatalf("bad table %q for input starting %q", names[i], data[:min(len(data), 96)])
		}
	}
}

func rejectTables(t *testing.T, data []byte, names []string) {
	t.Helper()
	before, order := bytes.Clone(data), slices.Clone(names)
	got, ok := Read(data[:len(data):len(data)], names)
	if !bytes.Equal(data, before) || !slices.Equal(order, names) {
		t.Fatal("rejected input or names changed")
	}
	if ok || got != nil {
		t.Fatalf("expected nil and false for %v and input starting %q", names, data[:min(len(data), 96)])
	}
}

func TestNamedRows(t *testing.T) {
	wantTables(t, []byte(`{"a":[]}`), []string{"a"}, [][][4]int64{{}})
	wantTables(t, []byte(`{"b":[],"a":[[1,2,-3,0]]}`),
		[]string{"a", "b"}, [][][4]int64{{{1, 2, -3, 0}}, {}})
	wantTables(t, []byte(`{"a":[[-0,-0,-0,-0],[0,0,0,0],[9,8,7,6]]}`),
		[]string{"a"}, [][][4]int64{{{}, {}, {9, 8, 7, 6}}})
	wantTables(t, []byte(" \n{\t\"\\u004A\\u005f0\" \r: [ [ -0 , 1000000,\n-1000000 , 3 \t] ,\r\n[ 4,5,-6,7] ] , \"\\u0061\" : [ ] }\t\n"),
		[]string{"a", "J_0"}, [][][4]int64{{}, {{0, 1000000, -1000000, 3}, {4, 5, -6, 7}}})
	wantTables(t, []byte(`{"a\u0030":[[1,1,1,1]],"\u0061\u005F0":[],"a":[[-1,0,1,2]],"A":[],"a\u007a":[] }`),
		[]string{"A", "a", "az", "a0", "a_0"}, [][][4]int64{{}, {{-1, 0, 1, 2}}, {}, {{1, 1, 1, 1}}, {}})
}

// The expected tables exist before encoding. The JSON encoder writes map
// keys in sorted order independently of our permutation of requested names.
func TestGeneratedTables(t *testing.T) {
	r := rand.New(rand.NewSource(25161))
	keys := []string{"a", "a0", "a_z", "A", "aJ"}
	for trial := 0; trial < 1024; trial++ {
		k := trial%5 + 1
		names := make([]string, k)
		want := make([][][4]int64, k)
		obj := make(map[string][][4]int64, k)
		for i, key := range r.Perm(len(keys))[:k] {
			name := keys[key]
			rows := make([][4]int64, r.Intn(9))
			for j := range rows {
				for col := range rows[j] {
					switch r.Intn(6) {
					case 0:
						rows[j][col] = -1_000_000
					case 1:
						rows[j][col] = 1_000_000
					case 2:
						rows[j][col] = int64(r.Intn(10))
					default:
						rows[j][col] = r.Int63n(2_000_001) - 1_000_000
					}
				}
			}
			names[i], want[i], obj[name] = name, rows, rows
		}
		data, err := json.Marshal(obj)
		if err != nil {
			t.Fatal(err)
		}
		if trial%3 == 0 {
			data = bytes.ReplaceAll(data, []byte("a"), []byte(`\u0061`))
			data = bytes.ReplaceAll(data, []byte("_"), []byte(`\u005F`))
			data = bytes.ReplaceAll(data, []byte("J"), []byte(`\u004a`))
		}
		if trial%2 != 0 {
			var formatted bytes.Buffer
			formatted.WriteString(" \r\n\t")
			if err := json.Indent(&formatted, data, "", " \t"); err != nil {
				t.Fatal(err)
			}
			formatted.WriteString("\n ")
			data = formatted.Bytes()
		}
		wantTables(t, data, names, want)
	}
}

func TestWrongKeys(t *testing.T) {
	for _, raw := range []string{
		`{"a":[]}`, `{"b":[]}`, `{"a":[],"B":[]}`, `{"a":[],"c":[]}`,
		`{"a":[],"b":[],"c":[]}`, `{"a":[],"a":[]}`, `{"a":[],"\u0061":[]}`,
		`{"\u0062":[[1,2,3,4]],"b":[]}`, `{"\u0061":[],"\u0061":[]}`,
		`{"a":[],"b":[],"\u0062":[]}`, `{"":[],"b":[]}`,
		`{"a":[] "b":[]}`, `{"a":[],,"b":[]}`, `{"a":[],"b":[],}`,
		`{"a":[],"b"[]}`, `{"a":[],"b":[[1,2,3,4],[0,0,0]]}`,
	} {
		rejectTables(t, []byte(raw), []string{"a", "b"})
	}
	for _, raw := range []string{
		`{"a_":[],"\u0061\u005f":[]}`,
		`{"a\u005F":[],"a\u005f":[]}`,
	} {
		rejectTables(t, []byte(raw), []string{"a", "a_"})
	}
	for _, raw := range []string{
		`{"A":[]}`, `{"aa":[]}`, `{"a ":[]}`, `{" a":[]}`, `{"\a":[]}`,
		`{"\x61":[]}`, `{"\U0061":[]}`, `{"\u061":[]}`, `{"\u00G1":[]}`,
		`{"\u006z":[]}`, `{"\u0161":[]}`, `{"\u00e1":[]}`, `{"\u00610":[]}`,
		`{"\ud800":[]}`, `{"\ud800\udc00":[]}`, `{"\u0061\u0000":[]}`,
		`{"a\"":[]}`, `{"\\u0061":[]}`, `{"\ta":[]}`, `{"\u00/1":[]}`,
		"{\"a\n\":[]}", "{\"a\x00\":[]}", "{\"\xff\":[]}", "{\"a\\",
	} {
		rejectTables(t, []byte(raw), []string{"a"})
	}
}

func TestDelimitersAndPrefixes(t *testing.T) {
	a := []string{"a"}
	rejectTables(t, nil, a)
	for _, raw := range []string{
		"", " ", "null", "{}", "[]", `[{"a":[]}]`, `{a:[]}`, `{'a':[]}`,
		`{"a"[]}`, `{"a"::[]}`, `{"a":}`, `{"a":null}`, `{"a":true}`, `{"a":{}}`,
		`{"a":[] ,}`, `{"a":[],[]}`, `{"a":[,]}`, `{"a":[[]]}`, `{"a":[[[]]]}`,
		`{"a":[1,2,3,4]}`, `{"a":[[[1,2,3,4]]]}`, `{"a":[[1,2,3]]}`,
		`{"a":[[1,2,3,4,5]]}`, `{"a":[[1,,2,3]]}`, `{"a":[[1 2,3,4]]}`,
		`{"a":[[1,2,3,4,]]}`, `{"a":[[1,2,3,4],]}`, `{"a":[[1,2,3,4][5,6,7,8]]}`,
		`{"a":[[1,2,3,4],,[5,6,7,8]]}`, `{"a":[[1,2,3,4],[5,6,7,8],[]]}`,
		`{"a":[[1,2,3,4],[5,6,7,8],]}`, `{"a":[[1,2,3,4],[5,6,7,8][0,0,0,0]]}`,
		`{"a":/*comment*/[]}`, `{"a":[]}//tail`, `{"a":[]}{}`, `{"a":[]}}`,
		"\xef\xbb\xbf{\"a\":[]}", "{\"a\":[]}\x00", "{\"a\":[]}\v",
		"{\"a\":\f[]}", "{\"a\":[[1,\u00a02,3,4]]}", "{\"a\":[]}\xff",
	} {
		rejectTables(t, []byte(raw), a)
	}
	whole := []byte(`{"\u0061":[[-1000000,2,3,-0],[4,5,6,7],[8,9,10,11]],"b":[],"c":[[0,1,2,3]]}`)
	names := []string{"c", "a", "b"}
	wantTables(t, whole, names, [][][4]int64{{{0, 1, 2, 3}}, {{-1000000, 2, 3, 0}, {4, 5, 6, 7}, {8, 9, 10, 11}}, {}})
	for cut := range whole {
		rejectTables(t, whole[:cut:cut], names)
	}
}

func withField(column int, spelling string) []byte {
	fields := [4]string{"0", "0", "0", "0"}
	fields[column] = spelling
	return []byte(`{"a":[[1,2,3,4],[` + strings.Join(fields[:], ",") + `],[5,6,7,8]]}`)
}

func TestBadIntegerSpellings(t *testing.T) {
	huge := strings.Repeat("9", 65_537)
	for _, spelling := range []string{
		"", " ", "-", "- 0", "-\t1", "--1", "+0", "+1", "-+1", "1-0", "1 2",
		"00", "01", "-00", "-01", "0x10", "1_000", "1.0", "1.", ".0", "0E+0", "-2e0",
		"NaN", "null", "true", "{}", "[1]", `"0"`, "０", "−1", "\v1", "1\f",
		"1000001", "-1000001", "10000000", "-10000000", "9223372036854775807",
		"-9223372036854775808", "18446744073709551616", "-18446744073709551616",
		huge, "-" + huge, "0" + huge, "1000000" + huge,
	} {
		for col := 0; col < 4; col++ {
			rejectTables(t, withField(col, spelling), []string{"a"})
		}
	}
}

// Each altered token must be valid JSON and a plain decimal integer.
// In particular, JSON alone permits exponents and ParseInt alone permits plus.
func TestFieldBytes(t *testing.T) {
	for col, base := range []string{"-1000000", "987654", "-0", "1000000"} {
		field := []byte(base)
		for pos, old := range field {
			for val := 0; val < 256; val++ {
				field[pos] = byte(val)
				text := string(field)
				input := withField(col, text)
				n, err := strconv.ParseInt(strings.Trim(text, " \t\r\n"), 10, 64)
				if err != nil || !json.Valid(field) || n < -1_000_000 || n > 1_000_000 {
					rejectTables(t, input, []string{"a"})
					continue
				}
				want := [][4]int64{{1, 2, 3, 4}, {}, {5, 6, 7, 8}}
				want[1][col] = n
				wantTables(t, input, []string{"a"}, [][][4]int64{want})
			}
			field[pos] = old
		}
	}
}

func zeroRows(n int) []byte {
	rows := bytes.Repeat([]byte(`[0,0,0,0],`), n)
	return rows[:len(rows)-1]
}

func TestTableLimits(t *testing.T) {
	// The per-table limit applies independently on both sides of a key.
	for _, n := range []int{16_383, 16_384} {
		rows := zeroRows(n)
		raw := append([]byte(`{"a":[`), rows...)
		raw = append(raw, `],"b":[`...)
		rows[1] = '9'
		rows[len(rows)-2] = '7'
		raw = append(raw, rows...)
		raw = append(raw, `]}`...)
		a, b := make([][4]int64, n), make([][4]int64, n)
		b[0][0] = 9
		b[n-1][3] = 7
		wantTables(t, raw, []string{"b", "a"}, [][][4]int64{b, a})
	}
	tooMany := zeroRows(16_385)
	bad := append([]byte(`{"a":[`), tooMany...)
	bad = append(bad, `]}`...)
	rejectTables(t, bad, []string{"a"})
	bad = append([]byte(`{"a":[`), tooMany...)
	bad = append(bad, `],"b":[]}`...)
	rejectTables(t, bad, []string{"a", "b"})
}

func TestInputLimits(t *testing.T) {
	const capBytes = 8 << 20
	const body = `{"a":[[1,2,3,4],[5,6,7,8]]}`
	raw := bytes.Repeat([]byte{' '}, capBytes+1)
	copy(raw, body)
	names := []string{"a"}
	for _, size := range []int{capBytes - 1, capBytes} {
		got, ok := Read(raw[:size:size], names)
		if !ok || len(got) != 1 || !slices.Equal(got[0], [][4]int64{{1, 2, 3, 4}, {5, 6, 7, 8}}) {
			t.Fatalf("failed to read permitted byte length %d", size)
		}
	}
	if got, ok := Read(raw, names); ok || got != nil {
		t.Fatal("accepted input beyond byte limit")
	}
	if names[0] != "a" || string(raw[:len(body)]) != body ||
		bytes.Count(raw[len(body):], []byte{' '}) != len(raw)-len(body) {
		t.Fatal("byte-limit test input changed")
	}
}

func TestResultsAreIndependent(t *testing.T) {
	names := []string{"a", "b"}
	input := []byte(`{"b":[[-1,0,1,2]],"a":[[-1,0,1,2]]}`)
	first, ok := Read(input, names)
	second, again := Read(input, names)
	if !ok || !again {
		t.Fatal("valid repeated read failed")
	}
	clear(input)
	first[0][0][0] = 999
	if first[1][0][0] != -1 || second[0][0][0] != -1 || second[1][0][0] != -1 {
		t.Fatal("result aliases another table, read or input")
	}
}

// Compare each one-byte edit to a mixed literal and escaped identifier
// against the standard decoder. The object still requires this exact name.
func TestIdentifierBytes(t *testing.T) {
	key := []byte(`"room\u005f\u004A0"`)
	names := []string{"room_J0"}
	for pos := 1; pos < len(key)-1; pos++ {
		saved := key[pos]
		for n := 0; n < 256; n++ {
			key[pos] = byte(n)
			var decoded string
			valid := json.Unmarshal(key, &decoded) == nil && decoded == names[0]
			data := append([]byte{'{'}, key...)
			data = append(data, `:[]}`...)
			if valid {
				wantTables(t, data, names, [][][4]int64{{}})
			} else {
				rejectTables(t, data, names)
			}
		}
		key[pos] = saved
	}
}
