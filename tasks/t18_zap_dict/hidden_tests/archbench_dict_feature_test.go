package zap

import (
	"bytes"
	"encoding/json"
	"testing"

	"go.uber.org/zap/zapcore"
)

func archBenchLoggedDict(t *testing.T, field Field) map[string]any {
	t.Helper()
	var output bytes.Buffer
	encoder := zapcore.NewJSONEncoder(NewProductionEncoderConfig())
	logger := New(zapcore.NewCore(encoder, zapcore.AddSync(&output), InfoLevel))
	logger.Info("test", field)
	var entry map[string]any
	if err := json.Unmarshal(output.Bytes(), &entry); err != nil {
		t.Fatal(err)
	}
	dict, ok := entry["data"].(map[string]any)
	if !ok {
		t.Fatalf("data is not a JSON object: %s", output.Bytes())
	}
	return dict
}

func TestArchBenchDictBasic(t *testing.T) {
	dict := archBenchLoggedDict(t, Dict("data", String("label", "value"), Int("count", 3)))
	if len(dict) != 2 || dict["label"] != "value" || dict["count"] != float64(3) {
		t.Errorf("unexpected dictionary: %#v", dict)
	}
}

func TestArchBenchDictNested(t *testing.T) {
	object := zapcore.ObjectMarshalerFunc(func(enc zapcore.ObjectEncoder) error {
		enc.AddBool("active", true)
		return nil
	})
	dict := archBenchLoggedDict(t, Dict("data", Dict("inner", Object("item", object))))
	inner, ok := dict["inner"].(map[string]any)
	if !ok {
		t.Fatalf("inner is not an object: %#v", dict)
	}
	item, ok := inner["item"].(map[string]any)
	if !ok || item["active"] != true {
		t.Errorf("unexpected object field: %#v", inner)
	}
}

func TestArchBenchDictAnyAndEmpty(t *testing.T) {
	dict := archBenchLoggedDict(t, Any("data", []Field{Bool("enabled", true)}))
	if len(dict) != 1 || dict["enabled"] != true {
		t.Errorf("unexpected dictionary from Any: %#v", dict)
	}
	empty := archBenchLoggedDict(t, Dict("data"))
	if len(empty) != 0 {
		t.Errorf("non-empty dictionary: %#v", empty)
	}
}
