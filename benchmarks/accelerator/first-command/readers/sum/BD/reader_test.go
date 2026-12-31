package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func acceptTables(t *testing.T, raw []byte, names []string, want [][][4]int64) {
	t.Helper()
	before, order := bytes.Clone(raw), slices.Clone(names)
	got, ok := Read(raw, names)
	if !bytes.Equal(raw, before) || !slices.Equal(names, order) {
		t.Fatal("read modified the input")
	}
	if !ok || len(got) != len(want) {
		t.Fatalf("failed to read %d bytes starting %q", len(raw), raw[:min(len(raw), 100)])
	}
	for i := range want {
		if got[i] == nil || !slices.Equal(got[i], want[i]) {
			t.Fatalf("wrong table %q, got %d rows, expected %d", names[i], len(got[i]), len(want[i]))
		}
	}
}

func rejectTables(t *testing.T, raw []byte, names []string) {
	t.Helper()
	before, order := bytes.Clone(raw), slices.Clone(names)
	got, ok := Read(raw, names)
	if !bytes.Equal(raw, before) || !slices.Equal(names, order) {
		t.Fatal("read modified malformed input or names")
	}
	if ok || got != nil {
		t.Fatalf("expected nil and false for %d bytes starting %q", len(raw), raw[:min(len(raw), 100)])
	}
}

func encodeTables(t *testing.T, values map[string][][4]int64) []byte {
	t.Helper()
	raw, err := json.Marshal(values)
	if err != nil {
		t.Fatal(err)
	}
	return raw
}

func TestTableExamples(t *testing.T) {
	acceptTables(t, []byte(`{"a":[]}`), []string{"a"}, [][][4]int64{{}})
	acceptTables(t, []byte(`{"b":[],"a":[[1,2,-3,0]]}`), []string{"a", "b"},
		[][][4]int64{{{1, 2, -3, 0}}, {}})
	acceptTables(t, []byte(`{"\u0041":[[-0,0,-0,-0]],"a":[[-1000000,1000000,-999999,999999]],"hi\u005f\u005A\u0037":[]}`),
		[]string{"hi_Z7", "a", "A"}, [][][4]int64{{}, {{-1000000, 1000000, -999999, 999999}}, {{0, 0, 0, 0}}})
	acceptTables(t, []byte(" \n{\t\"\\u0061\" \r: [ [ -0 , 15 ,\t-1 , 0 ] ,\n[1,2,3,4] ] }\n"),
		[]string{"a"}, [][][4]int64{{{0, 15, -1, 0}, {1, 2, 3, 4}}})
	// An escaped key can have the same raw length as another identifier.
	acceptTables(t, []byte(`{"\u0061":[[1,1,1,1]],"annual":[]}`),
		[]string{"annual", "a"}, [][][4]int64{{}, {{1, 1, 1, 1}}})
}

func TestGeneratedTables(t *testing.T) {
	r := rand.New(rand.NewSource(7729))
	keys := []string{"id", "annual", "Store_1", "Z9", "z9"}
	gaps := []string{"", " ", "\n", "\r", "\t", " \r\n\t"}
	for trial := 0; trial < 640; trial++ {
		names := make([]string, 1+r.Intn(5))
		expected := make([][][4]int64, len(names))
		values := make(map[string][][4]int64)
		for i, k := range r.Perm(len(keys))[:len(names)] {
			names[i] = keys[k]
			rows := make([][4]int64, r.Intn(9))
			for j := range rows {
				for col := range rows[j] {
					switch r.Intn(7) {
					case 0:
						rows[j][col] = 0
					case 1:
						rows[j][col] = 1_000_000
					case 2:
						rows[j][col] = -1_000_000
					case 3, 4:
						rows[j][col] = int64(r.Intn(19) - 9)
					default:
						rows[j][col] = int64(r.Intn(2_000_001) - 1_000_000)
					}
				}
			}
			expected[i] = rows
			values[names[i]] = rows
		}
		raw := encodeTables(t, values)
		if trial%3 == 1 {
			raw = bytes.ReplaceAll(raw, []byte(`"id"`), []byte(`"\u0069d"`))
			raw = bytes.ReplaceAll(raw, []byte(`"Z9"`), []byte(`"\u005a\u0039"`))
		}
		if trial%2 == 1 {
			// The generated identifiers never contain structural punctuation.
			varied := []byte("\r\n")
			for _, b := range raw {
				switch b {
				case '{', '}', ':', '[', ']', ',':
					varied = append(varied, gaps[r.Intn(len(gaps))]...)
					varied = append(varied, b)
					varied = append(varied, gaps[r.Intn(len(gaps))]...)
				default:
					varied = append(varied, b)
				}
			}
			raw = varied
		}
		acceptTables(t, raw, names, expected)
	}
}

