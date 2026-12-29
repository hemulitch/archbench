package runtime_test

import (
	"context"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/grpc-ecosystem/grpc-gateway/v2/runtime"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
)

func TestArchBenchRepeatedTimeout(t *testing.T) {
	mux := runtime.NewServeMux()
	const tolerance = 100 * time.Millisecond
	for _, tc := range []struct {
		values []string
		want   time.Duration
	}{
		{[]string{"30S", "2S"}, 2 * time.Second},
		{[]string{"2S", "30S"}, 2 * time.Second},
		{[]string{"90S", "750m", "4S"}, 750 * time.Millisecond},
		{[]string{"8S", "4000m"}, 4 * time.Second},
	} {
		req := httptest.NewRequest("GET", "http://example.test", nil)
		for _, value := range tc.values {
			req.Header.Add("Grpc-Timeout", value)
		}
		before := time.Now()
		ctx, err := runtime.AnnotateContext(context.Background(), mux, req, "/arch.Test/Run")
		after := time.Now()
		if err != nil {
			t.Fatal(err)
		}
		deadline, ok := ctx.Deadline()
		if !ok || deadline.Before(before.Add(tc.want-tolerance)) || deadline.After(after.Add(tc.want+tolerance)) {
			t.Errorf("timeouts %v: got deadline after %v, want about %v", tc.values, deadline.Sub(before), tc.want)
		}
	}

	req := httptest.NewRequest("GET", "http://example.test", nil)
	req.Header.Add("Grpc-Timeout", "2S")
	req.Header.Add("Grpc-Timeout", "invalid")
	_, err := runtime.AnnotateContext(context.Background(), mux, req, "/arch.Test/Run")
	if status.Code(err) != codes.InvalidArgument {
		t.Errorf("invalid second header: got %v, want InvalidArgument", err)
	}
}
