package parser

import (
	"bytes"
	"encoding/json"
	"fmt"
	"slices"
	"strings"
	"testing"
)

func unchangedRead(t *testing.T, data []byte, names []string) ([][][4]int64, bool) {
	t.Helper()
	original, keys := bytes.Clone(data), slices.Clone(names)
	got, ok := Read(data, names)
	if !bytes.Equal(original, data) || !slices.Equal(keys, names) {
		t.Fatal("reader modified an argument")
	}
	return got, ok
}

func requireTables(t *testing.T, data []byte, names []string, expected [][][4]int64) {
	t.Helper()
	got, ok := unchangedRead(t, data, names)
	if !ok || len(got) != len(expected) {
		t.Fatalf("failed to read %d tables from input beginning %q", len(expected), data[:min(96, len(data))])
	}
	for i, rows := range expected {
		if got[i] == nil || !slices.Equal(rows, got[i]) {
			t.Fatalf("incorrect rows for %q, input begins %q", names[i], data[:min(96, len(data))])
		}
	}
}

func requireRejection(t *testing.T, data []byte, names []string) {
	t.Helper()
	got, ok := unchangedRead(t, data, names)
	if got != nil || ok {
		t.Fatalf("accepted or partially returned input beginning %q", data[:min(96, len(data))])
	}
}

func TestFourColumnExamples(t *testing.T) {
	requireTables(t, []byte(`{"b":[],"a":[[1,2,-3,-0]]}`), []string{"a", "b"},
		[][][4]int64{{{1, 2, -3, 0}}, {}})
	requireTables(t, []byte(" \r{\t\"\\u005Ab\\u005f\\u0037\" \n: [ [ -0,0 , -0 , -0 ],\r\n [1000000, -1000000,999999,-999999] ] }\t"),
		[]string{"Zb_7"}, [][][4]int64{{{0, 0, 0, 0}, {1000000, -1000000, 999999, -999999}}})
	requireTables(t, []byte(`{"\u0061":[[4,0,0,1]],"a1":[],"A":[[6,7,8,9]]}`), []string{"A", "a", "a1"},
		[][][4]int64{{{6, 7, 8, 9}}, {{4, 0, 0, 1}}, {}})
	requireTables(t, []byte(`{"\u0061bc\u005F0\u007A":[],"abcdef":[[0,0,0,0]]}`), []string{"abcdef", "abc_0z"},
		[][][4]int64{{{0, 0, 0, 0}}, {}})
}

// Serialize known row values independently. Rotate the names and mix ordinary
// and escaped letters, digits and underscores in the same key.
func tableFixture(t *testing.T, names []string, rows [][][4]int64, seed int) []byte {
	t.Helper()
	var out bytes.Buffer
	out.WriteByte('{')
	for k := range names {
		if k > 0 {
			out.WriteByte(',')
		}
		i := (seed + len(names) - k) % len(names)
		out.WriteByte('"')
		for j := 0; j < len(names[i]); j++ {
			b := names[i][j]
			switch (seed + k + j) % 5 {
			case 1:
				fmt.Fprintf(&out, `\u%04X`, b)
			case 2:
				fmt.Fprintf(&out, `\u%04x`, b)
			default:
				out.WriteByte(b)
			}
		}
		out.WriteString(`":`)
		encoded, err := json.Marshal(rows[i])
		if err != nil {
			t.Fatal(err)
		}
		out.Write(encoded)
	}
	out.WriteByte('}')
	return out.Bytes()
}

func TestGeneratedTableObjects(t *testing.T) {
	all := []string{"a", "A", "a1", "fee_Z9", "zone2"}
	gaps := [...]string{"", "\t", " \r\n", "  ", "\n"}
	for seed := 0; seed < 640; seed++ {
		names := all[:1+seed%5]
		rows := make([][][4]int64, len(names))
		for i := range names {
			rows[i] = make([][4]int64, (seed/5+3*i)%8)
			for j := range rows[i] {
				value := int64((seed*27893+i*77213+j*198721)%2000001) - 1000000
				rows[i][j] = [4]int64{value, -value, int64(j - i), 0}
			}
		}
		data := tableFixture(t, names, rows, seed/5)
		if seed%2 == 1 {
			// No key in this fixture contains a structural character.
			var spaced bytes.Buffer
			for j, b := range data {
				switch b {
				case '[', ']', ',', '{', '}', ':':
					spaced.WriteString(gaps[(seed+j)%5])
					spaced.WriteByte(b)
					spaced.WriteString(gaps[(seed+2*j)%5])
				default:
					spaced.WriteByte(b)
				}
			}
			data = spaced.Bytes()
		}
		requireTables(t, data, names, rows)
	}
}

