package rollout

import "testing"

func TestArchBenchRetainsCanaryAbortMessage(t *testing.T) {
	pause := &pauseContext{}
	pause.AddAbort("analysis failed")
	pause.AddAbort("")
	if pause.abortMessage != "analysis failed" {
		t.Errorf("empty reason overwrote %q", pause.abortMessage)
	}
	pause.AddAbort("service unavailable")
	pause.AddAbort("")
	if pause.abortMessage != "service unavailable" {
		t.Errorf("reason = %q, want most recent nonempty reason", pause.abortMessage)
	}
}
