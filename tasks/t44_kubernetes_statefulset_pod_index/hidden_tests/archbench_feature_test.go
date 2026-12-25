package statefulset

import (
	"testing"

	apps "k8s.io/api/apps/v1"
)

func TestArchBenchRepairsPodIndex(t *testing.T) {
	set := newStatefulSet(3)
	pod := newStatefulSetPod(set, 1)
	for _, wrong := range []string{"", "17"} {
		pod.Labels[apps.PodIndexLabel] = wrong
		if identityMatches(set, pod) {
			t.Errorf("identity validation accepted pod-index %q", wrong)
		}
		updateIdentity(set, pod)
		if got := pod.Labels[apps.PodIndexLabel]; got != "1" || !identityMatches(set, pod) {
			t.Errorf("repair left pod-index %q", got)
		}
	}
}
