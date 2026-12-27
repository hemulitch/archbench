package viper

import (
	"strings"
	"testing"
)

func TestArchBenchAutomaticEnvNestedStruct(t *testing.T) {
	t.Setenv("ARCHBENCH_SERVER_READ_PORT", "8088")
	v := New()
	v.SetEnvPrefix("ARCHBENCH")
	v.SetEnvKeyReplacer(strings.NewReplacer(".", "_", "-", "_"))
	v.AutomaticEnv()

	if fromGet := v.GetString("server.read-port"); fromGet != "8088" {
		t.Fatalf("Get did not see the environment: %q", fromGet)
	}

	type config struct {
		Server struct {
			Port int `mapstructure:"read-port"`
		} `mapstructure:"server"`
	}
	for name, decode := range map[string]func(any, ...DecoderConfigOption) error{
		"Unmarshal": v.Unmarshal, "UnmarshalExact": v.UnmarshalExact,
	} {
		t.Run(name, func(t *testing.T) {
			var result config
			if err := decode(&result); err != nil {
				t.Fatal(err)
			}
			if result.Server.Port != 8088 {
				t.Fatalf("port = %d, want 8088", result.Server.Port)
			}
		})
	}
}
