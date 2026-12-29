// Go implementations of JSON for the differential harness, behind the driver line protocol
// (harness/differential/core.py):
//
//	godata <implementation> <file>...
//
// prints `<index> TAB ok TAB <json>` or `<index> TAB reject TAB <message>` per file, and
// `crash` when the decoder panicked (recovered per input). The JSON shape is that of
// drivers/json.h. This program is separate from drivers/go so that its modules are pinned on
// their own.
package main

import (
	"bufio"
	"bytes"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strconv"
	"strings"

	gojson "github.com/goccy/go-json"
)

type decoder func([]byte) (any, error)

var implementations = map[string]decoder{
	"goccy/go-json": decodeGoJSON,
}

func main() {
	decode, ok := implementations[os.Args[1]]
	if !ok {
		fmt.Fprintln(os.Stderr, "unknown implementation", os.Args[1])
		os.Exit(2)
	}
	out := bufio.NewWriter(os.Stdout)
	for index, path := range os.Args[2:] {
		data, err := os.ReadFile(path)
		var line string
		if err != nil {
			line = fmt.Sprintf("%d\treject\tcannot read file", index)
		} else {
			line = run(index, decode, data)
		}
		out.WriteString(line + "\n")
		out.Flush()
	}
}

func run(index int, decode decoder, data []byte) (line string) {
	defer func() {
		if r := recover(); r != nil {
			line = fmt.Sprintf("%d\tcrash\tgo panic: %s", index, clean(fmt.Sprint(r)))
		}
	}()
	value, err := decode(data)
	if err != nil {
		return fmt.Sprintf("%d\treject\t%s", index, clean(err.Error()))
	}
	encoded, err := json.Marshal(value)
	if err != nil {
		return fmt.Sprintf("%d\tcrash\tjson: %s", index, clean(err.Error()))
	}
	return fmt.Sprintf("%d\tok\t%s", index, encoded)
}

func clean(text string) string {
	text = strings.NewReplacer("\t", " ", "\n", " ").Replace(text)
	if len(text) > 300 {
		text = text[:300]
	}
	return text
}

func hexText(s string) string { return hex.EncodeToString([]byte(s)) }

// JSON: goccy/go-json's stream decoder with UseNumber, into interface{} values (objects are
// Go maps: a duplicated name keeps its last value, and order is not kept).

func goJSONTree(value any) (any, error) {
	switch v := value.(type) {
	case nil:
		return map[string]any{"null": true}, nil
	case bool:
		return map[string]any{"bool": v}, nil
	case gojson.Number:
		return map[string]any{"number": string(v)}, nil
	case float64:
		return map[string]any{"number": strconv.FormatFloat(v, 'g', -1, 64)}, nil
	case string:
		return map[string]any{"string": hexText(v)}, nil
	case []any:
		items := []any{}
		for _, item := range v {
			tree, err := goJSONTree(item)
			if err != nil {
				return nil, err
			}
			items = append(items, tree)
		}
		return map[string]any{"array": items}, nil
	case map[string]any:
		members := []any{}
		for key, item := range v {
			tree, err := goJSONTree(item)
			if err != nil {
				return nil, err
			}
			members = append(members, []any{hexText(key), tree})
		}
		return map[string]any{"object": members}, nil
	}
	return nil, fmt.Errorf("driver: unhandled JSON value %T", value)
}

func decodeGoJSON(data []byte) (any, error) {
	d := gojson.NewDecoder(bytes.NewReader(data))
	d.UseNumber()
	var value any
	if err := d.Decode(&value); err != nil {
		return nil, err
	}
	if rest := data[d.InputOffset():]; len(bytes.Trim(rest, " \t\r\n")) != 0 {
		return nil, errors.New("bytes after the value")
	}
	return goJSONTree(value)
}
