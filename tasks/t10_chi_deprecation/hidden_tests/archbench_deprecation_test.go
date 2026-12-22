package middleware

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"reflect"
	"testing"
	"time"
)

func TestArchBenchDeprecationRequestAndResponse(t *testing.T) {
	request := httptest.NewRequest(http.MethodGet, "/status", nil)
	response := httptest.NewRecorder()
	date := time.Date(2024, time.January, 23, 10, 4, 6, 780, time.FixedZone("test", 7200))
	middleware := Deprecation(date)
	handler := middleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r != request {
			t.Error("handler did not receive the original request")
		}
		w.WriteHeader(http.StatusAccepted)
		_, _ = w.Write([]byte("processing"))
	}))
	handler.ServeHTTP(response, request)
	result := response.Result()
	if got, want := result.Header.Get("Deprecation"), fmt.Sprintf("@%d", date.Unix()); got != want {
		t.Errorf("Deprecation = %q, want %q", got, want)
	}
	if result.StatusCode != http.StatusAccepted || response.Body.String() != "processing" {
		t.Errorf("wrapped response changed: %d %q", result.StatusCode, response.Body)
	}
	if result.Header.Get("Link") != "" {
		t.Error("added an unsolicited Link header")
	}
}

func TestArchBenchDeprecationPreservesLinks(t *testing.T) {
	links := []string{
		"<https://example.org/help>; rel=\"help\"",
		"<https://example.org/migration>; rel=\"deprecation\"",
		"<https://example.org/new>; rel=\"successor-version\"",
	}
	recorder := httptest.NewRecorder()
	recorder.Header().Add("Link", links[0])
	handler := Deprecation(time.Unix(-15, 0), links[1:]...)(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusNoContent)
	}))
	handler.ServeHTTP(recorder, httptest.NewRequest(http.MethodGet, "/", nil))
	if got := recorder.Result().Header.Values("Link"); !reflect.DeepEqual(got, links) {
		t.Errorf("Link = %q, want %q", got, links)
	}
	if got := recorder.Result().Header.Get("Deprecation"); got != "@-15" {
		t.Errorf("Deprecation = %q, want @-15", got)
	}
}

func TestArchBenchDeprecationRejectsZeroTime(t *testing.T) {
	defer func() {
		if recover() == nil {
			t.Error("configuring a zero date must panic")
		}
	}()
	Deprecation(time.Time{})
}
