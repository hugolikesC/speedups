package parser

import (
	"bytes"
	"encoding/json"
	"fmt"
	"slices"
	"strings"
	"testing"
)

func checkedRead(t *testing.T, data []byte, names []string) ([][][4]int64, bool) {
	t.Helper()
	original, order := bytes.Clone(data), slices.Clone(names)
	out, ok := Read(data, names)
	if !bytes.Equal(original, data) || !slices.Equal(order, names) {
		t.Fatal("input changed")
	}
	if !ok && out != nil {
		t.Fatal("rejection exposed partial tables")
	}
	return out, ok
}

func acceptJSON(t *testing.T, data []byte, names []string) {
	t.Helper()
	var expected map[string][][4]int64
	if err := json.Unmarshal(data, &expected); err != nil || len(expected) != len(names) {
		t.Fatalf("invalid reference fixture %q, error %v", data, err)
	}
	got, ok := checkedRead(t, data, names)
	if !ok || len(got) != len(names) {
		t.Fatalf("rejected valid input %q", data)
	}
	for i, name := range names {
		want, present := expected[name]
		if !present || got[i] == nil || !slices.Equal(got[i], want) {
			t.Fatalf("wrong output for table %q in %q", name, data)
		}
	}
}

func reject(t *testing.T, data []byte, names []string) {
	t.Helper()
	if _, ok := checkedRead(t, data, names); ok {
		t.Fatalf("accepted invalid input beginning %q", data[:min(80, len(data))])
	}
}

func TestGeneratedObjects(t *testing.T) {
	keys := []string{"a", "ab", "A", "Zone_2", "ab3"}
	numbers := []string{
		"-0", "0", "1", "-1", "19", "-24", "103", "-407", "7201", "-8201",
		"10802", "-90504", "999999", "-999999", "1000000", "-1000000",
	}
	gaps := []string{"", " ", "\t", "\r\n", " \n \t"}
	for run := 0; run < 640; run++ {
		names := keys[:1+run%5]
		var text strings.Builder
		spacing := run
		emit := func(s string) {
			if run%4 != 0 {
				text.WriteString(gaps[spacing%len(gaps)])
				spacing++
			}
			text.WriteString(s)
		}
		emit("{")
		for j := range names {
			if j != 0 {
				emit(",")
			}
			index := (run + len(names) - j) % len(names)
			key := names[index]
			emit("\"")
			for k := 0; k < len(key); k++ {
				if (run+j+k)%3 == 0 {
					fmt.Fprintf(&text, "\\u%04x", key[k])
				} else {
					text.WriteByte(key[k])
				}
			}
			text.WriteByte('"')
			emit(":")
			emit("[")
			for row := 0; row < (run/5+index)%7; row++ {
				if row > 0 {
					emit(",")
				}
				emit("[")
				for column := 0; column < 4; column++ {
					if column != 0 {
						emit(",")
					}
					emit(numbers[(run+5*index+3*row+column)%len(numbers)])
				}
				emit("]")
			}
			emit("]")
		}
		emit("}")
		emit("")
		acceptJSON(t, []byte(text.String()), names)
	}
}

func TestEscapesAndTruncation(t *testing.T) {
	names := []string{"b", "a"}
	data := []byte(`{"\u0061" : [ [-1000000,2,-0,123456], [6, -78,9,1000000] ], "b":[]}`)
	acceptJSON(t, data, names)
	for end := 0; end < len(data); end++ {
		reject(t, data[:end:end], names)
	}
	acceptJSON(t, []byte(`{"\u005A\u005F\u0031":[[-0,-0,-0,-0]],"z_1": []}`), []string{"z_1", "Z_1"})
	acceptJSON(t, []byte(`{"a":[[0,0,0,0],[0,0,0,0]],"\u0062":[[0,0,0,0],[0,0,0,0]]}`), names)
	long := strings.Repeat("area_", 200)
	acceptJSON(t, []byte(`{"`+long+`\u0042":[],"`+long+`A":[[-1,2,-3,4]]}`), []string{long + "A", long + "B"})
	for _, text := range []string{
		`{"a":[],"a":[]}`, `{"a":[],"\u0061":[]}`,
		`{"\u0061":[],"a":[]}`, `{"\u0061":[],"\u0061":[]}`,
		`{"a":[]}`, `{"b":[],"x":[]}`, `{"b":[] "a":[]}`,
		`{"b":[],,"a":[]}`, `{"b":[],"a":[],"c":[]}`,
	} {
		reject(t, []byte(text), names)
	}
}

