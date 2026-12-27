package rollout

import (
	"testing"

	"github.com/argoproj/argo-rollouts/pkg/apis/rollouts/v1alpha1"
)

func TestArchBenchCanaryAbortWithoutMessage(t *testing.T) {
	ro := &v1alpha1.Rollout{
		Spec: v1alpha1.RolloutSpec{
			Strategy: v1alpha1.RolloutStrategy{Canary: &v1alpha1.CanaryStrategy{}},
		},
	}
	pause := &pauseContext{rollout: ro}
	pause.AddAbort("")
	if !pause.IsAborted() {
		t.Error("abort without diagnostic text must take effect in the same reconcile")
	}

	status := &v1alpha1.RolloutStatus{}
	pause.CalculatePauseStatus(status)
	if !status.Abort || status.AbortedAt == nil {
		t.Errorf("abort was not persisted: %+v", status)
	}
}
