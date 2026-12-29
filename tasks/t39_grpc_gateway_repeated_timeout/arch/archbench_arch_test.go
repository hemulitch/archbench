package runtime_test

import (
	"context"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/grpc-ecosystem/grpc-gateway/v2/runtime"
)

func TestArchBenchTransportTimeoutParent(t *testing.T) {
	parentEnd := time.Now().Add(time.Second)
	parent, cancel := context.WithDeadline(context.Background(), parentEnd)
	defer cancel()
	req := httptest.NewRequest("GET", "http://example.test", nil).WithContext(parent)
	req.Header.Add("Grpc-Timeout", "10S")
	req.Header.Add("Grpc-Timeout", "2S")
	outgoing, err := runtime.AnnotateContext(parent, runtime.NewServeMux(), req, "/arch.Test/Run")
	if err != nil {
		t.Fatal(err)
	}
	if got, ok := outgoing.Deadline(); !ok || !got.Equal(parentEnd) {
		t.Errorf("outgoing deadline = %v, want inherited %v", got, parentEnd)
	}

	cancel()
	select {
	case <-outgoing.Done():
		if outgoing.Err() != context.Canceled {
			t.Errorf("outgoing context: %v", outgoing.Err())
		}
	case <-time.After(100 * time.Millisecond):
		t.Error("outgoing context ignored cancellation")
	}
}