func TestBadSyntax(t *testing.T) {
	names := []string{"a"}
	bad := []string{
		"", " \n", "[]", "null", "{}", "42", `{"A":[]}`, `{"aa":[]}`, `{"":[]}`,
		`{a:[]}`, `{'a':[]}`, `{"a"[]}`, `{"a"::[]}`, `{,"a":[]}`,
		`{"a":[],}`, `{"a":[]}{}`, `{"a":[]}0`, `{"a":[]/*x*/}`,
		`{"a":null}`, `{"a":false}`, `{"a":"[]"}`, `{"a":{}}`,
		`{"a":[,]}`, `{"a":[[]]}`, `{"a":[1,2,3,4]}`, `{"a":[null]}`,
		`{"a":[[1,2,3]]}`, `{"a":[[1,2,3,4,5]]}`, `{"a":[[[1,2,3,4]]]}`,
		`{"a":[[1,2,3,4],]}`, `{"a":[[1,2,3,4,]]}`, `{"a":[[1 2,3,4]]}`,
		`{"a":[[1,2;3,4]]}`, `{"a":[[1,,3,4]]}`, `{"a":[[1,2,3,4][5,6,7,8]]}`,
		`{"a":[[1,2,3,4],,[5,6,7,8]]}`, `{"a":[[1,2,3,4],5]}`,
		`{"a":[[1,2,3,4],["5",6,7,8]]}`, `{"a":[[1,2,3,4], [5,6,7,8],]}`,
		`{"\u061":[]}`, `{"\u00g1":[]}`, `{"\u0161":[]}`, `{"\U0061":[]}`,
		`{"\u0061x":[]}`, `{"\x61":[]}`, `{"\ud800":[]}`, `{"\u00ff":[]}`,
		"\ufeff{\"a\":[]}", "{\v\"a\":[]}", "{\"a\":\f[]}", "{\"a\":[]}\x00",
		"{\"a\":[[1,\u00a02,3,4]]}", "{\"\xff\":[]}", "{\"a\":[[1,\x002,3,4]]}",
	}
	for _, text := range bad {
		reject(t, []byte(text), names)
	}
	for _, token := range []string{
		"+1", "- 1", "--2", "00", "-00", "01", "-01", "-", "1.", "1.0", ".5", "-0.0",
		"1e2", "1E+2", "0x10", "1_000", "null", "true", "NaN", `"2"`, "1 0",
		"1000001", "-1000001", "10000000", "-10000000", "9999999", "-2147483648",
	} {
		for column := 0; column < 4; column++ {
			row := []string{"1", "2", "3", "4"}
			row[column] = token
			reject(t, []byte(`{"a":[[`+strings.Join(row, ",")+`]]}`), names)
		}
	}
	for _, prefix := range []string{"1", "-1", "0", "-0"} {
		reject(t, []byte(`{"a":[[1,2,3,`+prefix+strings.Repeat("0", 1<<19)+`]]}`), names)
	}
	reject(t, []byte(`{"a":[[1,2,3,4],`+strings.Repeat("[", 1<<18)), names)
	reject(t, []byte(`{"a":[[1,2,3,4]],"b":[[1,2,3,4],[5,6,7,-1000001]]}`), []string{"a", "b"})
}

func TestRowLimits(t *testing.T) {
	const row = `[-1000000,999999,-0,1000000]`
	want := [4]int64{-1000000, 999999, 0, 1000000}
	for _, count := range []int{16383, 16384, 16385} {
		names := []string{"a"}
		if count == 16384 {
			names = []string{"d", "a", "e", "c", "b"}
		}
		block := "[" + strings.Repeat(row+",", count-1) + row + "]"
		var entries []string
		for i := len(names) - 1; i >= 0; i-- {
			entries = append(entries, `"`+names[i]+`":`+block)
		}
		data := []byte("{" + strings.Join(entries, ",") + "}")
		if count > 16384 {
			reject(t, data, names)
			continue
		}
		got, ok := checkedRead(t, data, names)
		if !ok || len(got) != len(names) {
			t.Fatalf("wrong output for %d rows", count)
		}
		for _, table := range got {
			if len(table) != count {
				t.Fatalf("got %d rows, expected %d", len(table), count)
			}
			for _, parsed := range table {
				if parsed != want {
					t.Fatalf("bad signed row %v", parsed)
				}
			}
		}
	}
}

func TestFileLimits(t *testing.T) {
	const limit = 8 << 20
	names := []string{"a"}
	data := bytes.Repeat([]byte{' '}, limit+1)
	copy(data, `{"a":[]}`)
	for _, size := range []int{limit - 1, limit} {
		got, ok := checkedRead(t, data[:size:size], names)
		if !ok || len(got) != 1 || got[0] == nil || len(got[0]) != 0 {
			t.Fatalf("wrong result for %d bytes", size)
		}
	}
	reject(t, data, names)
}
