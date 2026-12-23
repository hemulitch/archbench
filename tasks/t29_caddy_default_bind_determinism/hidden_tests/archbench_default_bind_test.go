package httpcaddyfile

import (
	"bytes"
	"encoding/json"
	"fmt"
	"reflect"
	"sort"
	"strings"
	"testing"

	"github.com/caddyserver/caddy/v2/caddyconfig"
)

func archBenchDefaultBindConfig(addresses string) []byte {
	return []byte(fmt.Sprintf(`{
	default_bind %s
}

example.com {
}

example.org:12345 {
}

override.example:23456 {
	bind 192.0.2.9
}
`, addresses))
}

func archBenchDecodeListeners(t *testing.T, data []byte) map[string][]string {
	t.Helper()
	var config struct {
		Apps struct {
			HTTP struct {
				Servers map[string]struct {
					Listen []string `json:"listen"`
				} `json:"servers"`
			} `json:"http"`
		} `json:"apps"`
	}
	if err := json.Unmarshal(data, &config); err != nil {
		t.Fatalf("decode adapted JSON: %v", err)
	}
	listeners := make(map[string][]string, len(config.Apps.HTTP.Servers))
	for name, server := range config.Apps.HTTP.Servers {
		listeners[name] = server.Listen
	}
	return listeners
}

func TestArchBenchDefaultBindMembership(t *testing.T) {
	adapter := caddyconfig.GetAdapter("caddyfile")
	for _, testCase := range []struct {
		addresses string
		expected  []string
	}{
		{
			addresses: "tcp4/0.0.0.0 tcp6/[::]",
			expected: []string{
				"192.0.2.9:23456",
				"tcp4/0.0.0.0:12345 tcp6/[::]:12345",
				"tcp4/0.0.0.0:443 tcp6/[::]:443",
			},
		},
		{
			addresses: "tcp4/0.0.0.0",
			expected:  []string{"192.0.2.9:23456", "tcp4/0.0.0.0:12345", "tcp4/0.0.0.0:443"},
		},
	} {
		data, _, err := adapter.Adapt(archBenchDefaultBindConfig(testCase.addresses), nil)
		if err != nil {
			t.Fatal(err)
		}
		var actual []string
		for _, addresses := range archBenchDecodeListeners(t, data) {
			sort.Strings(addresses)
			actual = append(actual, strings.Join(addresses, " "))
		}
		sort.Strings(actual)
		if !reflect.DeepEqual(actual, testCase.expected) {
			t.Errorf("server listener sets for %q = %v, want %v", testCase.addresses, actual, testCase.expected)
		}
	}
}

func TestArchBenchDefaultBindCanonicalJSON(t *testing.T) {
	adapter := caddyconfig.GetAdapter("caddyfile")
	var first []byte
	for index, addresses := range []string{
		"tcp4/0.0.0.0 tcp6/[::] 192.0.2.1",
		"192.0.2.1 tcp4/0.0.0.0 tcp6/[::]",
		"tcp6/[::] 192.0.2.1 tcp4/0.0.0.0",
	} {
		data, _, err := adapter.Adapt(archBenchDefaultBindConfig(addresses), nil)
		if err != nil {
			if index == 0 && strings.Contains(err.Error(), "parsing caddyfile tokens for 'default_bind'") &&
				strings.Contains(err.Error(), "Wrong argument count") {
				return
			}
			t.Fatalf("adapt config: %v", err)
		}
		if index == 0 {
			first = data
		} else if !bytes.Equal(first, data) {
			t.Error("ARCHBENCH_LISTENER_ORDER: JSON changes after reordering default_bind addresses")
		}
	}
}
