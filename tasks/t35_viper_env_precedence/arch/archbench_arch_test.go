package viper

import (
	"strings"
	"testing"

	"github.com/spf13/pflag"
)

func TestArchBenchUnmarshalSourcePrecedence(t *testing.T) {
	type config struct {
		Server struct {
			Port int
		}
	}
	for source, priority := range map[string]int{"flag": 8030, "override": 8040} {
		t.Run(source, func(t *testing.T) {
			t.Setenv("ARCHBENCH_SERVER_PORT", "8020")
			v := New()
			v.SetEnvPrefix("ARCHBENCH")
			v.SetEnvKeyReplacer(strings.NewReplacer(".", "_"))
			v.AutomaticEnv()
			v.SetDefault("server.port", 8010)
			switch source {
			case "flag":
				flags := pflag.NewFlagSet("archbench", pflag.ContinueOnError)
				flags.Int("port", 0, "")
				if err := flags.Parse([]string{"--port=8030"}); err != nil {
					t.Fatal(err)
				}
				if err := v.BindPFlag("server.port", flags.Lookup("port")); err != nil {
					t.Fatal(err)
				}
			case "override":
				v.Set("server.port", priority)
			}
			var result config
			if err := v.Unmarshal(&result); err != nil {
				t.Fatal(err)
			}
			if fromGet := v.GetInt("server.port"); result.Server.Port != fromGet || fromGet != priority {
				t.Fatalf("Unmarshal=%d Get=%d want=%d", result.Server.Port, fromGet, priority)
			}
		})
	}
}
