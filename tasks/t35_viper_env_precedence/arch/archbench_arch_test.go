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
	for _, test := range []struct {
		name string
		env  string
		flag bool
		set  bool
		port int
	}{
		{"default", "", false, false, 8010},
		{"environment", "8020", false, false, 8020},
		{"flag over environment", "8020", true, false, 8030},
		{"explicit set over flag and environment", "8020", true, true, 8040},
	} {
		t.Run(test.name, func(t *testing.T) {
			t.Setenv("ARCHBENCH_SERVER_PORT", test.env)
			v := New()
			v.SetEnvPrefix("ARCHBENCH")
			v.SetEnvKeyReplacer(strings.NewReplacer(".", "_"))
			v.AutomaticEnv()
			v.SetDefault("server.port", 8010)
			if test.flag {
				flags := pflag.NewFlagSet("archbench", pflag.ContinueOnError)
				flags.Int("port", 0, "")
				if err := flags.Parse([]string{"--port=8030"}); err != nil {
					t.Fatal(err)
				}
				if err := v.BindPFlag("server.port", flags.Lookup("port")); err != nil {
					t.Fatal(err)
				}
			}
			if test.set {
				v.Set("server.port", 8040)
			}
			var result config
			if err := v.Unmarshal(&result); err != nil {
				t.Fatal(err)
			}
			if fromGet := v.GetInt("server.port"); result.Server.Port != fromGet || fromGet != test.port {
				t.Fatalf("Unmarshal=%d Get=%d want=%d", result.Server.Port, fromGet, test.port)
			}
		})
	}
}
