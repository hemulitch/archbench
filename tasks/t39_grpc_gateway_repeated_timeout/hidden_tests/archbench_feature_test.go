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
	for _, values := range [][]string{{"30S", "2S"}, {"2S", "30S"}} {
		req := httptest.NewRequest("GET", "http://example.test", nil)
		for _, value := range values {
			req.Header.Add("Grpc-Timeout", value)
		}
		ctx, err := runtime.AnnotateContext(context.Background(), mux, req, "/arch.Test/Run")
		if err != nil {
			t.Fatal(err)
		}
		deadline, ok := ctx.Deadline()
		if !ok || time.Until(deadline) > 2*time.Second || time.Until(deadline) <= 0 {
			t.Errorf("timeout values %v: got deadline %v, want about two seconds", values, deadline)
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