func TestTableKeyErrors(t *testing.T) {
	for _, doc := range []string{
		`{"a":[],"a":[]}`, `{"a":[],"\u0061":[]}`, `{"\u0061":[],"a":[]}`,
		`{"\u0061":[],"\u0061":[]}`, `{"a":[[1,2,3,4]],"a":[]}`,
		`{"a":[]}`, `{"b":[],"A":[]}`, `{"b":[],"unknown":[]}`,
		`{"a":[],"b":[],"c":[]}`, `{"a":[] "b":[]}`, `{"a":[],,"b":[]}`,
	} {
		rejectTables(t, []byte(doc), []string{"a", "b"})
	}
	for _, key := range []string{
		"", "A", "a ", " a", "b", "aa", `\u006`, `\u006g`, `\U0061`,
		`\u0161`, `\u0061\u0000`, `\ud800`, `\ud800\udc00`, `\\u0061`,
		`\n`, `\t`, `\/`, `\"`, `\a`, `a\`, "a\x00", "\xff", "á",
	} {
		rejectTables(t, []byte(`{"`+key+`":[]}`), []string{"a"})
	}
	rejectTables(t, []byte(`{"\u007G":[]}`), []string{"o"})
	rejectTables(t, []byte(`{"Ab_\u0031":[],"\u0041b\u005f1":[]}`), []string{"Ab_1", "other"})
}

func TestTableInvalidEntries(t *testing.T) {
	for _, token := range []string{
		"", "00", "01", "-00", "-01", "+0", "--1", "-", "- 0", "-\n1",
		"0 0", "0.0", ".1", "1.", "1e0", "-9E+1", "0x1", "1_0", `"1"`,
		"true", "false", "null", "[]", "{}", "NaN", "２", "\u00a00", "\xff", "0\x00",
		"1000001", "-1000001", "10000000", "-10000000", "18446744073709551616",
		"-9223372036854775808", strings.Repeat("9", 100_000), "-" + strings.Repeat("0", 100_000),
	} {
		for col := 0; col < 4; col++ {
			fields := []string{"-1", "-2", "-3", "-4"}
			fields[col] = token
			rejectTables(t, []byte(`{"a":[[`+strings.Join(fields, ",")+`]]}`), []string{"a"})
		}
	}
}

func TestTableStructure(t *testing.T) {
	names := []string{"a"}
	rejectTables(t, nil, names)
	for _, doc := range []string{
		"", "{}", "[]", "null", `{a:[]}`, `{"a"[]}`, `{"a"::[]}`, `{"a":[] ,}`,
		`{"a":null}`, `{"a":{}}`, `{"a":"[]"}`, `{"a":[null]}`, `{"a":[[]]}`,
		`{"a":[1,2,3,4]}`, `{"a":[[[1,2,3,4]]]}`, `{"a":[[1,2,3]]}`,
		`{"a":[[1,2,3,4,5]]}`, `{"a":[[1,2,3,4,]]}`, `{"a":[[1,2,3,4],]}`,
		`{"a":[[1,2 3,4]]}`, `{"a":[[1,2,3,4][5,6,7,8]]}`,
		`{"a":[[1,2,3,4],,[5,6,7,8]]}`, `{"a":[[1,2,3,4],[5,6,7]]}`,
		`{"a":[]}{}`, `{"a":[]}}`, `{"a":[]}x`, `{"a":[]/*tail*/}`,
		`{"a":/*gap*/[]}`, `{"a":[]}//comment`, "\xef\xbb\xbf" + `{"a":[]}`,
		`{"a":[]}` + "\x00", `{"a":` + strings.Repeat("[", 40000) + strings.Repeat("]", 40000) + "}",
	} {
		rejectTables(t, []byte(doc), names)
	}
	valid := []byte(`{"\u0061":[[-1000000,9,0,-0],[0,1,2,3]],"b":[[10,-12,3,4]]}`)
	for i := 0; i < len(valid); i++ {
		rejectTables(t, valid[:i:i], []string{"b", "a"})
		if i+1 < len(valid) {
			// Supply a final brace even when a row or key is unfinished.
			clipped := append(bytes.Clone(valid[:i]), '}')
			rejectTables(t, clipped, []string{"b", "a"})
		}
	}
}

func TestTableSpaceBytes(t *testing.T) {
	for b := 0; b < 256; b++ {
		raw := []byte(`{"a": []}`)
		raw[5] = byte(b)
		switch b {
		case ' ', '\r', '\n', '\t':
			acceptTables(t, raw, []string{"a"}, [][][4]int64{{}})
		default:
			rejectTables(t, raw, []string{"a"})
		}
	}
}

func TestTableRowLimits(t *testing.T) {
	const limit = 16384
	names := []string{"E", "d", "C", "b", "A"}
	want := make([][][4]int64, len(names))
	values := make(map[string][][4]int64)
	for k, name := range names {
		rows := make([][4]int64, limit)
		for i := range rows {
			rows[i] = [4]int64{int64(k), int64(i), -1_000_000, 1_000_000}
		}
		want[k] = rows
		values[name] = rows
	}
	acceptTables(t, encodeTables(t, values), names, want)
	rows := want[0]
	acceptTables(t, encodeTables(t, map[string][][4]int64{"a": rows[:limit-1]}),
		[]string{"a"}, [][][4]int64{rows[:limit-1]})
	values[names[0]] = append(rows, [4]int64{})
	rejectTables(t, encodeTables(t, values), names)
}

func TestTableFileLimits(t *testing.T) {
	const limit = 8 << 20
	raw := bytes.Repeat([]byte{' '}, limit+1)
	copy(raw, `{"a":[]}`)
	acceptTables(t, raw[:limit-1:limit-1], []string{"a"}, [][][4]int64{{}})
	acceptTables(t, raw[:limit:limit], []string{"a"}, [][][4]int64{{}})
	rejectTables(t, raw, []string{"a"})
}
