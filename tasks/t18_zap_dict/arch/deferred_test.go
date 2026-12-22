package zap

import (
	"io"
	"testing"

	"go.uber.org/zap/zapcore"
)

func TestArchBenchDeferredSerialization(t *testing.T) {
	builders := []struct {
		name  string
		build func(Field) Field
	}{
		{"Object", func(field Field) Field {
			return Object("data", zapcore.ObjectMarshalerFunc(func(enc zapcore.ObjectEncoder) error {
				field.AddTo(enc)
				return nil
			}))
		}},
		// BEGIN DICT
		{"Dict", func(field Field) Field { return Dict("data", field) }},
		{"Any", func(field Field) Field { return Any("data", []Field{field}) }},
		// END DICT
	}

	encoder := zapcore.NewJSONEncoder(NewProductionEncoderConfig())
	logger := New(zapcore.NewCore(encoder, zapcore.AddSync(io.Discard), InfoLevel))

	for _, builder := range builders {
		t.Run(builder.name, func(t *testing.T) {
			count := 0
			child := zapcore.ObjectMarshalerFunc(func(enc zapcore.ObjectEncoder) error {
				count++
				enc.AddString("value", "nested")
				return nil
			})
			field := builder.build(Object("item", child))
			if count != 0 {
				t.Errorf("deferred serialization: %s invoked its nested marshaler while constructing the field", builder.name)
			}
			afterConstruction := count
			logger.Debug("disabled", field)
			if count != afterConstruction {
				t.Errorf("deferred serialization: %s invoked its nested marshaler for disabled Debug", builder.name)
			}
			logger.Info("enabled", field)
			if count != 1 {
				t.Errorf("deferred serialization: %s marshaler called %d times, expected 1", builder.name, count)
			}
		})
	}
}