func TestBadNumbersInEveryColumn(t *testing.T) {
	invalid := []string{
		"", "-", "+0", "+1", "00", "01", "-00", "-01", "--5", "- 1", "-\t2", "2 1",
		"1.0", ".1", "-.5", "0E0", "1e-3", "1_000", "0x10", "1000001", "-1000001",
		"10000000", "9223372036854775807", "-9223372036854775808", "18446744073709551616",
		"18446744073709551617", "false", "null", "true", `"1"`, "[]", "{}", "\x001", "0\v", "0\f",
		"1/*note*/", "\u00a00", "４", "\xff", strings.Repeat("9", 1<<17), "-1" + strings.Repeat("0", 1<<17),
	}
	for col := 0; col < 4; col++ {
		for _, bad := range invalid {
			fields := []string{"-1", "2", "0", "3"}
			fields[col] = bad
			payload := `{"a":[[` + strings.Join(fields, ",") + `]]}`
			requireRejection(t, []byte(payload), []string{"a"})
		}
	}
}

func TestBadTableKeys(t *testing.T) {
	for _, raw := range []string{
		`{"a":[]}`, `{"a":[],"a":[]}`, `{"a":[],"\u0061":[]}`,
		`{"\u0061":[],"a":[[1,2,3,4]]}`, `{"\u0061":[],"\u0061":[]}`,
		`{"b":[],"\u0062":[]}`, `{"b":[],"A":[]}`, `{"a":[],"c":[]}`,
		`{"a":[],"b":[],"a":[]}`, `{"a":[],"b":[],"c":[]}`,
	} {
		requireRejection(t, []byte(raw), []string{"a", "b"})
	}
	for _, key := range []string{
		"", "A", "a1", " a", "a ", `\u0062`, `\u0041`, `\u0061a`, `\u061`, `\u0G61`, `\u006g`,
		`\U0061`, `\x61`, `\\u0061`, `\u0161`, `\ud800`, `\udc00`, `\ud801\udc61`, `\u0000`,
		`a\"`, `a\`, `\t`, `\/`, `\b`, "a\n", "\x00", "\xff", "α",
	} {
		requireRejection(t, []byte(`{"`+key+`":[]}`), []string{"a"})
	}
}

func TestTableSyntaxAndTruncation(t *testing.T) {
	names := []string{"a", "b"}
	whole := []byte(`{"b":[[1,2,3,4],[-0,-1000000,0,5]],"\u0061":[[-9,7,-2,6]]}`)
	requireTables(t, whole, names, [][][4]int64{{{-9, 7, -2, 6}}, {{1, 2, 3, 4}, {0, -1000000, 0, 5}}})
	for i := 0; i < len(whole); i++ {
		requireRejection(t, whole[:i:i], names)
	}
	requireRejection(t, nil, []string{"a"})
	for _, raw := range []string{
		`{}`, `[]`, `null`, `"a":[]`, `{a:[]}`, `{"a":[],"b":[]}`, `{"a"[]}`, `{"a"::[]}`,
		`{"a":null}`, `{"a":{}}`, `{"a":"[]"}`, `{"a":[1,2,3,4]}`, `{"a":[null]}`,
		`{"a":[[]]}`, `{"a":[[0]]}`, `{"a":[[0,1,2]]}`, `{"a":[[0,1,2,3,4]]}`,
		`{"a":[[[0,1,2,3]]]}`, `{"a":[[0,1,2,3,]]}`, `{"a":[[0,1,2,3],]}`,
		`{"a":[,[0,1,2,3]]}`, `{"a":[[0,1,2,3][4,5,6,7]]}`, `{"a":[[0,1,2,3],,[4,5,6,7]]}`,
		`{"a":[[0;1,2,3]]}`, `{"a":[[0,1,2,3]}`, `{"a":[] ,}`, `{"a":[]}{}`, `{"a":[]}x`,
		`{"a":/* no */[]}`, `{"a":[]}//trailing`, "\ufeff{\"a\":[]}", "{\"a\":[]}\x00",
		"{\"a\":[]}\v", "{\f\"a\":[]}", "{\"a\":[\n  \r\t,]}",
		`{"a":` + strings.Repeat("[", 1<<16),
	} {
		requireRejection(t, []byte(raw), []string{"a"})
	}
}

func TestTableRowLimits(t *testing.T) {
	const limit = 16384
	names := []string{"one", "two", "three", "four", "five"}
	tables := make([][][4]int64, len(names))
	for i := range tables {
		rows := make([][4]int64, limit)
		for j := range rows {
			rows[j] = [4]int64{int64(i), int64(j), -1000000, 1000000}
		}
		tables[i] = rows
	}
	requireTables(t, tableFixture(t, names, tables, 2), names, tables)
	almost := [][][4]int64{tables[0][:limit-1]}
	requireTables(t, tableFixture(t, names[:1], almost, 0), names[:1], almost)
	tables[2] = append(tables[2], [4]int64{})
	requireRejection(t, tableFixture(t, names, tables, 0), names)
}

func TestTableByteLimit(t *testing.T) {
	const limit = 8 << 20
	data := bytes.Repeat([]byte{' '}, limit+1)
	copy(data, `{"a":[[-1,0,2,3]]}`)
	expected := [][][4]int64{{{-1, 0, 2, 3}}}
	requireTables(t, data[:limit], []string{"a"}, expected)
	requireRejection(t, data, []string{"a"})
}
